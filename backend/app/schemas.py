from datetime import datetime



from pydantic import BaseModel, Field, ConfigDict





class UserBase(BaseModel):

    login: str = Field(..., min_length=3, max_length=100)





class UserCreate(UserBase):

    password: str = Field(..., min_length=4, max_length=100)





class UserLogin(UserBase):

    password: str = Field(..., min_length=4, max_length=100)





class UserResetPassword(UserBase):

  

    password: str = Field(..., min_length=4, max_length=100)





class UserInfo(BaseModel):

    id: int

    login: str

    role: str

    is_active: bool



    

    model_config = ConfigDict(from_attributes=True)





class AdminUserInfo(BaseModel):

    id: int

    login: str

    role: str

    is_active: bool

    created_at: datetime



    model_config = ConfigDict(from_attributes=True)





class AdminUserCreate(BaseModel):

    login: str = Field(..., min_length=3, max_length=100)

    password: str = Field(..., min_length=4, max_length=100)

    role: str = Field(..., min_length=4, max_length=20)





class AdminUserRoleUpdate(BaseModel):

    role: str = Field(..., min_length=4, max_length=20)





class AdminUserStatusUpdate(BaseModel):

    is_active: bool





class TokenResponse(BaseModel):

    token: str

    user: UserInfo





class Message(BaseModel):

    detail: str











class ProjectCreateResponse(BaseModel):



    project_id: int





class AnalysisRunRequest(BaseModel):



    threshold: int = Field(..., ge=0, le=100)





class AnalysisStatus(BaseModel):



    project_id: int

    status: str

    processed_frames: int

    total_frames: int











class DashboardStats(BaseModel):



    active_model: str

    frames_today: int





class ModelInfo(BaseModel):

    id: int

    name: str

    version: str | None = None

    filename: str

    is_active: bool

    uploaded_at: datetime



    model_config = ConfigDict(from_attributes=True)

