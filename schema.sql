CREATE TYPE "TrangThaiCongTy" AS ENUM ('HOAT_DONG', 'TAM_KHOA');
CREATE TYPE "MaVaiTro" AS ENUM ('admin', 'hr', 'manager', 'employee');
CREATE TYPE "TrangThaiTaiKhoan" AS ENUM ('HOAT_DONG', 'CHO_DUYET', 'DA_KHOA', 'TU_CHOI');
CREATE TYPE "TrangThaiPhongBan" AS ENUM ('HOAT_DONG', 'GIAI_THE');
CREATE TYPE "TrangThaiLamViec" AS ENUM ('THU_VIEC', 'CHINH_THUC', 'NGHI_VIEC');
CREATE TYPE "TenMoHinhAI" AS ENUM ('face-api-tiny-v1', 'arcface-r50');
CREATE TYPE "LyDoChupLai" AS ENUM ('DANG_KY_MOI', 'THAY_DOI_NGOAI_HINH', 'HR_YEU_CAU');
CREATE TYPE "TrangThaiCa" AS ENUM ('DA_XEP', 'NGHI_PHEP', 'TANG_CA');
CREATE TYPE "TrangThaiCong" AS ENUM ('DUNG_GIO', 'DI_MUON', 'VE_SOM', 'VANG_MAT', 'CHO_XU_LY');
CREATE TYPE "LoaiQuet" AS ENUM ('CHECK_IN', 'CHECK_OUT');
CREATE TYPE "LoaiDon" AS ENUM ('NGHI_PHEP', 'GIAI_TRINH', 'LAM_THEM_GIO');
CREATE TYPE "TrangThaiDon" AS ENUM ('CHO_DUYET', 'DA_DUYET', 'TU_CHOI', 'HUY_DON');
CREATE TYPE "HanhDongDuyet" AS ENUM ('CHAP_THUAN', 'TU_CHOI');

