from sqlalchemy import inspect, text
from app.core.security import hash_password
from app.db.database import Base, SessionLocal, engine
from app.models.enums import (
    MaVaiTro,
    TrangThaiCongTy,
    TrangThaiLamViec,
    TrangThaiPhongBan,
    TrangThaiTaiKhoan,
)
from app.models.tables import (
    CaLamViec,
    ChucVu,
    CongTy,
    NhanVien,
    PhongBan,
    TaiKhoan,
    TramKiosk,
    VaiTro,
)

def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    insp = inspect(engine)
    if insp.has_table("don_tu"):
        cols = [c["name"] for c in insp.get_columns("don_tu")]
        if "anh_dinh_kem" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE don_tu ADD COLUMN anh_dinh_kem TEXT"))
    db = SessionLocal()
    try:
        existing_company = db.query(CongTy).filter(CongTy.ma_cong_ty == "CT1").first()
        if existing_company:
            return

        company = CongTy(
            ma_cong_ty="CT1",
            ten_cong_ty="Công ty Cổ phần Công nghệ LotusHR",
            ma_so_thue="0109998888",
            dia_chi="Tầng 12, Tòa nhà Lotus Tech, Hà Nội",
            email_lien_he="contact@lotushr.vn",
            so_dien_thoai="1900 8888",
            trang_thai=TrangThaiCongTy.HOAT_DONG,
        )
        db.add(company)
        db.flush()

        role_admin = VaiTro(
            ma_vai_tro=MaVaiTro.admin,
            ten_vai_tro="Quản trị viên",
            mo_ta="Toàn quyền hệ thống, cấu hình Kiosk và nhật ký an ninh",
        )
        role_hr = VaiTro(
            ma_vai_tro=MaVaiTro.hr,
            ten_vai_tro="Nhân sự HR",
            mo_ta="Duyệt tài khoản mới, quản lý nhân sự, chấm công toàn công ty",
        )
        role_manager = VaiTro(
            ma_vai_tro=MaVaiTro.manager,
            ten_vai_tro="Quản lý phòng ban",
            mo_ta="Phê duyệt đơn xin nghỉ phép và giải trình chấm công",
        )
        role_employee = VaiTro(
            ma_vai_tro=MaVaiTro.employee,
            ten_vai_tro="Nhân viên",
            mo_ta="Chấm công FaceID, xem ca làm việc và gửi đơn từ",
        )
        db.add_all([role_admin, role_hr, role_manager, role_employee])
        db.flush()

        dept_tech = PhongBan(
            cong_ty_id=company.id,
            ma_phong_ban="TECH",
            ten_phong_ban="Phòng Kỹ thuật & Công nghệ",
            trang_thai=TrangThaiPhongBan.HOAT_DONG,
        )
        dept_hr = PhongBan(
            cong_ty_id=company.id,
            ma_phong_ban="HR",
            ten_phong_ban="Phòng Nhân sự (HR)",
            trang_thai=TrangThaiPhongBan.HOAT_DONG,
        )
        dept_sec = PhongBan(
            cong_ty_id=company.id,
            ma_phong_ban="SEC",
            ten_phong_ban="Phòng Hạ tầng & Bảo mật",
            trang_thai=TrangThaiPhongBan.HOAT_DONG,
        )
        db.add_all([dept_tech, dept_hr, dept_sec])
        db.flush()

        pos_dev = ChucVu(
            phong_ban_id=dept_tech.id,
            ma_chuc_vu="DEV",
            ten_chuc_danh="Kỹ sư Phần mềm",
            cap_bac=1,
        )
        pos_tech_mgr = ChucVu(
            phong_ban_id=dept_tech.id,
            ma_chuc_vu="TECH_MGR",
            ten_chuc_danh="Trưởng phòng Kỹ thuật",
            cap_bac=4,
        )
        pos_hr_exec = ChucVu(
            phong_ban_id=dept_hr.id,
            ma_chuc_vu="HR_EXEC",
            ten_chuc_danh="Chuyên viên Nhân sự",
            cap_bac=2,
        )
        pos_sysadmin = ChucVu(
            phong_ban_id=dept_sec.id,
            ma_chuc_vu="SYSADMIN",
            ten_chuc_danh="Quản trị Hệ thống",
            cap_bac=4,
        )
        db.add_all([pos_dev, pos_tech_mgr, pos_hr_exec, pos_sysadmin])
        db.flush()

        shift_hc = CaLamViec(
            cong_ty_id=company.id,
            ma_ca="CA_HANH_CHINH",
            ten_ca="Ca Hành chính (08:00 - 17:30)",
            gio_bat_dau="08:00",
            gio_ket_thuc="17:30",
            phut_cho_phep_di_muon=5,
        )
        kiosk_main = TramKiosk(
            cong_ty_id=company.id,
            ma_tram="KIOSK_SANH_A",
            ten_tram="Trạm Sảnh A",
            dia_chi_ip="192.168.1.100",
            vi_tri_lap_dat="Cửa chính Sảnh A",
        )
        db.add_all([shift_hc, kiosk_main])

        default_hash = hash_password("123")
        seed_staff = [
            ("an.nguyen@lotushr.vn", role_employee.id, dept_tech.id, pos_dev.id, "NV001", "Nguyễn Văn An"),
            ("tuan.le@lotushr.vn", role_manager.id, dept_tech.id, pos_tech_mgr.id, "QL003", "Lê Minh Tuấn"),
            ("ha.tran@lotushr.vn", role_hr.id, dept_hr.id, pos_hr_exec.id, "HR002", "Trần Thu Hà"),
            ("bao.pham@lotushr.vn", role_admin.id, dept_sec.id, pos_sysadmin.id, "AD001", "Phạm Quốc Bảo"),
        ]

        for email, role_id, dept_id, pos_id, emp_code, full_name in seed_staff:
            account = TaiKhoan(
                cong_ty_id=company.id,
                vai_tro_id=role_id,
                email=email,
                mat_khau_hash=default_hash,
                trang_thai=TrangThaiTaiKhoan.HOAT_DONG,
            )
            db.add(account)
            db.flush()

            employee = NhanVien(
                tai_khoan_id=account.id,
                cong_ty_id=company.id,
                phong_ban_id=dept_id,
                chuc_vu_id=pos_id,
                ma_nhan_vien=emp_code,
                ho_va_ten=full_name,
                trang_thai_lam_viec=TrangThaiLamViec.CHINH_THUC,
                da_co_face_id=False,
            )
            db.add(employee)

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
