from typing import Optional



from fastapi import APIRouter, Depends, Header, HTTPException, status

from sqlalchemy.orm import Session



from ..db import get_db

from ..models import AuthToken, User

from ..schemas import (

    Message,

    TokenResponse,

    UserCreate,

    UserInfo,

    UserLogin,

    UserResetPassword,

)

from ..security import (

    hash_password,

    verify_password,

    create_token,

    get_current_user,

)



router = APIRouter(prefix="/api/auth", tags=["auth"])





                                   



@router.post("/register", response_model=UserInfo, status_code=status.HTTP_201_CREATED)

def register(payload: UserCreate, db: Session = Depends(get_db)) -> UserInfo:

    existing = db.query(User).filter(User.login == payload.login).first()

    if existing:

        raise HTTPException(

            status_code=status.HTTP_400_BAD_REQUEST,

            detail="Login already exists",

        )



    user = User(

        login=payload.login,

        password_hash=hash_password(payload.password),

        role="client",

        is_active=True,

    )

    db.add(user)

    db.commit()

    db.refresh(user)

    return user





                             



@router.post("/login", response_model=TokenResponse)

def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:

    user = db.query(User).filter(User.login == payload.login).first()

    if not user or not verify_password(payload.password, user.password_hash):

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Invalid login or password",

        )



    if not user.is_active:

        raise HTTPException(

            status_code=status.HTTP_403_FORBIDDEN,

            detail="User is inactive",

        )



    from datetime import datetime

    user.last_login = datetime.utcnow()

    db.commit()

    db.refresh(user)



    token = create_token(user, db)

    return TokenResponse(token=token.token, user=user)





                                            



@router.get("/me", response_model=UserInfo)

def me(current_user: User = Depends(get_current_user)) -> UserInfo:

    return current_user





                                    



@router.post("/reset-password", response_model=Message)

def reset_password(

    payload: UserResetPassword,

    db: Session = Depends(get_db),

) -> Message:

    user = db.query(User).filter(User.login == payload.login).first()

    if not user:

        raise HTTPException(

            status_code=status.HTTP_404_NOT_FOUND,

            detail="User not found",

        )



    user.password_hash = hash_password(payload.password)

    db.commit()

    return Message(detail="Password updated")





                             



@router.post("/logout", response_model=Message)

def logout(

    db: Session = Depends(get_db),

    authorization: Optional[str] = Header(default=None, alias="Authorization"),

) -> Message:

    if not authorization:

        return Message(detail="Already logged out")



    parts = authorization.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":

        return Message(detail="Already logged out")



    token_value = parts[1]

    token_obj = db.query(AuthToken).filter(AuthToken.token == token_value).first()

    if token_obj:

        db.delete(token_obj)

        db.commit()



    return Message(detail="Logged out")

