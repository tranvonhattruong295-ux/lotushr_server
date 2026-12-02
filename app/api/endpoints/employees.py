from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models import CongTy, NhanVien, TaiKhoan, TrangThaiTaiKhoan
from app.schemas.hr import EmployeeItem, EmployeeStatusUpdate

router = APIRouter()

STATUS_LABELS = {
    TrangThaiTaiKhoan.HOAT_DONG: "Hoạt động",
    TrangThaiTaiKhoan.CHO_DUYET: "Chờ duyệt",
    TrangThaiTaiKhoan.DA_KHOA: "Đã khóa (Chặn)",
    TrangThaiTaiKhoan.TU_CHOI: "Từ chối",
}

STATUS_MAP = {
    "HOAT_DONG": TrangThaiTaiKhoan.HOAT_DONG,
    "Hoạt động": TrangThaiTaiKhoan.HOAT_DONG,
    "CHO_DUYET": TrangThaiTaiKhoan.CHO_DUYET,
    "Chờ duyệt": TrangThaiTaiKhoan.CHO_DUYET,
    "DA_KHOA": TrangThaiTaiKhoan.DA_KHOA,
    "Đã khóa": TrangThaiTaiKhoan.DA_KHOA,
    "Đã khóa (Chặn)": TrangThaiTaiKhoan.DA_KHOA,
    "TU_CHOI": TrangThaiTaiKhoan.TU_CHOI,
    "Từ chối": TrangThaiTaiKhoan.TU_CHOI,
}

@router.get("", response_model=list[EmployeeItem])
def list_employees(
    companyCode: str = "CT1",
    statusFilter: Optional[str] = None,
    db: Session = Depends(get_db),
):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        return []

    query = db.query(NhanVien).filter(NhanVien.cong_ty_id == company.id)
    employees = query.all()

    result = []
    for emp in employees:
        acc = emp.tai_khoan
        if statusFilter and acc and STATUS_LABELS.get(acc.trang_thai) != statusFilter and acc.trang_thai.value != statusFilter:
            continue
        result.append(
            EmployeeItem(
                id=emp.id,
                code=emp.ma_nhan_vien,
                name=emp.ho_va_ten,
                email=acc.email if acc else "",
                dept=emp.phong_ban.ten_phong_ban if emp.phong_ban else "",
                title=emp.chuc_vu.ten_chuc_danh if emp.chuc_vu else "",
                role=acc.vai_tro.ma_vai_tro.value if acc and acc.vai_tro else "employee",
                accountStatus=STATUS_LABELS.get(acc.trang_thai, "Hoạt động") if acc else "Hoạt động",
                employmentStatus=emp.trang_thai_lam_viec.value,
                faceEnrolled=emp.da_co_face_id,
                companyCode=company.ma_cong_ty,
            )
        )
    return result

@router.post("/{emp_code}/status")
def update_employee_status(
    emp_code: str,
    payload: EmployeeStatusUpdate,
    companyCode: str = "CT1",
    db: Session = Depends(get_db),
):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công ty.")

    emp = (
        db.query(NhanVien)
        .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == emp_code.upper())
        .first()
    )
    if not emp or not emp.tai_khoan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhân viên.")

    new_status = STATUS_MAP.get(payload.accountStatus)
    if not new_status:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Trạng thái tài khoản không hợp lệ.")

    emp.tai_khoan.trang_thai = new_status
    if new_status == TrangThaiTaiKhoan.HOAT_DONG:
        emp.tai_khoan.so_lan_sai = 0
    db.commit()

    return {
        "success": True,
        "empCode": emp.ma_nhan_vien,
        "accountStatus": STATUS_LABELS[new_status],
    }
