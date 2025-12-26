                     

from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session



from .db import Base, engine, get_db

from .models import User

from .routers import auth

from .routers import analysis

from .routers import admin_dashboard

from .routers import admin_models

from .routers import admin_users

from .security import hash_password

from .services.model_service import ensure_default_model



Base.metadata.create_all(bind=engine)



app = FastAPI(

    title="ClarityVision API",

    version="1.0.0",

)



app.add_middleware(

    CORSMiddleware,

    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"],

)



app.include_router(auth.router)

app.include_router(analysis.router)

app.include_router(admin_dashboard.router)

app.include_router(admin_models.router)

app.include_router(admin_users.router)





@app.on_event("startup")

def create_default_users() -> None:

    db: Session = next(get_db())

    try:

        user_client = db.query(User).filter(User.login == "client").first()

        if not user_client:

            user_client = User(

                login="client",

                password_hash=hash_password("client123"),

                role="client",

                is_active=True,

            )

            db.add(user_client)



        user_admin = db.query(User).filter(User.login == "admin").first()

        if not user_admin:

            user_admin = User(

                login="admin",

                password_hash=hash_password("admin123"),

                role="admin",

                is_active=True,

            )

            db.add(user_admin)



        db.commit()

        ensure_default_model(db)

    finally:

        db.close()

