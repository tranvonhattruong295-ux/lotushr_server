from typing import Optional
from pydantic import BaseModel

class RegisterRequest(BaseModel):
    companyCode: str
    name: str
    email: str
    dept: str
    title: Optional[str] = "Nhân viên chuyên trách"
    password: str
    faceConsent: Optional[bool] = True

class LoginRequest(BaseModel):
    account: str
    password: str

class UserProfile(BaseModel):
    id: Optional[str] = None
    code: str
    name: str
    email: str
    dept: str
    role: str
    accountStatus: str
    companyCode: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    token: str
    role: str
    user: UserProfile

class RegisterResponse(BaseModel):
    success: bool
    message: str
    employeeCode: str
    companyCode: str
    accountStatus: str
