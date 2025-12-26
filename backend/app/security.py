                         

import hashlib

import os

from typing import Optional



from fastapi import Depends, Header, HTTPException, status

from sqlalchemy.orm import Session



from .db import get_db

from .models import AuthToken, User



                                             

SECRET_SALT = "clarityvision_super_salt_2025"





def hash_password(password: str) -> str:

    """
    Простой SHA256 с солью. Для учебного проекта достаточно.
    """

    data = (password + SECRET_SALT).encode("utf-8")

    return hashlib.sha256(data).hexdigest()





def verify_password(password: str, password_hash: str) -> bool:

    return hash_password(password) == password_hash





def _generate_raw_token() -> str:

    return hashlib.sha256(os.urandom(32)).hexdigest()





def create_token(user: User, db: Session) -> AuthToken:

    token_value = _generate_raw_token()

    token = AuthToken(token=token_value, user_id=user.id)

    db.add(token)

    db.commit()

    db.refresh(token)

    return token





def get_current_user(

    db: Session = Depends(get_db),

    authorization: Optional[str] = Header(default=None, alias="Authorization"),

) -> User:

    if not authorization:

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Not authenticated",

        )



    parts = authorization.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Invalid authorization header",

        )



    token_value = parts[1]

    token_obj = db.query(AuthToken).filter(AuthToken.token == token_value).first()

    if not token_obj:

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="Invalid token",

        )



    user = token_obj.user

    if not user or not user.is_active:

        raise HTTPException(

            status_code=status.HTTP_401_UNAUTHORIZED,

            detail="User is inactive or missing",

        )



    return user





def require_admin(current_user: User = Depends(get_current_user)) -> User:

    if current_user.role != "admin":

        raise HTTPException(

            status_code=status.HTTP_403_FORBIDDEN,

            detail="Admin access required",

        )

    return current_user





def require_client(current_user: User = Depends(get_current_user)) -> User:

    if current_user.role != "client":

        raise HTTPException(

            status_code=status.HTTP_403_FORBIDDEN,

            detail="Client access required",

        )

    return current_user

