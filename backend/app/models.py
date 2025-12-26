from datetime import datetime



from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Float

from sqlalchemy.orm import relationship



from .db import Base





class User(Base):

    __tablename__ = "users"



    id = Column(Integer, primary_key=True, index=True)

    login = Column(String(100), unique=True, index=True, nullable=False)

    password_hash = Column(String(200), nullable=False)

    role = Column(String(20), nullable=False, default="client")  

    is_active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    last_login = Column(DateTime, nullable=True)



    tokens = relationship(

        "AuthToken",

        back_populates="user",

        cascade="all, delete",

    )





    projects = relationship(

        "Project",

        back_populates="user",

        cascade="all, delete-orphan",

    )





class AuthToken(Base):

    __tablename__ = "auth_tokens"



    id = Column(Integer, primary_key=True, index=True)

    token = Column(String(200), unique=True, index=True, nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)



    user = relationship("User", back_populates="tokens")





class Project(Base):



    __tablename__ = "projects"



    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)



    name = Column(String(255), nullable=True)  

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)





    status = Column(String(20), nullable=False, default="new")





    source_path = Column(String(500), nullable=False)





    total_frames = Column(Integer, nullable=False, default=0)

    processed_frames = Column(Integer, nullable=False, default=0)

    sharp_count = Column(Integer, nullable=False, default=0)

    blur_count = Column(Integer, nullable=False, default=0)





    current_frame_index = Column(Integer, nullable=False, default=0)

    current_time_ms = Column(Integer, nullable=False, default=0)





    threshold = Column(Integer, nullable=True)



    user = relationship("User", back_populates="projects")



    frames = relationship(

        "FrameResult",

        back_populates="project",

        cascade="all, delete-orphan",

    )





class FrameResult(Base):



    __tablename__ = "frame_results"



    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)



    frame_index = Column(Integer, nullable=False) 

    time_ms = Column(Integer, nullable=False)     

    score = Column(Float, nullable=False)          

    label = Column(String(10), nullable=False)    



    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)



    project = relationship("Project", back_populates="frames")





class ModelAsset(Base):



    __tablename__ = "model_assets"



    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(255), nullable=False)

    version = Column(String(50), nullable=True)

    filename = Column(String(255), nullable=False)

    file_path = Column(String(500), nullable=False)

    is_active = Column(Boolean, nullable=False, default=False)

    uploaded_at = Column(DateTime, nullable=False, default=datetime.utcnow)

