from typing import Optional
from pydantic import BaseModel

class FaceEnrollRequest(BaseModel):
    empCode: str
    companyCode: str = "CT1"
    snapshotBase64: str
    descriptor: Optional[list[float]] = None
    modelName: str = "photo-only-v1"
    livenessScore: Optional[float] = 0.98
    reason: str = "DANG_KY_MOI"
    actorEmpCode: Optional[str] = None
    deviceInfo: Optional[str] = "Webcam"

class FaceEnrollResponse(BaseModel):
    success: bool
    message: str
    empCode: str
    faceProfileId: str
    enrolledAt: str

class FaceProfileItem(BaseModel):
    empCode: str
    name: str
    dept: str
    title: str
    accountStatus: str
    descriptor: Optional[list[float]] = None
    snapshotUrl: Optional[str] = None
    modelName: str

class FaceCompareRequest(BaseModel):
    empCode: str
    companyCode: str = "CT1"
    liveImageBase64: str

class FaceCompareResponse(BaseModel):
    matched: bool
    similarity: float
    empCode: str
    empName: str
    registeredPhotoUrl: Optional[str] = None
