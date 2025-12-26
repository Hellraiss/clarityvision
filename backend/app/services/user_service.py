from typing import List



from sqlalchemy.orm import Session



from ..models import User

from ..security import hash_password



ALLOWED_ROLES = {"admin", "client"}





def list_users(db: Session) -> List[User]:

    return db.query(User).order_by(User.created_at.desc()).all()





def create_user(db: Session, login: str, password: str, role: str) -> User:

    if role not in ALLOWED_ROLES:

        raise ValueError("Invalid role")



    existing = db.query(User).filter(User.login == login).first()

    if existing:

        raise ValueError("Login already exists")



    user = User(

        login=login,

        password_hash=hash_password(password),

        role=role,

        is_active=True,

    )

    db.add(user)

    db.commit()

    db.refresh(user)

    return user





def update_role(db: Session, user_id: int, role: str) -> User:

    if role not in ALLOWED_ROLES:

        raise ValueError("Invalid role")



    user = db.query(User).filter(User.id == user_id).first()

    if not user:

        raise ValueError("User not found")



    user.role = role

    db.commit()

    db.refresh(user)

    return user





def update_status(db: Session, user_id: int, is_active: bool) -> User:

    user = db.query(User).filter(User.id == user_id).first()

    if not user:

        raise ValueError("User not found")



    user.is_active = is_active

    db.commit()

    db.refresh(user)

    return user





def delete_user(db: Session, user_id: int) -> None:

    user = db.query(User).filter(User.id == user_id).first()

    if not user:

        raise ValueError("User not found")



    db.delete(user)

    db.commit()

