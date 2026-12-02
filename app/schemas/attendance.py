from typing import Optional
from pydantic import BaseModel

class CheckinRequest(BaseModel):
    empCode: str
    companyCode: str = "CT1"
    stationCode: Optional[str] = "KIOSK_SANH_A"
    punchType: str = "CHECK_IN"
    similarity: Optional[float] = 95.0
    livenessScore: Optional[float] = 99.0
    snapshotUrl: Optional[str] = None

class AttendanceLogItem(BaseModel):
    id: str
    date: str
    empCode: str
    empName: str
    dept: str
    checkIn: str
    checkOut: str
    lateMinutes: int
    status: str
    similarity: Optional[float] = None
    snapshotUrl: Optional[str] = None

class ShiftItem(BaseModel):
    id: str
    code: str
    name: str
    startTime: str
    endTime: str
    graceLateMinutes: int
