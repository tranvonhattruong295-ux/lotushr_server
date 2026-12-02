from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models import (
    CongTy,
    KhuonMatSinhTrac,
    LichSuChupAnh,
    LyDoChupLai,
    NhanVien,
    TenMoHinhAI,
    TrangThaiTaiKhoan,
)
from app.schemas.face import (
    FaceCompareRequest,
    FaceCompareResponse,
    FaceEnrollRequest,
    FaceEnrollResponse,
    FaceProfileItem,
)
from app.services.face_ai import compare_embeddings, extract_face_embedding

router = APIRouter()

MODEL_MAP = {
    "face-api-tiny-v1": TenMoHinhAI.FACE_API_TINY_V1,
    "arcface-r50": TenMoHinhAI.ARCFACE_R50,
    "sface-opencv": TenMoHinhAI.ARCFACE_R50,
    "photo-only-v1": TenMoHinhAI.ARCFACE_R50,
}

REASON_MAP = {
    "DANG_KY_MOI": LyDoChupLai.DANG_KY_MOI,
    "THAY_DOI_NGOAI_HINH": LyDoChupLai.THAY_DOI_NGOAI_HINH,
    "HR_YEU_CAU": LyDoChupLai.HR_YEU_CAU,
}

STATUS_LABELS = {
    TrangThaiTaiKhoan.HOAT_DONG: "Hoạt động",
    TrangThaiTaiKhoan.CHO_DUYET: "Chờ duyệt",
    TrangThaiTaiKhoan.DA_KHOA: "Đã khóa (Chặn)",
    TrangThaiTaiKhoan.TU_CHOI: "Từ chối",
}


@router.post("/enroll", response_model=FaceEnrollResponse)
def enroll_face(payload: FaceEnrollRequest, db: Session = Depends(get_db)):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == payload.companyCode.upper()).first()
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công ty.")

    emp = (
        db.query(NhanVien)
        .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == payload.empCode.upper())
        .first()
    )
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhân viên.")

    actor = emp
    if payload.actorEmpCode:
        found_actor = (
            db.query(NhanVien)
            .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == payload.actorEmpCode.upper())
            .first()
        )
        if found_actor:
            actor = found_actor

    try:
        embedding, det_confidence = extract_face_embedding(payload.snapshotBase64)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    model_enum = MODEL_MAP.get(payload.modelName, TenMoHinhAI.ARCFACE_R50)
    reason_enum = REASON_MAP.get(payload.reason, LyDoChupLai.DANG_KY_MOI)
    liveness_val = Decimal(str(round(det_confidence, 4)))

    snapshot_to_save = payload.snapshotBase64

    existing = db.query(KhuonMatSinhTrac).filter(KhuonMatSinhTrac.nhan_vien_id == emp.id).first()
    prev_image_url = existing.duong_dan_anh_mau if existing else None

    if existing:
        existing.vector_dac_trung = embedding
        existing.so_chieu_vector = len(embedding)
        existing.ten_mo_hinh_ai = model_enum
        existing.duong_dan_anh_mau = snapshot_to_save
        existing.diem_nguoi_that = liveness_val
        existing.dang_hoat_dong = True
        profile = existing
    else:
        profile = KhuonMatSinhTrac(
            nhan_vien_id=emp.id,
            vector_dac_trung=embedding,
            so_chieu_vector=len(embedding),
            ten_mo_hinh_ai=model_enum,
            duong_dan_anh_mau=snapshot_to_save,
            diem_nguoi_that=liveness_val,
            dang_hoat_dong=True,
        )
        db.add(profile)
        db.flush()

    emp.da_co_face_id = True

    history = LichSuChupAnh(
        khuon_mat_sinh_trac_id=profile.id,
        duong_dan_anh_cu=prev_image_url,
        duong_dan_anh_moi=snapshot_to_save,
        ly_do_chup_lai=reason_enum,
        nguoi_thao_tac_id=actor.id,
        thong_tin_thiet_bi=payload.deviceInfo,
    )
    db.add(history)
    db.commit()
    db.refresh(profile)

    return FaceEnrollResponse(
        success=True,
        message=f"Đã trích xuất vector AI ({len(embedding)} chiều) và lưu khuôn mặt cho ID {emp.ma_nhan_vien}.",
        empCode=emp.ma_nhan_vien,
        faceProfileId=profile.id,
        enrolledAt=profile.ngay_cap_nhat.isoformat(),
    )


