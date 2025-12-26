from typing import List, Optional



from fastapi import (

    APIRouter,

    Depends,

    File,

    Form,

    Header,

    HTTPException,

    Query,

    Response,

    UploadFile,

    status,

)

from pydantic import BaseModel

from sqlalchemy.orm import Session



from ..db import get_db

from ..models import AuthToken, User

from ..security import require_client

from ..services.analysis_service import (

    AccessDeniedError,

    AnalysisError,

    BadRequestError,

    JobNotFoundError,

    ProcessingError,

    analysis_service,

)



router = APIRouter(

    prefix="/analysis",

    tags=["analysis"],

)





class StartResponse(BaseModel):

    job_id: str





class AnalysisStatus(BaseModel):

    job_id: str

    status: str

    total_frames: int

    processed_frames: int

    progress: float

    sharp_count: int

    blur_count: int

    sharp_percent: float

    blur_percent: float



    current_frame_index: Optional[int] = None

    current_time_ms: Optional[int] = None

    current_score: Optional[float] = None

    current_label: Optional[str] = None



    error: Optional[str] = None





class FrameInfo(BaseModel):

    index: int

    timestamp_ms: int

    score: float

    label: str





def _map_error(exc: AnalysisError) -> HTTPException:

    if isinstance(exc, JobNotFoundError):

        return HTTPException(

            status_code=status.HTTP_404_NOT_FOUND,

            detail=str(exc),

        )

    if isinstance(exc, AccessDeniedError):

        return HTTPException(

            status_code=status.HTTP_403_FORBIDDEN,

            detail=str(exc),

        )

    if isinstance(exc, BadRequestError):

        return HTTPException(

            status_code=status.HTTP_400_BAD_REQUEST,

            detail=str(exc),

        )

    if isinstance(exc, ProcessingError):

        return HTTPException(

            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,

            detail=str(exc),

        )

    return HTTPException(

        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,

        detail="Internal analysis error",

    )





def _resolve_user_for_frame(

    db: Session,

    authorization: Optional[str],

    token_qs: Optional[str],

) -> User:



    if authorization:

        parts = authorization.split()

        if len(parts) == 2 and parts[0].lower() == "bearer":

            token_val = parts[1]

            token_obj = (

                db.query(AuthToken).filter(AuthToken.token == token_val).first()

            )

            if token_obj and token_obj.user and token_obj.user.is_active:

                return token_obj.user





    if token_qs:

        token_obj = db.query(AuthToken).filter(AuthToken.token == token_qs).first()

        if token_obj and token_obj.user and token_obj.user.is_active:

            return token_obj.user





    raise AccessDeniedError("Not authenticated")





@router.post("/start", response_model=StartResponse)

async def start_analysis(

    threshold: int = Form(..., ge=0, le=100),

    files: List[UploadFile] = File(...),

    current_user: User = Depends(require_client),

):

    try:

      job_id = await analysis_service.start_job(

          user_id=current_user.id,

          files=files,

          threshold=threshold,

      )

      return StartResponse(job_id=job_id)

    except AnalysisError as exc:

      raise _map_error(exc)





@router.post("/{job_id}/stop")

def stop_analysis(

    job_id: str,

    current_user: User = Depends(require_client),

):

    try:

        analysis_service.stop_job(current_user.id, job_id)

        return {"detail": "Остановка запрошена"}

    except AnalysisError as exc:

        raise _map_error(exc)





@router.get("/{job_id}/status", response_model=AnalysisStatus)

def get_status(

    job_id: str,

    current_user: User = Depends(require_client),

):

    try:

        data = analysis_service.get_status(current_user.id, job_id)

        return AnalysisStatus(**data)

    except AnalysisError as exc:

        raise _map_error(exc)





@router.get("/{job_id}/frames", response_model=List[FrameInfo])

def get_frames(

    job_id: str,

    current_user: User = Depends(require_client),

):

    try:

        frames = analysis_service.get_frames(current_user.id, job_id)

        return [FrameInfo(**f) for f in frames]

    except AnalysisError as exc:

        raise _map_error(exc)





@router.get("/{job_id}/export/csv")

def export_csv(

    job_id: str,

    current_user: User = Depends(require_client),

):

    try:

        csv_data = analysis_service.export_csv(current_user.id, job_id)

        filename = f"frames_{job_id}.csv"

        return Response(

            content=csv_data,

            media_type="text/csv; charset=utf-8",

            headers={"Content-Disposition": f'attachment; filename="{filename}"'},

        )

    except AnalysisError as exc:

        raise _map_error(exc)





@router.get("/{job_id}/export/json")

def export_json(

    job_id: str,

    current_user: User = Depends(require_client),

):

    try:

        return analysis_service.export_json(current_user.id, job_id)

    except AnalysisError as exc:

        raise _map_error(exc)





@router.get("/{job_id}/frame/{frame_index}")

def get_frame_image(

    job_id: str,

    frame_index: int,

    db: Session = Depends(get_db),

    authorization: Optional[str] = Header(default=None, alias="Authorization"),

    token: Optional[str] = Query(default=None),

):



    try:

        user = _resolve_user_for_frame(db, authorization, token)



        if user.role != "client":

            raise AccessDeniedError("Client access required")



        data = analysis_service.get_frame_bytes(user.id, job_id, frame_index)

        return Response(content=data, media_type="image/jpeg")

    except AnalysisError as exc:

        raise _map_error(exc)

