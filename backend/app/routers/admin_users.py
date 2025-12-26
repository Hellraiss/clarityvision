from typing import List



from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.orm import Session



from ..db import get_db

from ..schemas import (

    AdminUserCreate,

    AdminUserInfo,

    AdminUserRoleUpdate,

    AdminUserStatusUpdate,

    Message,

)

from ..security import require_admin

from ..services import user_service



router = APIRouter(prefix="/admin/users", tags=["admin-users"])





@router.get("", response_model=List[AdminUserInfo])

def list_users(

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> List[AdminUserInfo]:

    return user_service.list_users(db)





@router.post("", response_model=AdminUserInfo, status_code=status.HTTP_201_CREATED)

def create_user(

    payload: AdminUserCreate,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> AdminUserInfo:

    try:

        return user_service.create_user(db, payload.login, payload.password, payload.role)

    except ValueError as exc:

        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))





@router.patch("/{user_id}/role", response_model=AdminUserInfo)

def change_role(

    user_id: int,

    payload: AdminUserRoleUpdate,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> AdminUserInfo:

    try:

        return user_service.update_role(db, user_id, payload.role)

    except ValueError as exc:

        status_code = status.HTTP_404_NOT_FOUND if "not found" in str(exc).lower() else status.HTTP_400_BAD_REQUEST

        raise HTTPException(status_code=status_code, detail=str(exc))





@router.patch("/{user_id}/status", response_model=AdminUserInfo)

def change_status(

    user_id: int,

    payload: AdminUserStatusUpdate,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> AdminUserInfo:

    try:

        return user_service.update_status(db, user_id, payload.is_active)

    except ValueError as exc:

        status_code = status.HTTP_404_NOT_FOUND if "not found" in str(exc).lower() else status.HTTP_400_BAD_REQUEST

        raise HTTPException(status_code=status_code, detail=str(exc))





@router.delete("/{user_id}", response_model=Message)

def delete_user(

    user_id: int,

    db: Session = Depends(get_db),

    _: object = Depends(require_admin),

) -> Message:

    try:

        user_service.delete_user(db, user_id)

    except ValueError as exc:

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    return Message(detail="User deleted")

