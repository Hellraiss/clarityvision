                                        

from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.orm import Session



from ..db import get_db

from ..models import User

from ..schemas import DashboardStats

from ..security import get_current_user

from ..services.dashboard_service import (

    get_frames_processed_today,

    get_active_model_name,

)



router = APIRouter(

    prefix="/admin",

    tags=["admin-dashboard"],

)





def require_admin(current_user: User = Depends(get_current_user)) -> User:

    """
    Общая зависимость для всех админских ручек.
    Гарантирует, что у пользователя роль admin.
    """

    if current_user.role != "admin":

        raise HTTPException(

            status_code=status.HTTP_403_FORBIDDEN,

            detail="Admin access required",

        )

    return current_user





@router.get("/dashboard", response_model=DashboardStats)

def read_dashboard_stats(

    _: User = Depends(require_admin),

    db: Session = Depends(get_db),

) -> DashboardStats:

    """
    Возвращает данные для дашборда:
    - активная модель
    - количество обработанных кадров за сегодня
    """

    active_model = get_active_model_name(db)

    frames_today = get_frames_processed_today(db)



    return DashboardStats(

        active_model=active_model,

        frames_today=frames_today,

    )

