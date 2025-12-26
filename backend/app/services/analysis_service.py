import os

import threading

import time

from dataclasses import dataclass, field

from pathlib import Path

from typing import Any, Dict, List, Optional



import cv2

import numpy as np

from fastapi import UploadFile



from ..db import SessionLocal

from ..models import FrameResult as DbFrameResult

from ..models import Project as DbProject





class AnalysisError(Exception):

    pass





class JobNotFoundError(AnalysisError):

    pass





class AccessDeniedError(AnalysisError):

    pass





class BadRequestError(AnalysisError):

    pass





class ProcessingError(AnalysisError):

    pass





@dataclass

class FrameResult:

    index: int

    timestamp_ms: int

    score: float

    label: str





@dataclass

class AnalysisJob:

    id: str

    owner_id: int

    threshold_param: int

    sensitivity_mode: str

    status: str = "queued"

    total_frames: int = 0

    processed_frames: int = 0

    sharp_count: int = 0

    blur_count: int = 0

    results: List[FrameResult] = field(default_factory=list)

    stop_requested: bool = False

    created_at: float = field(default_factory=time.time)

    updated_at: float = field(default_factory=time.time)

    files: List[str] = field(default_factory=list)

    is_video: bool = False

    error: Optional[str] = None

    project_id: Optional[int] = None





THRESHOLDS: Dict[str, float] = {

    "LOW": 0.30,

    "MED": 0.40,

    "HIGH": 0.50,

}





def map_threshold_to_mode(threshold: int) -> str:

    if threshold in (1, 2, 3):

        return {1: "HIGH", 2: "MED", 3: "LOW"}[threshold]

    if threshold >= 80:

        return "HIGH"

    if threshold >= 40:

        return "MED"

    return "LOW"





