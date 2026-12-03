import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base
from app.models.enums import (
    HanhDongDuyet,
    LoaiDon,
    LoaiQuet,
    LyDoChupLai,
    MaVaiTro,
    TenMoHinhAI,
    TrangThaiCa,
    TrangThaiCong,
    TrangThaiCongTy,
    TrangThaiDon,
    TrangThaiLamViec,
    TrangThaiPhongBan,
    TrangThaiTaiKhoan,
)

def generate_cuid() -> str:
    return f"c{uuid.uuid4().hex[:24]}"

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class CongTy(Base):
    __tablename__ = "cong_ty"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    ma_cong_ty: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    ten_cong_ty: Mapped[str] = mapped_column(Text, nullable=False)
    ma_so_thue: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dia_chi: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    email_lien_he: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    so_dien_thoai: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trang_thai: Mapped[TrangThaiCongTy] = mapped_column(
        SAEnum(TrangThaiCongTy, name="TrangThaiCongTy"),
        nullable=False,
        default=TrangThaiCongTy.HOAT_DONG,
    )
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ngay_cap_nhat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    tai_khoan_list: Mapped[list["TaiKhoan"]] = relationship(back_populates="cong_ty")
    phong_ban_list: Mapped[list["PhongBan"]] = relationship(back_populates="cong_ty")
    nhan_vien_list: Mapped[list["NhanVien"]] = relationship(back_populates="cong_ty")
    ca_lam_viec_list: Mapped[list["CaLamViec"]] = relationship(back_populates="cong_ty")
    tram_kiosk_list: Mapped[list["TramKiosk"]] = relationship(back_populates="cong_ty")

class VaiTro(Base):
    __tablename__ = "vai_tro"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    ma_vai_tro: Mapped[MaVaiTro] = mapped_column(
        SAEnum(MaVaiTro, name="MaVaiTro"),
        unique=True,
        nullable=False,
    )
    ten_vai_tro: Mapped[str] = mapped_column(Text, nullable=False)
    mo_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    danh_sach_quyen: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    tai_khoan_list: Mapped[list["TaiKhoan"]] = relationship(back_populates="vai_tro")