CREATE TABLE "cong_ty" (
    "id" text PRIMARY KEY,
    "ma_cong_ty" text NOT NULL UNIQUE,
    "ten_cong_ty" text NOT NULL,
    "ma_so_thue" text,
    "dia_chi" text,
    "email_lien_he" text,
    "so_dien_thoai" text,
    "trang_thai" "TrangThaiCongTy" NOT NULL DEFAULT 'HOAT_DONG',
    "ngay_tao" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "ngay_cap_nhat" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE "vai_tro" (
    "id" text PRIMARY KEY,
    "ma_vai_tro" "MaVaiTro" NOT NULL UNIQUE,
    "ten_vai_tro" text NOT NULL,
    "mo_ta" text,
    "danh_sach_quyen" jsonb
);

CREATE TABLE "tai_khoan" (
    "id" text PRIMARY KEY,
    "cong_ty_id" text NOT NULL REFERENCES "cong_ty"("id") ON DELETE CASCADE,
    "vai_tro_id" text NOT NULL REFERENCES "vai_tro"("id"),
    "email" text NOT NULL UNIQUE,
    "mat_khau_hash" text NOT NULL,
    "trang_thai" "TrangThaiTaiKhoan" NOT NULL DEFAULT 'CHO_DUYET',
    "so_lan_sai" integer NOT NULL DEFAULT 0,
    "lan_dang_nhap_cuoi" timestamp(3),
    "ngay_tao" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "ngay_cap_nhat" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX "idx_tai_khoan_loc" ON "tai_khoan" ("cong_ty_id", "vai_tro_id", "trang_thai");

CREATE TABLE "phong_ban" (
    "id" text PRIMARY KEY,
    "cong_ty_id" text NOT NULL REFERENCES "cong_ty"("id") ON DELETE CASCADE,
    "phong_ban_cha_id" text REFERENCES "phong_ban"("id") ON DELETE SET NULL,
    "ma_phong_ban" text NOT NULL,
    "ten_phong_ban" text NOT NULL,
    "trang_thai" "TrangThaiPhongBan" NOT NULL DEFAULT 'HOAT_DONG',
    "ngay_tao" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE "chuc_vu" (
    "id" text PRIMARY KEY,
    "phong_ban_id" text NOT NULL REFERENCES "phong_ban"("id") ON DELETE CASCADE,
    "ma_chuc_vu" text NOT NULL,
    "ten_chuc_danh" text NOT NULL,
    "cap_bac" integer NOT NULL DEFAULT 1,
    "mo_ta" text
);

CREATE TABLE "nhan_vien" (
    "id" text PRIMARY KEY,
    "tai_khoan_id" text NOT NULL UNIQUE REFERENCES "tai_khoan"("id") ON DELETE CASCADE,
    "cong_ty_id" text NOT NULL REFERENCES "cong_ty"("id") ON DELETE CASCADE,
    "phong_ban_id" text REFERENCES "phong_ban"("id") ON DELETE SET NULL,
    "chuc_vu_id" text REFERENCES "chuc_vu"("id") ON DELETE SET NULL,
    "ma_nhan_vien" text NOT NULL,
    "ho_va_ten" text NOT NULL,
    "so_dien_thoai" text,
    "ngay_vao_lam" timestamp(3),
    "trang_thai_lam_viec" "TrangThaiLamViec" NOT NULL DEFAULT 'THU_VIEC',
    "da_co_face_id" boolean NOT NULL DEFAULT false,
    "ngay_tao" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "ngay_cap_nhat" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "uq_nhan_vien_cong_ty_ma" UNIQUE ("cong_ty_id", "ma_nhan_vien")
);

CREATE TABLE "khuon_mat_sinh_trac" (
    "id" text PRIMARY KEY,
    "nhan_vien_id" text NOT NULL UNIQUE REFERENCES "nhan_vien"("id") ON DELETE CASCADE,
    "vector_dac_trung" jsonb NOT NULL,
    "so_chieu_vector" integer NOT NULL DEFAULT 128,
    "ten_mo_hinh_ai" "TenMoHinhAI" NOT NULL DEFAULT 'face-api-tiny-v1',
    "duong_dan_anh_mau" text NOT NULL,
    "diem_nguoi_that" decimal(5,4),
    "dang_hoat_dong" boolean NOT NULL DEFAULT true,
    "ngay_dang_ky" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "ngay_cap_nhat" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE "lich_su_chup_anh" (
    "id" text PRIMARY KEY,
    "khuon_mat_sinh_trac_id" text NOT NULL REFERENCES "khuon_mat_sinh_trac"("id") ON DELETE CASCADE,
    "duong_dan_anh_cu" text,
    "duong_dan_anh_moi" text NOT NULL,
    "ly_do_chup_lai" "LyDoChupLai" NOT NULL,
    "nguoi_thao_tac_id" text NOT NULL REFERENCES "nhan_vien"("id"),
    "thong_tin_thiet_bi" text,
    "thoi_gian_thao_tac" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE "ca_lam_viec" (
    "id" text PRIMARY KEY,
    "cong_ty_id" text NOT NULL REFERENCES "cong_ty"("id") ON DELETE CASCADE,
    "ma_ca" text NOT NULL,
    "ten_ca" text NOT NULL,
    "gio_bat_dau" text NOT NULL,
    "gio_ket_thuc" text NOT NULL,
    "phut_cho_phep_di_muon" integer NOT NULL DEFAULT 5,
    "ngay_tao" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE "phan_ca_nhan_vien" (
    "id" text PRIMARY KEY,
    "nhan_vien_id" text NOT NULL REFERENCES "nhan_vien"("id") ON DELETE CASCADE,
    "ca_lam_viec_id" text NOT NULL REFERENCES "ca_lam_viec"("id") ON DELETE CASCADE,
    "ngay_lam_viec" timestamp(3) NOT NULL,
    "trang_thai_ca" "TrangThaiCa" NOT NULL DEFAULT 'DA_XEP',
    CONSTRAINT "uq_phan_ca_nhan_vien_ngay" UNIQUE ("nhan_vien_id", "ngay_lam_viec")
);

CREATE TABLE "tram_kiosk" (
    "id" text PRIMARY KEY,
    "cong_ty_id" text NOT NULL REFERENCES "cong_ty"("id") ON DELETE CASCADE,
    "ma_tram" text NOT NULL UNIQUE,
    "ten_tram" text NOT NULL,
    "dia_chi_ip" text,
    "vi_tri_lap_dat" text
);

CREATE TABLE "bang_cong_ngay" (
    "id" text PRIMARY KEY,
    "nhan_vien_id" text NOT NULL REFERENCES "nhan_vien"("id") ON DELETE CASCADE,
    "ca_lam_viec_id" text REFERENCES "ca_lam_viec"("id") ON DELETE SET NULL,
    "ngay_lam_viec" timestamp(3) NOT NULL,
    "gio_vao_thuc_te" timestamp(3),
    "gio_ra_thuc_te" timestamp(3),
    "so_phut_di_muon" integer NOT NULL DEFAULT 0,
    "so_phut_ve_som" integer NOT NULL DEFAULT 0,
    "trang_thai_cong" "TrangThaiCong" NOT NULL DEFAULT 'CHO_XU_LY',
    CONSTRAINT "uq_bang_cong_ngay_nv" UNIQUE ("nhan_vien_id", "ngay_lam_viec")
);

CREATE INDEX "idx_bang_cong_ngay_trang_thai" ON "bang_cong_ngay" ("ngay_lam_viec", "trang_thai_cong");

CREATE TABLE "luot_quet_camera" (
    "id" text PRIMARY KEY,
    "bang_cong_ngay_id" text NOT NULL REFERENCES "bang_cong_ngay"("id") ON DELETE CASCADE,
    "tram_kiosk_id" text REFERENCES "tram_kiosk"("id") ON DELETE SET NULL,
    "thoi_gian_quet" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "loai_quet" "LoaiQuet" NOT NULL,
    "do_khop_phan_tram" decimal(5,2),
    "diem_liveness" decimal(5,2),
    "anh_camera_chup" text
);

CREATE INDEX "idx_luot_quet_cong_ngay_time" ON "luot_quet_camera" ("bang_cong_ngay_id", "thoi_gian_quet");

CREATE TABLE "don_tu" (
    "id" text PRIMARY KEY,
    "nhan_vien_id" text NOT NULL REFERENCES "nhan_vien"("id") ON DELETE CASCADE,
    "loai_don" "LoaiDon" NOT NULL,
    "thoi_gian_bat_dau" timestamp(3) NOT NULL,
    "thoi_gian_ket_thuc" timestamp(3) NOT NULL,
    "ly_do" text NOT NULL,
    "trang_thai_don" "TrangThaiDon" NOT NULL DEFAULT 'CHO_DUYET',
    "ngay_tao" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "ngay_cap_nhat" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX "idx_don_tu_nv_trang_thai" ON "don_tu" ("nhan_vien_id", "trang_thai_don");

CREATE TABLE "phe_duyet_don" (
    "id" text PRIMARY KEY,
    "don_tu_id" text NOT NULL REFERENCES "don_tu"("id") ON DELETE CASCADE,
    "nguoi_duyet_id" text NOT NULL REFERENCES "nhan_vien"("id"),
    "thu_tu_buoc" integer NOT NULL DEFAULT 1,
    "hanh_dong" "HanhDongDuyet" NOT NULL,
    "y_kien_duyet" text,
    "thoi_gian_duyet" timestamp(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX "idx_phe_duyet_don_buoc" ON "phe_duyet_don" ("don_tu_id", "thu_tu_buoc");