class AnalysisService:

    @staticmethod
    def _resolve_model_path(model_name: str) -> Path:
        env_path = os.getenv("CLARITYVISION_MODEL_PATH")
        if env_path:
            candidate = Path(env_path)
            if candidate.exists():
                return candidate

        here = Path(__file__).resolve()
        repo_root = None
        for parent in here.parents:
            if (parent / ".git").exists():
                repo_root = parent
                break

        default = here.parent.parent / "models" / model_name

        candidates = [default]
        if repo_root:
            candidates.append(repo_root / "backend" / "app" / "models" / model_name)
        for parent in here.parents:
            candidates.append(parent / "backend" / "app" / "models" / model_name)
            candidates.append(parent / "app" / "models" / model_name)
            candidates.append(parent / "models" / model_name)

        cwd = Path.cwd()
        candidates.append(cwd / "backend" / "app" / "models" / model_name)
        candidates.append(cwd / "app" / "models" / model_name)
        candidates.append(cwd / "models" / model_name)

        for candidate in candidates:
            if candidate.exists():
                return candidate

        return default

    def __init__(self) -> None:

        self._jobs: Dict[str, AnalysisJob] = {}

        self._lock = threading.Lock()



        base_dir = Path(__file__).resolve().parent.parent

        self._media_root = base_dir / "media"

        self._media_root.mkdir(parents=True, exist_ok=True)



        self._model_path = self._resolve_model_path("mobilenetv2_sharpblur.onnx")

        self._video_ext = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv"}

        self._img_size = 224



        self._ort_session = None

        self._ort_input_name: Optional[str] = None

        self._ort_output_name: Optional[str] = None



        self._init_onnx()



    def _init_onnx(self) -> None:

        try:

            import onnxruntime as ort



            if not self._model_path or not self._model_path.exists():

                print(f"[analysis_service] ONNX model not found: {self._model_path}")

                self._ort_session = None

                return



            self._ort_session = ort.InferenceSession(

                str(self._model_path),

                providers=["CPUExecutionProvider"],

            )

            inp = self._ort_session.get_inputs()[0]

            out = self._ort_session.get_outputs()[0]

            self._ort_input_name = inp.name

            self._ort_output_name = out.name



            print(

                f"[analysis_service] ONNX model loaded: {self._model_path}, "

                f"input={self._ort_input_name}, shape={inp.shape}, "

                f"output={self._ort_output_name}, out_shape={out.shape}"

            )

        except ImportError:

            print("[analysis_service] onnxruntime is not installed - analysis disabled")

            self._ort_session = None

        except Exception as exc:

            print(f"[analysis_service] Failed to init ONNX model: {exc}")

            self._ort_session = None



    def set_model_path(self, model_path: Optional[Path]) -> None:

        if model_path:

            self._model_path = Path(model_path)

        else:

            self._model_path = None

        self._init_onnx()



    @staticmethod

    def _db_session():

        return SessionLocal()



    def _create_project(

        self,

        user_id: int,

        threshold: int,

        job_id: str,

        source_path: str,

    ) -> Optional[int]:

        db = self._db_session()

        try:

            project = DbProject(

                user_id=user_id,

                name=job_id,

                status="queued",

                source_path=source_path,

                threshold=threshold,

                total_frames=0,

                processed_frames=0,

                sharp_count=0,

                blur_count=0,

                current_frame_index=0,

                current_time_ms=0,

            )

            db.add(project)

            db.commit()

            db.refresh(project)

            return project.id

        except Exception as exc:

            print(f"[analysis_service] Failed to create project: {exc}")

            db.rollback()

            return None

        finally:

            db.close()



    def _update_project(self, project_id: int, **fields) -> None:

        db = self._db_session()

        try:

            project = db.query(DbProject).filter(DbProject.id == project_id).first()

            if not project:

                return

            for key, value in fields.items():

                if hasattr(project, key):

                    setattr(project, key, value)

            db.commit()

        except Exception as exc:

            print(f"[analysis_service] Failed to update project: {exc}")

            db.rollback()

        finally:

            db.close()



    def _add_frame_result(

        self,

        project_id: int,

        frame_index: int,

        time_ms: int,

        score: float,

        label: str,

        processed_frames: int,

        sharp_count: int,

        blur_count: int,

    ) -> None:

        db = self._db_session()

        try:

            frame = DbFrameResult(

                project_id=project_id,

                frame_index=frame_index,

                time_ms=time_ms,

                score=score,

                label=label,

            )

            db.add(frame)



            project = db.query(DbProject).filter(DbProject.id == project_id).first()

            if project:

                project.processed_frames = processed_frames

                project.sharp_count = sharp_count

                project.blur_count = blur_count

                project.current_frame_index = frame_index

                project.current_time_ms = time_ms

            db.commit()

        except Exception as exc:

            print(f"[analysis_service] Failed to save frame result: {exc}")

            db.rollback()

        finally:

            db.close()



    async def start_job(

        self,

        user_id: int,

        files: List[UploadFile],

        threshold: int,

    ) -> str:

        if not files:

            raise BadRequestError("Нужно отправить хотя бы один файл")



        if (

            self._ort_session is None

            or self._ort_input_name is None

            or self._ort_output_name is None

        ):

            raise ProcessingError("ONNX-модель не инициализирована")



        job_id = f"job_{int(time.time())}_{user_id}"

        job_dir = self._media_root / job_id

        job_dir.mkdir(parents=True, exist_ok=True)



        saved_paths: List[str] = []

        for upload in files:

            filename = os.path.basename(upload.filename) or "input"

            dest_path = job_dir / filename

            data = await upload.read()

            with open(dest_path, "wb") as f:

                f.write(data)

            saved_paths.append(str(dest_path))



        is_video = False

        if len(saved_paths) == 1:

            ext = Path(saved_paths[0]).suffix.lower()

            if ext in self._video_ext:

                is_video = True



        mode = map_threshold_to_mode(threshold)

        thr_val = THRESHOLDS[mode]

        print(

            f"[analysis_service] new job {job_id}: "

            f"mode={mode}, threshold={thr_val:.2f}"

        )



        job = AnalysisJob(

            id=job_id,

            owner_id=user_id,

            threshold_param=threshold,

            sensitivity_mode=mode,

            status="queued",

            files=saved_paths,

            is_video=is_video,

        )



        project_id = self._create_project(

            user_id=user_id,

            threshold=threshold,

            job_id=job_id,

            source_path=str(job_dir),

        )

        job.project_id = project_id



        with self._lock:

            self._jobs[job_id] = job



        t = threading.Thread(target=self._run_job, args=(job_id,), daemon=True)

        t.start()



        return job_id



    def stop_job(self, user_id: int, job_id: str) -> None:

        job = self._get_job_for_user(job_id, user_id)

        with self._lock:

            job.stop_requested = True

            job.updated_at = time.time()



    def get_status(self, user_id: int, job_id: str) -> Dict[str, Any]:

        job = self._get_job_for_user(job_id, user_id)



        with self._lock:

            total = job.total_frames

            processed = job.processed_frames

            sharp = job.sharp_count

            blur = job.blur_count

            status = job.status

            error = job.error



            if job.results:

                last = job.results[-1]

                current_index = last.index

                current_time_ms = last.timestamp_ms

                current_score = last.score

                current_label = last.label

            else:

                current_index = None

                current_time_ms = None

                current_score = None

                current_label = None



        progress = 0.0

        if total > 0:

            progress = processed / total * 100.0



        sharp_percent = 0.0

        blur_percent = 0.0

        if processed > 0:

            sharp_percent = sharp / processed * 100.0

            blur_percent = blur / processed * 100.0



        return {

            "job_id": job_id,

            "status": status,

            "total_frames": total,

            "processed_frames": processed,

            "progress": progress,

            "sharp_count": sharp,

            "blur_count": blur,

            "sharp_percent": sharp_percent,

            "blur_percent": blur_percent,

            "current_frame_index": current_index,

            "current_time_ms": current_time_ms,

            "current_score": current_score,

            "current_label": current_label,

            "error": error,

        }



    def get_frames(self, user_id: int, job_id: str) -> List[Dict[str, Any]]:

        job = self._get_job_for_user(job_id, user_id)

        with self._lock:

            results = list(job.results)



        return [

            {

                "index": f.index,

                "timestamp_ms": f.timestamp_ms,

                "score": f.score,

                "label": f.label,

            }

            for f in results

        ]



    def export_csv(self, user_id: int, job_id: str) -> str:

        job = self._get_job_for_user(job_id, user_id)

        with self._lock:

            results = list(job.results)



        lines = ["index,timestamp_ms,score,label"]

        for f in results:

            lines.append(f"{f.index},{f.timestamp_ms},{f.score},{f.label}")

        return "\n".join(lines)



    def export_json(self, user_id: int, job_id: str) -> List[Dict[str, Any]]:

        job = self._get_job_for_user(job_id, user_id)

        with self._lock:

            results = list(job.results)



        return [

            {

                "index": f.index,

                "timestamp_ms": f.timestamp_ms,

                "score": f.score,

                "label": f.label,

            }

            for f in results

        ]



    def get_frame_bytes(

        self,

        user_id: int,

        job_id: str,

        frame_index: int,

    ) -> bytes:

        job = self._get_job_for_user(job_id, user_id)



        with self._lock:

            files = list(job.files)

            is_video = job.is_video



        if not files:

            raise BadRequestError("Нет файлов для предпросмотра")



        frame = None



        if is_video:

            video_path = files[0]

            cap = cv2.VideoCapture(video_path)

            if not cap.isOpened():

                raise ProcessingError("Не удалось открыть видеофайл")



            if frame_index < 0:

                frame_index = 0

            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)

            ret, frame = cap.read()

            cap.release()



            if not ret or frame is None:

                raise JobNotFoundError("Кадр не найден в видео")

        else:

            if frame_index < 0 or frame_index >= len(files):

                raise JobNotFoundError("Кадр не найден")

            img_path = files[frame_index]

            frame = cv2.imread(img_path)

            if frame is None:

                raise ProcessingError("Не удалось прочитать файл изображения")



        ok, buf = cv2.imencode(".jpg", frame)

        if not ok:

            raise ProcessingError("Не удалось закодировать кадр")

        return buf.tobytes()



    def _get_job_for_user(self, job_id: str, user_id: int) -> AnalysisJob:

        with self._lock:

            job = self._jobs.get(job_id)

            if not job:

                raise JobNotFoundError("Задача не найдена")

            if job.owner_id != user_id:

                raise AccessDeniedError("Чужая задача")

            return job



    @staticmethod

    def _sigmoid(x: float) -> float:

        return 1.0 / (1.0 + np.exp(-x))



    def _preprocess_frame(self, frame_bgr: np.ndarray) -> np.ndarray:

        img = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

        img = cv2.resize(

            img,

            (self._img_size, self._img_size),

            interpolation=cv2.INTER_AREA,

        )

        img = img.astype(np.float32) / 255.0



        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)

        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

        img = (img - mean) / std



        img = np.transpose(img, (2, 0, 1))

        img = np.expand_dims(img, axis=0)

        return img



    def _classify_frame(self, frame_bgr: np.ndarray, mode: str) -> (float, str):

        if (

            self._ort_session is None

            or self._ort_input_name is None

            or self._ort_output_name is None

        ):

            raise ProcessingError("ONNX-модель не инициализирована")



        x = self._preprocess_frame(frame_bgr)

        logit = self._ort_session.run(

            [self._ort_output_name],

            {self._ort_input_name: x},

        )[0]



        logit_float = float(np.array(logit).reshape(-1)[0])

        p_sharp = self._sigmoid(logit_float)



        thr = THRESHOLDS[mode]

        label = "sharp" if p_sharp >= thr else "blur"

        score = float(max(0.0, min(100.0, p_sharp * 100.0)))

        return score, label



    def _run_job(self, job_id: str) -> None:

        with self._lock:

            job = self._jobs.get(job_id)

            if not job:

                return

            files = list(job.files)

            is_video = job.is_video

            mode = job.sensitivity_mode

            project_id = job.project_id



        try:

            if not files:

                raise ProcessingError("Нет входных файлов")



            total_frames = 0

            if is_video:

                video_path = files[0]

                cap = cv2.VideoCapture(video_path)

                if not cap.isOpened():

                    raise ProcessingError(f"Не удалось открыть видео: {video_path}")

                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0

                cap.release()

            else:

                total_frames = len(files)



            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    return

                job.total_frames = total_frames

                job.status = "running"

                job.updated_at = time.time()



            if project_id:

                self._update_project(

                    project_id,

                    total_frames=total_frames,

                    status="running",

                )



            if is_video:

                self._process_video(job_id, files[0], mode)

            else:

                self._process_images(job_id, files, mode)



            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    return

                if not job.stop_requested:

                    job.status = "done"

                job.updated_at = time.time()



            if project_id:

                final_status = "stopped" if job.stop_requested else "done"

                self._update_project(project_id, status=final_status)



        except AnalysisError as exc:

            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    return

                job.status = "error"

                job.error = str(exc)

                job.updated_at = time.time()

                project_id = job.project_id

            if project_id:

                self._update_project(project_id, status="error")

        except Exception as exc:

            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    return

                job.status = "error"

                job.error = f"Internal error: {exc}"

                job.updated_at = time.time()

                project_id = job.project_id

            if project_id:

                self._update_project(project_id, status="error")



    def _process_video(self, job_id: str, video_path: str, mode: str) -> None:

        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():

            raise ProcessingError(f"Не удалось открыть видео: {video_path}")



        frame_index = 0

        while True:

            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    cap.release()

                    return

                if job.stop_requested:

                    job.status = "stopped"

                    job.updated_at = time.time()

                    project_id = job.project_id

                    cap.release()

                    if project_id:

                        self._update_project(project_id, status="stopped")

                    return



            ret, frame = cap.read()

            if not ret:

                break



            timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))

            score, label = self._classify_frame(frame, mode)



            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    cap.release()

                    return



                job.processed_frames += 1

                if label == "sharp":

                    job.sharp_count += 1

                else:

                    job.blur_count += 1



                job.results.append(

                    FrameResult(

                        index=frame_index,

                        timestamp_ms=timestamp_ms,

                        score=score,

                        label=label,

                    )

                )

                job.updated_at = time.time()

                project_id = job.project_id

                processed_frames = job.processed_frames

                sharp_count = job.sharp_count

                blur_count = job.blur_count



            if project_id:

                self._add_frame_result(

                    project_id=project_id,

                    frame_index=frame_index,

                    time_ms=int(timestamp_ms),

                    score=score,

                    label=label,

                    processed_frames=processed_frames,

                    sharp_count=sharp_count,

                    blur_count=blur_count,

                )



            frame_index += 1



        cap.release()



    def _process_images(self, job_id: str, files: List[str], mode: str) -> None:

        for idx, img_path in enumerate(files):

            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    return

                if job.stop_requested:

                    job.status = "stopped"

                    job.updated_at = time.time()

                    project_id = job.project_id

                    if project_id:

                        self._update_project(project_id, status="stopped")

                    return



            frame = cv2.imread(img_path)

            if frame is None:

                continue



            timestamp_ms = idx * 40

            score, label = self._classify_frame(frame, mode)



            with self._lock:

                job = self._jobs.get(job_id)

                if not job:

                    return



                job.processed_frames += 1

                if label == "sharp":

                    job.sharp_count += 1

                else:

                    job.blur_count += 1



                job.results.append(

                    FrameResult(

                        index=idx,

                        timestamp_ms=int(timestamp_ms),

                        score=score,

                        label=label,

                    )

                )

                job.updated_at = time.time()

                project_id = job.project_id

                processed_frames = job.processed_frames

                sharp_count = job.sharp_count

                blur_count = job.blur_count



            if project_id:

                self._add_frame_result(

                    project_id=project_id,

                    frame_index=idx,

                    time_ms=int(timestamp_ms),

                    score=score,

                    label=label,

                    processed_frames=processed_frames,

                    sharp_count=sharp_count,

                    blur_count=blur_count,

                )





analysis_service = AnalysisService()