class TaiKhoan(Base):
    __tablename__ = "tai_khoan"
    __table_args__ = (
        Index("idx_tai_khoan_loc", "cong_ty_id", "vai_tro_id", "trang_thai"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    cong_ty_id: Mapped[str] = mapped_column(String(32), ForeignKey("cong_ty.id", ondelete="CASCADE"), nullable=False)
    vai_tro_id: Mapped[str] = mapped_column(String(32), ForeignKey("vai_tro.id"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    mat_khau_hash: Mapped[str] = mapped_column(Text, nullable=False)
    trang_thai: Mapped[TrangThaiTaiKhoan] = mapped_column(
        SAEnum(TrangThaiTaiKhoan, name="TrangThaiTaiKhoan"),
        nullable=False,
        default=TrangThaiTaiKhoan.CHO_DUYET,
    )
    so_lan_sai: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lan_dang_nhap_cuoi: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ngay_cap_nhat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    cong_ty: Mapped["CongTy"] = relationship(back_populates="tai_khoan_list")
    vai_tro: Mapped["VaiTro"] = relationship(back_populates="tai_khoan_list")
    nhan_vien: Mapped[Optional["NhanVien"]] = relationship(back_populates="tai_khoan", uselist=False)

class PhongBan(Base):
    __tablename__ = "phong_ban"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    cong_ty_id: Mapped[str] = mapped_column(String(32), ForeignKey("cong_ty.id", ondelete="CASCADE"), nullable=False)
    phong_ban_cha_id: Mapped[Optional[str]] = mapped_column(
        String(32), ForeignKey("phong_ban.id", ondelete="SET NULL"), nullable=True
    )
    ma_phong_ban: Mapped[str] = mapped_column(Text, nullable=False)
    ten_phong_ban: Mapped[str] = mapped_column(Text, nullable=False)
    trang_thai: Mapped[TrangThaiPhongBan] = mapped_column(
        SAEnum(TrangThaiPhongBan, name="TrangThaiPhongBan"),
        nullable=False,
        default=TrangThaiPhongBan.HOAT_DONG,
    )
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    cong_ty: Mapped["CongTy"] = relationship(back_populates="phong_ban_list")
    phong_ban_cha: Mapped[Optional["PhongBan"]] = relationship(remote_side=[id])
    chuc_vu_list: Mapped[list["ChucVu"]] = relationship(back_populates="phong_ban")
    nhan_vien_list: Mapped[list["NhanVien"]] = relationship(back_populates="phong_ban")

class ChucVu(Base):
    __tablename__ = "chuc_vu"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    phong_ban_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("phong_ban.id", ondelete="CASCADE"), nullable=False
    )
    ma_chuc_vu: Mapped[str] = mapped_column(Text, nullable=False)
    ten_chuc_danh: Mapped[str] = mapped_column(Text, nullable=False)
    cap_bac: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    mo_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    phong_ban: Mapped["PhongBan"] = relationship(back_populates="chuc_vu_list")
    nhan_vien_list: Mapped[list["NhanVien"]] = relationship(back_populates="chuc_vu")

class NhanVien(Base):
    __tablename__ = "nhan_vien"
    __table_args__ = (
        UniqueConstraint("cong_ty_id", "ma_nhan_vien", name="uq_nhan_vien_cong_ty_ma"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    tai_khoan_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("tai_khoan.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    cong_ty_id: Mapped[str] = mapped_column(String(32), ForeignKey("cong_ty.id", ondelete="CASCADE"), nullable=False)
    phong_ban_id: Mapped[Optional[str]] = mapped_column(
        String(32), ForeignKey("phong_ban.id", ondelete="SET NULL"), nullable=True
    )
    chuc_vu_id: Mapped[Optional[str]] = mapped_column(
        String(32), ForeignKey("chuc_vu.id", ondelete="SET NULL"), nullable=True
    )
    ma_nhan_vien: Mapped[str] = mapped_column(String(50), nullable=False)
    ho_va_ten: Mapped[str] = mapped_column(Text, nullable=False)
    so_dien_thoai: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ngay_vao_lam: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    trang_thai_lam_viec: Mapped[TrangThaiLamViec] = mapped_column(
        SAEnum(TrangThaiLamViec, name="TrangThaiLamViec"),
        nullable=False,
        default=TrangThaiLamViec.THU_VIEC,
    )
    da_co_face_id: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ngay_cap_nhat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    tai_khoan: Mapped["TaiKhoan"] = relationship(back_populates="nhan_vien")
    cong_ty: Mapped["CongTy"] = relationship(back_populates="nhan_vien_list")
    phong_ban: Mapped[Optional["PhongBan"]] = relationship(back_populates="nhan_vien_list")
    chuc_vu: Mapped[Optional["ChucVu"]] = relationship(back_populates="nhan_vien_list")
    khuon_mat_sinh_trac: Mapped[Optional["KhuonMatSinhTrac"]] = relationship(
        back_populates="nhan_vien", uselist=False
    )
    lich_su_chup_anh_list: Mapped[list["LichSuChupAnh"]] = relationship(back_populates="nguoi_thao_tac")
    phan_ca_list: Mapped[list["PhanCaNhanVien"]] = relationship(back_populates="nhan_vien")
    bang_cong_list: Mapped[list["BangCongNgay"]] = relationship(back_populates="nhan_vien")
    don_tu_list: Mapped[list["DonTu"]] = relationship(back_populates="nhan_vien")
    phe_duyet_list: Mapped[list["PheDuyetDon"]] = relationship(back_populates="nguoi_duyet")

class KhuonMatSinhTrac(Base):
    __tablename__ = "khuon_mat_sinh_trac"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    nhan_vien_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("nhan_vien.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    vector_dac_trung: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    so_chieu_vector: Mapped[int] = mapped_column(Integer, nullable=False, default=128)
    ten_mo_hinh_ai: Mapped[TenMoHinhAI] = mapped_column(
        SAEnum(TenMoHinhAI, name="TenMoHinhAI"),
        nullable=False,
        default=TenMoHinhAI.FACE_API_TINY_V1,
    )
    duong_dan_anh_mau: Mapped[str] = mapped_column(Text, nullable=False)
    diem_nguoi_that: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), nullable=True)
    dang_hoat_dong: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    ngay_dang_ky: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ngay_cap_nhat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    nhan_vien: Mapped["NhanVien"] = relationship(back_populates="khuon_mat_sinh_trac")
    lich_su_chup_anh_list: Mapped[list["LichSuChupAnh"]] = relationship(back_populates="khuon_mat_sinh_trac")

class LichSuChupAnh(Base):
    __tablename__ = "lich_su_chup_anh"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    khuon_mat_sinh_trac_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("khuon_mat_sinh_trac.id", ondelete="CASCADE"), nullable=False
    )
    duong_dan_anh_cu: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duong_dan_anh_moi: Mapped[str] = mapped_column(Text, nullable=False)
    ly_do_chup_lai: Mapped[LyDoChupLai] = mapped_column(
        SAEnum(LyDoChupLai, name="LyDoChupLai"), nullable=False
    )
    nguoi_thao_tac_id: Mapped[str] = mapped_column(String(32), ForeignKey("nhan_vien.id"), nullable=False)
    thong_tin_thiet_bi: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    thoi_gian_thao_tac: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    khuon_mat_sinh_trac: Mapped["KhuonMatSinhTrac"] = relationship(back_populates="lich_su_chup_anh_list")
    nguoi_thao_tac: Mapped["NhanVien"] = relationship(back_populates="lich_su_chup_anh_list")

class CaLamViec(Base):
    __tablename__ = "ca_lam_viec"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    cong_ty_id: Mapped[str] = mapped_column(String(32), ForeignKey("cong_ty.id", ondelete="CASCADE"), nullable=False)
    ma_ca: Mapped[str] = mapped_column(Text, nullable=False)
    ten_ca: Mapped[str] = mapped_column(Text, nullable=False)
    gio_bat_dau: Mapped[str] = mapped_column(Text, nullable=False)
    gio_ket_thuc: Mapped[str] = mapped_column(Text, nullable=False)
    phut_cho_phep_di_muon: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    cong_ty: Mapped["CongTy"] = relationship(back_populates="ca_lam_viec_list")
    phan_ca_list: Mapped[list["PhanCaNhanVien"]] = relationship(back_populates="ca_lam_viec")
    bang_cong_list: Mapped[list["BangCongNgay"]] = relationship(back_populates="ca_lam_viec")

class PhanCaNhanVien(Base):
    __tablename__ = "phan_ca_nhan_vien"
    __table_args__ = (
        UniqueConstraint("nhan_vien_id", "ngay_lam_viec", name="uq_phan_ca_nhan_vien_ngay"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    nhan_vien_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("nhan_vien.id", ondelete="CASCADE"), nullable=False
    )
    ca_lam_viec_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("ca_lam_viec.id", ondelete="CASCADE"), nullable=False
    )
    ngay_lam_viec: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    trang_thai_ca: Mapped[TrangThaiCa] = mapped_column(
        SAEnum(TrangThaiCa, name="TrangThaiCa"),
        nullable=False,
        default=TrangThaiCa.DA_XEP,
    )

    nhan_vien: Mapped["NhanVien"] = relationship(back_populates="phan_ca_list")
    ca_lam_viec: Mapped["CaLamViec"] = relationship(back_populates="phan_ca_list")

class TramKiosk(Base):
    __tablename__ = "tram_kiosk"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    cong_ty_id: Mapped[str] = mapped_column(String(32), ForeignKey("cong_ty.id", ondelete="CASCADE"), nullable=False)
    ma_tram: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    ten_tram: Mapped[str] = mapped_column(Text, nullable=False)
    dia_chi_ip: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    vi_tri_lap_dat: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    cong_ty: Mapped["CongTy"] = relationship(back_populates="tram_kiosk_list")
    luot_quet_list: Mapped[list["LuotQuetCamera"]] = relationship(back_populates="tram_kiosk")

class BangCongNgay(Base):
    __tablename__ = "bang_cong_ngay"
    __table_args__ = (
        UniqueConstraint("nhan_vien_id", "ngay_lam_viec", name="uq_bang_cong_ngay_nv"),
        Index("idx_bang_cong_ngay_trang_thai", "ngay_lam_viec", "trang_thai_cong"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    nhan_vien_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("nhan_vien.id", ondelete="CASCADE"), nullable=False
    )
    ca_lam_viec_id: Mapped[Optional[str]] = mapped_column(
        String(32), ForeignKey("ca_lam_viec.id", ondelete="SET NULL"), nullable=True
    )
    ngay_lam_viec: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    gio_vao_thuc_te: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    gio_ra_thuc_te: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    so_phut_di_muon: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    so_phut_ve_som: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    trang_thai_cong: Mapped[TrangThaiCong] = mapped_column(
        SAEnum(TrangThaiCong, name="TrangThaiCong"),
        nullable=False,
        default=TrangThaiCong.CHO_XU_LY,
    )

    nhan_vien: Mapped["NhanVien"] = relationship(back_populates="bang_cong_list")
    ca_lam_viec: Mapped[Optional["CaLamViec"]] = relationship(back_populates="bang_cong_list")
    luot_quet_list: Mapped[list["LuotQuetCamera"]] = relationship(
        back_populates="bang_cong_ngay", cascade="all, delete-orphan"
    )

class LuotQuetCamera(Base):
    __tablename__ = "luot_quet_camera"
    __table_args__ = (
        Index("idx_luot_quet_cong_ngay_time", "bang_cong_ngay_id", "thoi_gian_quet"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    bang_cong_ngay_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("bang_cong_ngay.id", ondelete="CASCADE"), nullable=False
    )
    tram_kiosk_id: Mapped[Optional[str]] = mapped_column(
        String(32), ForeignKey("tram_kiosk.id", ondelete="SET NULL"), nullable=True
    )
    thoi_gian_quet: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    loai_quet: Mapped[LoaiQuet] = mapped_column(SAEnum(LoaiQuet, name="LoaiQuet"), nullable=False)
    do_khop_phan_tram: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    diem_liveness: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    anh_camera_chup: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    bang_cong_ngay: Mapped["BangCongNgay"] = relationship(back_populates="luot_quet_list")
    tram_kiosk: Mapped[Optional["TramKiosk"]] = relationship(back_populates="luot_quet_list")

class DonTu(Base):
    __tablename__ = "don_tu"
    __table_args__ = (
        Index("idx_don_tu_nv_trang_thai", "nhan_vien_id", "trang_thai_don"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    nhan_vien_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("nhan_vien.id", ondelete="CASCADE"), nullable=False
    )
    loai_don: Mapped[LoaiDon] = mapped_column(SAEnum(LoaiDon, name="LoaiDon"), nullable=False)
    thoi_gian_bat_dau: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    thoi_gian_ket_thuc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ly_do: Mapped[str] = mapped_column(Text, nullable=False)
    anh_dinh_kem: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trang_thai_don: Mapped[TrangThaiDon] = mapped_column(
        SAEnum(TrangThaiDon, name="TrangThaiDon"),
        nullable=False,
        default=TrangThaiDon.CHO_DUYET,
    )
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    ngay_cap_nhat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    nhan_vien: Mapped["NhanVien"] = relationship(back_populates="don_tu_list")
    phe_duyet_list: Mapped[list["PheDuyetDon"]] = relationship(
        back_populates="don_tu", cascade="all, delete-orphan"
    )

class PheDuyetDon(Base):
    __tablename__ = "phe_duyet_don"
    __table_args__ = (
        Index("idx_phe_duyet_don_buoc", "don_tu_id", "thu_tu_buoc"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_cuid)
    don_tu_id: Mapped[str] = mapped_column(String(32), ForeignKey("don_tu.id", ondelete="CASCADE"), nullable=False)
    nguoi_duyet_id: Mapped[str] = mapped_column(String(32), ForeignKey("nhan_vien.id"), nullable=False)
    thu_tu_buoc: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    hanh_dong: Mapped[HanhDongDuyet] = mapped_column(
        SAEnum(HanhDongDuyet, name="HanhDongDuyet"), nullable=False
    )
    y_kien_duyet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    thoi_gian_duyet: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    don_tu: Mapped["DonTu"] = relationship(back_populates="phe_duyet_list")
    nguoi_duyet: Mapped["NhanVien"] = relationship(back_populates="phe_duyet_list")
