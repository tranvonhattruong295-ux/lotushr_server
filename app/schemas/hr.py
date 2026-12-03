from typing import Optional
from pydantic import BaseModel

class EmployeeItem(BaseModel):
    id: str
    code: str
    name: str
    email: str
    dept: str
    title: str
    role: str
    accountStatus: str
    employmentStatus: str
    faceEnrolled: bool
    companyCode: str

class EmployeeStatusUpdate(BaseModel):
    accountStatus: str
    reason: Optional[str] = None

class EmployeeUpdatePayload(BaseModel):
    name: Optional[str] = None
    dept: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    accountStatus: Optional[str] = None
