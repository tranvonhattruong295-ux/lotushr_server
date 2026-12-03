from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models import ChucVu, CongTy, NhanVien, PhongBan, TaiKhoan, TrangThaiLamViec, TrangThaiPhongBan, TrangThaiTaiKhoan
from app.schemas.hr import EmployeeItem, EmployeeStatusUpdate, EmployeeUpdatePayload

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


@router.put("/{emp_code}")
def update_employee_profile(
    emp_code: str,
    payload: EmployeeUpdatePayload,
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

    if payload.name and payload.name.strip():
        emp.ho_va_ten = payload.name.strip()

    if payload.email and payload.email.strip():
        new_email = payload.email.strip().lower()
        if new_email != emp.tai_khoan.email:
            dup = db.query(TaiKhoan).filter(TaiKhoan.email == new_email, TaiKhoan.id != emp.tai_khoan.id).first()
            if dup:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email này đã được tài khoản khác sử dụng.")
            emp.tai_khoan.email = new_email

    if payload.dept and payload.dept.strip():
        dept_obj = (
            db.query(PhongBan)
            .filter(PhongBan.cong_ty_id == company.id, PhongBan.ten_phong_ban == payload.dept.strip())
            .first()
        )
        if not dept_obj:
            dept_obj = PhongBan(
                cong_ty_id=company.id,
                ma_phong_ban=f"PB_{len(payload.dept.strip())}_{emp.ma_nhan_vien}",
                ten_phong_ban=payload.dept.strip(),
                trang_thai=TrangThaiPhongBan.HOAT_DONG,
            )
            db.add(dept_obj)
            db.flush()
        emp.phong_ban_id = dept_obj.id

    if payload.title and payload.title.strip():
        target_dept_id = emp.phong_ban_id
        pos_obj = (
            db.query(ChucVu)
            .filter(ChucVu.phong_ban_id == target_dept_id, ChucVu.ten_chuc_danh == payload.title.strip())
            .first()
        )
        if not pos_obj and target_dept_id:
            pos_obj = ChucVu(
                phong_ban_id=target_dept_id,
                ma_chuc_vu=f"CV_{emp.ma_nhan_vien}",
                ten_chuc_danh=payload.title.strip(),
                cap_bac=1,
            )
            db.add(pos_obj)
            db.flush()
        if pos_obj:
            emp.chuc_vu_id = pos_obj.id

    if payload.accountStatus and payload.accountStatus in STATUS_MAP:
        new_status = STATUS_MAP[payload.accountStatus]
        emp.tai_khoan.trang_thai = new_status
        if new_status == TrangThaiTaiKhoan.HOAT_DONG:
            emp.tai_khoan.so_lan_sai = 0

    db.commit()
    return {
        "success": True,
        "empCode": emp.ma_nhan_vien,
    }


@router.delete("/{emp_code}")
def delete_employee_profile(
    emp_code: str,
    companyCode: str = "CT1",
    db: Session = Depends(get_db),
):
    if emp_code.upper() == "AD001":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tài khoản Quản trị viên tối cao AD001 được bảo vệ vĩnh viễn.")

    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công ty.")

    emp = (
        db.query(NhanVien)
        .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == emp_code.upper())
        .first()
    )
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhân viên.")

    account = emp.tai_khoan
    db.delete(emp)
    if account:
        db.delete(account)
    db.commit()
    return {"success": True, "empCode": emp_code.upper()}
