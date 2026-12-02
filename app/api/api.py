from fastapi import APIRouter
from app.api.endpoints import attendance, auth, employees, face, requests

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(employees.router, prefix="/employees", tags=["Employees & HR"])
api_router.include_router(face.router, prefix="/face", tags=["FaceID Biometrics"])
api_router.include_router(attendance.router, prefix="/attendance", tags=["Attendance & Shifts"])
api_router.include_router(requests.router, prefix="/requests", tags=["Requests & Approvals"])