@router.post("/compare", response_model=FaceCompareResponse)
def compare_face(payload: FaceCompareRequest, db: Session = Depends(get_db)):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == payload.companyCode.upper()).first()
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công ty.")

    emp = (
        db.query(NhanVien)
        .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == payload.empCode.upper())
        .first()
    )
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhân viên.")

    profile = db.query(KhuonMatSinhTrac).filter(
        KhuonMatSinhTrac.nhan_vien_id == emp.id,
        KhuonMatSinhTrac.dang_hoat_dong.is_(True),
    ).first()

    if not profile or not profile.duong_dan_anh_mau:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Nhân viên này chưa đăng ký ảnh khuôn mặt. Vui lòng đăng ký trước."
        )

    try:
        live_embedding, _ = extract_face_embedding(payload.liveImageBase64)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    registered_embedding = profile.vector_dac_trung
    if not registered_embedding or len(registered_embedding) != len(live_embedding):
        try:
            registered_embedding, _ = extract_face_embedding(profile.duong_dan_anh_mau)
            profile.vector_dac_trung = registered_embedding
            profile.so_chieu_vector = len(registered_embedding)
            db.commit()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Ảnh mẫu đã đăng ký không hợp lệ: {exc}",
            )

    matched, similarity, _ = compare_embeddings(registered_embedding, live_embedding)

    return FaceCompareResponse(
        matched=matched,
        similarity=similarity,
        empCode=emp.ma_nhan_vien,
        empName=emp.ho_va_ten,
        registeredPhotoUrl=profile.duong_dan_anh_mau,
    )


@router.get("/profiles", response_model=list[FaceProfileItem])
def list_face_profiles(companyCode: str = "CT1", db: Session = Depends(get_db)):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        return []

    profiles = (
        db.query(KhuonMatSinhTrac)
        .join(NhanVien, NhanVien.id == KhuonMatSinhTrac.nhan_vien_id)
        .filter(NhanVien.cong_ty_id == company.id, KhuonMatSinhTrac.dang_hoat_dong.is_(True))
        .all()
    )

    items = []
    for p in profiles:
        emp = p.nhan_vien
        acc_status = STATUS_LABELS.get(emp.tai_khoan.trang_thai, "Hoạt động") if emp.tai_khoan else "Hoạt động"
        items.append(
            FaceProfileItem(
                empCode=emp.ma_nhan_vien,
                name=emp.ho_va_ten,
                dept=emp.phong_ban.ten_phong_ban if emp.phong_ban else "",
                title=emp.chuc_vu.ten_chuc_danh if emp.chuc_vu else "",
                accountStatus=acc_status,
                descriptor=p.vector_dac_trung,
                snapshotUrl=p.duong_dan_anh_mau,
                modelName=p.ten_mo_hinh_ai.value,
            )
        )
    return items


@router.get("/history/{emp_code}")
def get_face_history(emp_code: str, companyCode: str = "CT1", db: Session = Depends(get_db)):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        return []

    emp = (
        db.query(NhanVien)
        .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == emp_code.upper())
        .first()
    )
    if not emp or not emp.khuon_mat_sinh_trac:
        return []

    logs = (
        db.query(LichSuChupAnh)
        .filter(LichSuChupAnh.khuon_mat_sinh_trac_id == emp.khuon_mat_sinh_trac.id)
        .order_by(LichSuChupAnh.thoi_gian_thao_tac.desc())
        .all()
    )
    return [
        {
            "id": l.id,
            "previousImageUrl": l.duong_dan_anh_cu,
            "newImageUrl": l.duong_dan_anh_moi,
            "reason": l.ly_do_chup_lai.value,
            "actorCode": l.nguoi_thao_tac.ma_nhan_vien if l.nguoi_thao_tac else emp.ma_nhan_vien,
            "deviceInfo": l.thong_tin_thiet_bi,
            "createdAt": l.thoi_gian_thao_tac.isoformat(),
        }
        for l in logs
    ]
