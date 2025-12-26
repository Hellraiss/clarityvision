import os

import time

from pathlib import Path

from typing import List, Optional



from fastapi import UploadFile

from sqlalchemy.orm import Session



from ..models import ModelAsset

from .analysis_service import analysis_service



MODELS_DIR = Path(__file__).resolve().parent.parent / "models"





def _safe_filename(name: str) -> str:

    base = os.path.basename(name) or "model.onnx"

    stem = Path(base).stem

    suffix = Path(base).suffix

    stamp = int(time.time())

    return f"{stem}_{stamp}{suffix}"





def ensure_default_model(db: Session) -> None:

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    default_path = MODELS_DIR / "mobilenetv2_sharpblur.onnx"

    if default_path.exists():

        existing = (

            db.query(ModelAsset)

            .filter(ModelAsset.file_path == str(default_path))

            .first()

        )

        if not existing:

            model = ModelAsset(

                name=default_path.stem,

                version="1.0",

                filename=default_path.name,

                file_path=str(default_path),

                is_active=False,

            )

            db.add(model)

            db.commit()

            db.refresh(model)



    active = (

        db.query(ModelAsset)

        .filter(ModelAsset.is_active.is_(True))

        .order_by(ModelAsset.uploaded_at.desc())

        .first()

    )

    if active and active.file_path:

        analysis_service.set_model_path(Path(active.file_path))

        return



    total = db.query(ModelAsset).count()

    if total == 0 and default_path.exists():

        model = ModelAsset(

            name=default_path.stem,

            version="1.0",

            filename=default_path.name,

            file_path=str(default_path),

            is_active=True,

        )

        db.add(model)

        db.commit()

        db.refresh(model)

        analysis_service.set_model_path(Path(model.file_path))

    elif total > 0:

        analysis_service.set_model_path(None)





def list_models(db: Session) -> List[ModelAsset]:

    ensure_default_model(db)

    return db.query(ModelAsset).order_by(ModelAsset.uploaded_at.desc()).all()





async def upload_model(

    db: Session,

    upload: UploadFile,

    version: Optional[str] = None,

) -> ModelAsset:

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    filename = _safe_filename(upload.filename or "model.onnx")

    dest_path = MODELS_DIR / filename

    data = await upload.read()

    with open(dest_path, "wb") as f:

        f.write(data)



    model = ModelAsset(

        name=dest_path.stem,

        version=version or "1.0",

        filename=dest_path.name,

        file_path=str(dest_path),

        is_active=False,

    )

    db.add(model)

    db.commit()

    db.refresh(model)

    return model





def activate_model(db: Session, model_id: int) -> ModelAsset:

    model = db.query(ModelAsset).filter(ModelAsset.id == model_id).first()

    if not model:

        raise ValueError("Model not found")



    db.query(ModelAsset).update({ModelAsset.is_active: False})

    model.is_active = True

    db.commit()

    db.refresh(model)

    analysis_service.set_model_path(Path(model.file_path))

    return model





def deactivate_model(db: Session, model_id: int) -> ModelAsset:

    model = db.query(ModelAsset).filter(ModelAsset.id == model_id).first()

    if not model:

        raise ValueError("Model not found")



    model.is_active = False

    db.commit()

    db.refresh(model)



    active = db.query(ModelAsset).filter(ModelAsset.is_active.is_(True)).first()

    if not active:

        analysis_service.set_model_path(None)

    return model





def delete_model(db: Session, model_id: int) -> None:

    model = db.query(ModelAsset).filter(ModelAsset.id == model_id).first()

    if not model:

        raise ValueError("Model not found")



    if model.is_active:

        model.is_active = False

        db.commit()

        analysis_service.set_model_path(None)



    try:

        Path(model.file_path).unlink(missing_ok=True)

    except Exception:

        pass



    db.delete(model)

    db.commit()

