from typing import Optional
from pydantic import BaseModel

class CreateRequestPayload(BaseModel):
    empCode: str
    companyCode: str = "CT1"
    requestType: str
    startTime: str
    endTime: str
    reason: str
    attachmentBase64: Optional[str] = None

class ApproveRequestPayload(BaseModel):
    approverEmpCode: str
    action: str
    note: Optional[str] = None
    stepOrder: int = 1

class RequestItem(BaseModel):
    id: str
    empCode: str
    empName: str
    dept: str
    requestType: str
    startTime: str
    endTime: str
    reason: str
    attachmentUrl: Optional[str] = None
    approverNote: Optional[str] = None
    status: str
    createdAt: str
