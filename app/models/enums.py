import enum

class TrangThaiCongTy(str, enum.Enum):
    HOAT_DONG = "HOAT_DONG"
    TAM_KHOA = "TAM_KHOA"

class MaVaiTro(str, enum.Enum):
    admin = "admin"
    hr = "hr"
    manager = "manager"
    employee = "employee"

class TrangThaiTaiKhoan(str, enum.Enum):
    HOAT_DONG = "HOAT_DONG"
    CHO_DUYET = "CHO_DUYET"
    DA_KHOA = "DA_KHOA"
    TU_CHOI = "TU_CHOI"

class TrangThaiPhongBan(str, enum.Enum):
    HOAT_DONG = "HOAT_DONG"
    GIAI_THE = "GIAI_THE"

class TrangThaiLamViec(str, enum.Enum):
    THU_VIEC = "THU_VIEC"
    CHINH_THUC = "CHINH_THUC"
    NGHI_VIEC = "NGHI_VIEC"

class TenMoHinhAI(str, enum.Enum):
    FACE_API_TINY_V1 = "face-api-tiny-v1"
    ARCFACE_R50 = "arcface-r50"

class LyDoChupLai(str, enum.Enum):
    DANG_KY_MOI = "DANG_KY_MOI"
    THAY_DOI_NGOAI_HINH = "THAY_DOI_NGOAI_HINH"
    HR_YEU_CAU = "HR_YEU_CAU"

class TrangThaiCa(str, enum.Enum):
    DA_XEP = "DA_XEP"
    NGHI_PHEP = "NGHI_PHEP"
    TANG_CA = "TANG_CA"

class TrangThaiCong(str, enum.Enum):
    DUNG_GIO = "DUNG_GIO"
    DI_MUON = "DI_MUON"
    VE_SOM = "VE_SOM"
    VANG_MAT = "VANG_MAT"
    CHO_XU_LY = "CHO_XU_LY"

class LoaiQuet(str, enum.Enum):
    CHECK_IN = "CHECK_IN"
    CHECK_OUT = "CHECK_OUT"

class LoaiDon(str, enum.Enum):
    NGHI_PHEP = "NGHI_PHEP"
    GIAI_TRINH = "GIAI_TRINH"
    LAM_THEM_GIO = "LAM_THEM_GIO"

class TrangThaiDon(str, enum.Enum):
    CHO_DUYET = "CHO_DUYET"
    DA_DUYET = "DA_DUYET"
    TU_CHOI = "TU_CHOI"
    HUY_DON = "HUY_DON"

class HanhDongDuyet(str, enum.Enum):
    CHAP_THUAN = "CHAP_THUAN"
    TU_CHOI = "TU_CHOI"
