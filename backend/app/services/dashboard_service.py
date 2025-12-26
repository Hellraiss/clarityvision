from datetime import datetime, time

from pathlib import Path



from sqlalchemy.orm import Session



from ..models import FrameResult, ModelAsset





def get_frames_processed_today(db: Session) -> int:

    today = datetime.utcnow().date()

    start = datetime.combine(today, time.min)

    end = datetime.combine(today, time.max)



    return (

        db.query(FrameResult)

        .filter(FrameResult.created_at >= start, FrameResult.created_at <= end)

        .count()

    )





def get_active_model_name(db: Session) -> str:

    base_dir = Path(__file__).resolve().parent.parent

    model_path = base_dir / "models" / "mobilenetv2_sharpblur.onnx"

    active = (

        db.query(ModelAsset)

        .filter(ModelAsset.is_active.is_(True))

        .order_by(ModelAsset.uploaded_at.desc())

        .first()

    )

    if active and active.name:

        return active.name

    return model_path.stem if model_path.exists() else "model_not_found"

