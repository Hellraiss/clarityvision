from typing import List, Optional



from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from sqlalchemy.orm import Session



from ..db import get_db

from ..schemas import Message, ModelInfo

from ..security import require_admin

from ..services import model_service



router = APIRouter(prefix="/admin/models", tags=["admin-models"])





@router.get("", response_model=List[ModelInfo])

def list_models(

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> List[ModelInfo]:

    return model_service.list_models(db)





@router.post("/upload", response_model=ModelInfo, status_code=status.HTTP_201_CREATED)

async def upload_model(

    file: UploadFile = File(...),

    version: Optional[str] = Form(None),

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> ModelInfo:

    try:

        return await model_service.upload_model(db, file, version)

    except Exception as exc:

        raise HTTPException(

            status_code=status.HTTP_400_BAD_REQUEST,

            detail=str(exc),

        )





@router.post("/{model_id}/activate", response_model=ModelInfo)

def activate_model(

    model_id: int,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> ModelInfo:

    try:

        return model_service.activate_model(db, model_id)

    except ValueError as exc:

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))





@router.post("/{model_id}/deactivate", response_model=ModelInfo)

def deactivate_model(

    model_id: int,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> ModelInfo:

    try:

        return model_service.deactivate_model(db, model_id)

    except ValueError as exc:

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))





@router.delete("/{model_id}", response_model=Message)

def delete_model(

    model_id: int,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> Message:

    try:

        model_service.delete_model(db, model_id)

    except ValueError as exc:

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    return Message(detail="Model deleted")

