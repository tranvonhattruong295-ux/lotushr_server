from datetime import datetime
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models import (
    BangCongNgay,
    CaLamViec,
    CongTy,
    DonTu,
    HanhDongDuyet,
    LoaiDon,
    LoaiQuet,
    LuotQuetCamera,
    NhanVien,
    PheDuyetDon,
    TrangThaiCong,
    TrangThaiDon,
)
from app.schemas.requests import ApproveRequestPayload, CreateRequestPayload, RequestItem

router = APIRouter()

LOAI_DON_MAP = {
    "NGHI_PHEP": LoaiDon.NGHI_PHEP,
    "GIAI_TRINH": LoaiDon.GIAI_TRINH,
    "LAM_THEM_GIO": LoaiDon.LAM_THEM_GIO,
}

STATUS_LABELS = {
    TrangThaiDon.CHO_DUYET: "Chờ Quản lý duyệt",
    TrangThaiDon.DA_DUYET: "Đã phê duyệt",
    TrangThaiDon.TU_CHOI: "Từ chối",
    TrangThaiDon.HUY_DON: "Đã hủy",
}


@router.get("", response_model=list[RequestItem])
def list_requests(
    companyCode: str = "CT1",
    empCode: Optional[str] = None,
    requestType: Optional[str] = None,
    db: Session = Depends(get_db),
):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        return []

    query = (
        db.query(DonTu)
        .join(NhanVien, NhanVien.id == DonTu.nhan_vien_id)
        .filter(NhanVien.cong_ty_id == company.id)
    )
    if empCode:
        query = query.filter(NhanVien.ma_nhan_vien == empCode.upper())
    if requestType and requestType in LOAI_DON_MAP:
        query = query.filter(DonTu.loai_don == LOAI_DON_MAP[requestType])

    rows = query.order_by(DonTu.ngay_tao.desc()).all()
    items = []
    for r in rows:
        latest_approval = (
            sorted(r.phe_duyet_list, key=lambda p: p.thoi_gian_duyet, reverse=True)[0]
            if r.phe_duyet_list
            else None
        )
        items.append(
            RequestItem(
                id=r.id,
                empCode=r.nhan_vien.ma_nhan_vien,
                empName=r.nhan_vien.ho_va_ten,
                dept=r.nhan_vien.phong_ban.ten_phong_ban if r.nhan_vien.phong_ban else "",
                requestType=r.loai_don.value,
                startTime=r.thoi_gian_bat_dau.isoformat(),
                endTime=r.thoi_gian_ket_thuc.isoformat(),
                reason=r.ly_do,
                attachmentUrl=r.anh_dinh_kem,
                approverNote=latest_approval.y_kien_duyet if latest_approval else None,
                status=STATUS_LABELS.get(r.trang_thai_don, r.trang_thai_don.value),
                createdAt=r.ngay_tao.isoformat(),
            )
        )
    return items


@router.post("", response_model=RequestItem)
def create_request(payload: CreateRequestPayload, db: Session = Depends(get_db)):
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

    loai = LOAI_DON_MAP.get(payload.requestType)
    if not loai:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Loại đơn không hợp lệ.")

    req = DonTu(
        nhan_vien_id=emp.id,
        loai_don=loai,
        thoi_gian_bat_dau=datetime.fromisoformat(payload.startTime),
        thoi_gian_ket_thuc=datetime.fromisoformat(payload.endTime),
        ly_do=payload.reason,
        anh_dinh_kem=payload.attachmentBase64,
        trang_thai_don=TrangThaiDon.CHO_DUYET,
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    return RequestItem(
        id=req.id,
        empCode=emp.ma_nhan_vien,
        empName=emp.ho_va_ten,
        dept=emp.phong_ban.ten_phong_ban if emp.phong_ban else "",
        requestType=req.loai_don.value,
        startTime=req.thoi_gian_bat_dau.isoformat(),
        endTime=req.thoi_gian_ket_thuc.isoformat(),
        reason=req.ly_do,
        attachmentUrl=req.anh_dinh_kem,
        approverNote=None,
        status=STATUS_LABELS[req.trang_thai_don],
        createdAt=req.ngay_tao.isoformat(),
    )


@router.post("/{request_id}/approve")
def approve_request(
    request_id: str,
    payload: ApproveRequestPayload,
    companyCode: str = "CT1",
    db: Session = Depends(get_db),
):
    req = db.query(DonTu).filter(DonTu.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy đơn từ.")

    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công ty.")

    approver = (
        db.query(NhanVien)
        .filter(NhanVien.cong_ty_id == company.id, NhanVien.ma_nhan_vien == payload.approverEmpCode.upper())
        .first()
    )
    if not approver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy người phê duyệt.")

    action_enum = HanhDongDuyet.CHAP_THUAN if payload.action == "CHAP_THUAN" else HanhDongDuyet.TU_CHOI
    req.trang_thai_don = TrangThaiDon.DA_DUYET if action_enum == HanhDongDuyet.CHAP_THUAN else TrangThaiDon.TU_CHOI

    note_text = payload.note or f"Xác nhận bởi Quản lý: {approver.ho_va_ten}"
    approval = PheDuyetDon(
        don_tu_id=req.id,
        nguoi_duyet_id=approver.id,
        thu_tu_buoc=payload.stepOrder,
        hanh_dong=action_enum,
        y_kien_duyet=note_text,
    )
    db.add(approval)

    if action_enum == HanhDongDuyet.CHAP_THUAN and req.loai_don == LoaiDon.GIAI_TRINH:
        punch_dt = req.thoi_gian_bat_dau
        day_start = punch_dt.replace(hour=0, minute=0, second=0, microsecond=0)
        shift = db.query(CaLamViec).filter(CaLamViec.cong_ty_id == company.id).first()

        bang_cong = (
            db.query(BangCongNgay)
            .filter(
                BangCongNgay.nhan_vien_id == req.nhan_vien_id,
                BangCongNgay.ngay_lam_viec == day_start,
            )
            .first()
        )
        is_late = punch_dt.hour > 8 or (punch_dt.hour == 8 and punch_dt.minute > 15)
        late_minutes = max(0, (punch_dt.hour - 8) * 60 + punch_dt.minute - 15) if is_late else 0

        if not bang_cong:
            bang_cong = BangCongNgay(
                nhan_vien_id=req.nhan_vien_id,
                ca_lam_viec_id=shift.id if shift else None,
                ngay_lam_viec=day_start,
                gio_vao_thuc_te=punch_dt,
                so_phut_di_muon=late_minutes,
                trang_thai_cong=TrangThaiCong.DI_MUON if is_late else TrangThaiCong.DUNG_GIO,
            )
            db.add(bang_cong)
            db.flush()
        elif not bang_cong.gio_vao_thuc_te:
            bang_cong.gio_vao_thuc_te = punch_dt
            bang_cong.so_phut_di_muon = late_minutes
            bang_cong.trang_thai_cong = TrangThaiCong.DI_MUON if is_late else TrangThaiCong.DUNG_GIO

        luot_quet = LuotQuetCamera(
            bang_cong_ngay_id=bang_cong.id,
            thoi_gian_quet=punch_dt,
            loai_quet=LoaiQuet.CHECK_IN,
            do_khop_phan_tram=Decimal("100.00"),
            diem_liveness=Decimal("100.00"),
            anh_camera_chup=req.anh_dinh_kem,
        )
        db.add(luot_quet)

    db.commit()

    return {
        "success": True,
        "requestId": req.id,
        "status": STATUS_LABELS[req.trang_thai_don],
        "approverNote": note_text,
    }
