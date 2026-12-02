from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.db.database import get_db
from app.models import (
    ChucVu,
    CongTy,
    MaVaiTro,
    NhanVien,
    PhongBan,
    TaiKhoan,
    TrangThaiCongTy,
    TrangThaiLamViec,
    TrangThaiPhongBan,
    TrangThaiTaiKhoan,
    VaiTro,
)
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    UserProfile,
)

router = APIRouter()

STATUS_LABELS = {
    TrangThaiTaiKhoan.HOAT_DONG: "Hoạt động",
    TrangThaiTaiKhoan.CHO_DUYET: "Chờ duyệt",
    TrangThaiTaiKhoan.DA_KHOA: "Đã khóa (Chặn)",
    TrangThaiTaiKhoan.TU_CHOI: "Từ chối",
}

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

@router.post("/register", response_model=RegisterResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    clean_email = payload.email.strip().lower()
    clean_company = payload.companyCode.strip().upper()

    existing_account = db.query(TaiKhoan).filter(TaiKhoan.email == clean_email).first()
    if existing_account:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email này đã được đăng ký trên hệ thống! Vui lòng đăng nhập.",
        )

    company = db.query(CongTy).filter(CongTy.ma_cong_ty == clean_company).first()
    if not company:
        company = CongTy(
            ma_cong_ty=clean_company,
            ten_cong_ty=f"Doanh nghiệp {clean_company}",
            trang_thai=TrangThaiCongTy.HOAT_DONG,
        )
        db.add(company)
        db.flush()

    employee_role = db.query(VaiTro).filter(VaiTro.ma_vai_tro == MaVaiTro.employee).first()
    if not employee_role:
        employee_role = VaiTro(
            ma_vai_tro=MaVaiTro.employee,
            ten_vai_tro="Nhân viên",
            mo_ta="Chấm công FaceID, xem ca làm việc và gửi đơn từ",
        )
        db.add(employee_role)
        db.flush()

    dept = (
        db.query(PhongBan)
        .filter(PhongBan.cong_ty_id == company.id, PhongBan.ten_phong_ban == payload.dept)
        .first()
    )
    if not dept:
        dept = PhongBan(
            cong_ty_id=company.id,
            ma_phong_ban=f"PB_{len(payload.dept)}",
            ten_phong_ban=payload.dept,
            trang_thai=TrangThaiPhongBan.HOAT_DONG,
        )
        db.add(dept)
        db.flush()

    position_title = payload.title or "Nhân viên chuyên trách"
    position = (
        db.query(ChucVu)
        .filter(ChucVu.phong_ban_id == dept.id, ChucVu.ten_chuc_danh == position_title)
        .first()
    )
    if not position:
        position = ChucVu(
            phong_ban_id=dept.id,
            ma_chuc_vu="NV_CHUYEN_TRACH",
            ten_chuc_danh=position_title,
            cap_bac=1,
        )
        db.add(position)
        db.flush()

    existing_codes = [
        row[0]
        for row in db.query(NhanVien.ma_nhan_vien)
        .filter(NhanVien.cong_ty_id == company.id)
        .all()
    ]
    nv_numbers = [
        int(c.replace("NV", ""))
        for c in existing_codes
        if c.startswith("NV") and c.replace("NV", "").isdigit()
    ]
    next_code = f"NV{max(nv_numbers, default=0) + 1:03d}"

    account = TaiKhoan(
        cong_ty_id=company.id,
        vai_tro_id=employee_role.id,
        email=clean_email,
        mat_khau_hash=hash_password(payload.password),
        trang_thai=TrangThaiTaiKhoan.CHO_DUYET,
    )
    db.add(account)
    db.flush()

    employee = NhanVien(
        tai_khoan_id=account.id,
        cong_ty_id=company.id,
        phong_ban_id=dept.id,
        chuc_vu_id=position.id,
        ma_nhan_vien=next_code,
        ho_va_ten=payload.name.strip(),
        trang_thai_lam_viec=TrangThaiLamViec.THU_VIEC,
        da_co_face_id=False,
    )
    db.add(employee)
    db.commit()

    return RegisterResponse(
        success=True,
        message=f"Hồ sơ đã được chuyển đến HR công ty {clean_company} để phê duyệt.",
        employeeCode=next_code,
        companyCode=clean_company,
        accountStatus="Chờ duyệt",
    )

@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    clean_account = payload.account.strip()
    clean_lower = clean_account.lower()
    clean_upper = clean_account.upper()

    account = (
        db.query(TaiKhoan)
        .outerjoin(NhanVien, NhanVien.tai_khoan_id == TaiKhoan.id)
        .filter(or_(TaiKhoan.email == clean_lower, NhanVien.ma_nhan_vien == clean_upper))
        .first()
    )

    if not account or not account.nhan_vien:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản với email hoặc mã nhân viên này!",
        )

    employee = account.nhan_vien
    company_code = account.cong_ty.ma_cong_ty if account.cong_ty else "CT1"

    if account.trang_thai == TrangThaiTaiKhoan.CHO_DUYET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Tài khoản '{employee.ho_va_ten}' ({employee.ma_nhan_vien}) đang ở trạng thái CHỜ HR DUYỆT vào công ty {company_code}. Vui lòng liên hệ HR phê duyệt trước khi đăng nhập!",
        )

    if account.trang_thai == TrangThaiTaiKhoan.DA_KHOA:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Tài khoản '{employee.ho_va_ten}' ({employee.ma_nhan_vien}) đã bị BỘ PHẬN NHÂN SỰ KHÓA / CHẶN! Không thể đăng nhập vào hệ thống.",
        )

    if account.trang_thai == TrangThaiTaiKhoan.TU_CHOI:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Hồ sơ đăng ký tài khoản của bạn đã bị Bộ phận Nhân sự từ chối gia nhập công ty {company_code}.",
        )

    if not verify_password(payload.password, account.mat_khau_hash):
        account.so_lan_sai += 1
        if account.so_lan_sai >= 5:
            account.trang_thai = TrangThaiTaiKhoan.DA_KHOA
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Mật khẩu không chính xác! Vui lòng thử lại.",
        )

    account.so_lan_sai = 0
    account.lan_dang_nhap_cuoi = datetime.now(timezone.utc)
    db.commit()

    role_code = account.vai_tro.ma_vai_tro.value if account.vai_tro else "employee"
    dept_name = employee.phong_ban.ten_phong_ban if employee.phong_ban else "Chưa phân bổ"
    status_label = STATUS_LABELS.get(account.trang_thai, "Hoạt động")

    token = create_access_token(
        {
            "sub": account.id,
            "empCode": employee.ma_nhan_vien,
            "role": role_code,
            "companyCode": company_code,
        }
    )

    profile = UserProfile(
        id=employee.id,
        code=employee.ma_nhan_vien,
        name=employee.ho_va_ten,
        email=account.email,
        dept=dept_name,
        role=role_code,
        accountStatus=status_label,
        companyCode=company_code,
    )

    return LoginResponse(
        success=True,
        message=f"Đăng nhập thành công. Chào mừng {employee.ho_va_ten} quay lại hệ thống.",
        token=token,
        role=role_code,
        user=profile,
    )
