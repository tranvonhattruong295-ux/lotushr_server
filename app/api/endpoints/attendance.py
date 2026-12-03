from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models import (
    BangCongNgay,
    CaLamViec,
    CongTy,
    LoaiQuet,
    LuotQuetCamera,
    NhanVien,
    TramKiosk,
    TrangThaiCong,
)
from app.schemas.attendance import AttendanceLogItem, CheckinRequest, ShiftItem

router = APIRouter()

CONG_LABELS = {
    TrangThaiCong.DUNG_GIO: "Đúng giờ (AI)",
    TrangThaiCong.DI_MUON: "Đi muộn (AI)",
    TrangThaiCong.VE_SOM: "Về sớm (AI)",
    TrangThaiCong.VANG_MAT: "Vắng mặt",
    TrangThaiCong.CHO_XU_LY: "Đang làm việc",
}

@router.post("/checkin", response_model=AttendanceLogItem)
def record_checkin(payload: CheckinRequest, db: Session = Depends(get_db)):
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

    shift = db.query(CaLamViec).filter(CaLamViec.cong_ty_id == company.id).first()
    station = None
    if payload.stationCode:
        station = (
            db.query(TramKiosk)
            .filter(TramKiosk.cong_ty_id == company.id, TramKiosk.ma_tram == payload.stationCode)
            .first()
        )

    now = datetime.now()
    work_date = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)

    record = (
        db.query(BangCongNgay)
        .filter(BangCongNgay.nhan_vien_id == emp.id, BangCongNgay.ngay_lam_viec == work_date)
        .first()
    )

    punch_enum = LoaiQuet.CHECK_OUT if payload.punchType == "CHECK_OUT" else LoaiQuet.CHECK_IN

    late_minutes = 0
    if shift:
        start_parts = shift.gio_bat_dau.split(":")
        start_hour = int(start_parts[0])
        start_min = int(start_parts[1])
        shift_start = now.replace(hour=start_hour, minute=start_min, second=0, microsecond=0)
        diff_minutes = int((now - shift_start).total_seconds() // 60)
        if diff_minutes > shift.phut_cho_phep_di_muon:
            late_minutes = diff_minutes

    if punch_enum == LoaiQuet.CHECK_IN:
        if record and record.gio_vao_thuc_te is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Hôm nay bạn đã chấm công Vào ca lúc {record.gio_vao_thuc_te.strftime('%H:%M:%S')}. Vui lòng chấm công Ra ca khi kết thúc làm việc.",
            )
        cong_status = TrangThaiCong.DI_MUON if late_minutes > 0 else TrangThaiCong.DUNG_GIO
        if not record:
            record = BangCongNgay(
                nhan_vien_id=emp.id,
                ca_lam_viec_id=shift.id if shift else None,
                ngay_lam_viec=work_date,
                gio_vao_thuc_te=now,
                so_phut_di_muon=late_minutes,
                trang_thai_cong=cong_status,
            )
            db.add(record)
            db.flush()
        else:
            record.gio_vao_thuc_te = now
            record.so_phut_di_muon = late_minutes
            record.trang_thai_cong = cong_status
    else:
        if not record or record.gio_vao_thuc_te is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bạn chưa chấm công Vào ca hôm nay nên chưa thể chấm công Ra ca.",
            )
        if record.gio_ra_thuc_te is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Hôm nay bạn đã hoàn tất chấm công Vào ca lúc {record.gio_vao_thuc_te.strftime('%H:%M:%S')} và Ra ca lúc {record.gio_ra_thuc_te.strftime('%H:%M:%S')}.",
            )
        early_minutes = 0
        if shift:
            end_parts = shift.gio_ket_thuc.split(":")
            end_hour = int(end_parts[0])
            end_min = int(end_parts[1])
            shift_end = now.replace(hour=end_hour, minute=end_min, second=0, microsecond=0)
            diff_early = int((shift_end - now).total_seconds() // 60)
            if diff_early > 0:
                early_minutes = diff_early
        record.gio_ra_thuc_te = now
        record.so_phut_ve_som = early_minutes

    punch = LuotQuetCamera(
        bang_cong_ngay_id=record.id,
        tram_kiosk_id=station.id if station else None,
        thoi_gian_quet=now,
        loai_quet=punch_enum,
        do_khop_phan_tram=Decimal(str(round(payload.similarity or 95.0, 2))),
        diem_liveness=Decimal(str(round(payload.livenessScore or 99.0, 2))),
        anh_camera_chup=payload.snapshotUrl,
    )
    db.add(punch)
    db.commit()
    db.refresh(record)

    return AttendanceLogItem(
        id=record.id,
        date=record.ngay_lam_viec.strftime("%d/%m/%Y"),
        empCode=emp.ma_nhan_vien,
        empName=emp.ho_va_ten,
        dept=emp.phong_ban.ten_phong_ban if emp.phong_ban else "",
        checkIn=record.gio_vao_thuc_te.strftime("%H:%M:%S") if record.gio_vao_thuc_te else "--:--",
        checkOut=record.gio_ra_thuc_te.strftime("%H:%M:%S") if record.gio_ra_thuc_te else "--:--",
        lateMinutes=record.so_phut_di_muon,
        status=CONG_LABELS.get(record.trang_thai_cong, "Đúng giờ (AI)"),
        similarity=float(punch.do_khop_phan_tram) if punch.do_khop_phan_tram is not None else None,
        snapshotUrl=punch.anh_camera_chup,
    )

@router.get("/logs", response_model=list[AttendanceLogItem])
def list_attendance_logs(
    companyCode: str = "CT1",
    empCode: Optional[str] = None,
    db: Session = Depends(get_db),
):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        return []

    query = (
        db.query(BangCongNgay)
        .join(NhanVien, NhanVien.id == BangCongNgay.nhan_vien_id)
        .filter(NhanVien.cong_ty_id == company.id)
    )
    if empCode:
        query = query.filter(NhanVien.ma_nhan_vien == empCode.upper())

    records = query.order_by(BangCongNgay.ngay_lam_viec.desc()).all()
    items = []
    for rec in records:
        emp = rec.nhan_vien
        last_punch = rec.luot_quet_list[-1] if rec.luot_quet_list else None
        items.append(
            AttendanceLogItem(
                id=rec.id,
                date=rec.ngay_lam_viec.strftime("%d/%m/%Y"),
                empCode=emp.ma_nhan_vien,
                empName=emp.ho_va_ten,
                dept=emp.phong_ban.ten_phong_ban if emp.phong_ban else "",
                checkIn=rec.gio_vao_thuc_te.strftime("%H:%M:%S") if rec.gio_vao_thuc_te else "--:--",
                checkOut=rec.gio_ra_thuc_te.strftime("%H:%M:%S") if rec.gio_ra_thuc_te else "--:--",
                lateMinutes=rec.so_phut_di_muon,
                status=CONG_LABELS.get(rec.trang_thai_cong, "Đúng giờ"),
                similarity=float(last_punch.do_khop_phan_tram) if last_punch and last_punch.do_khop_phan_tram else None,
                snapshotUrl=last_punch.anh_camera_chup if last_punch else None,
            )
        )
    return items

@router.get("/shifts", response_model=list[ShiftItem])
def list_shifts(companyCode: str = "CT1", db: Session = Depends(get_db)):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    if not company:
        return []

    shifts = db.query(CaLamViec).filter(CaLamViec.cong_ty_id == company.id).all()
    return [
        ShiftItem(
            id=s.id,
            code=s.ma_ca,
            name=s.ten_ca,
            startTime=s.gio_bat_dau,
            endTime=s.gio_ket_thuc,
            graceLateMinutes=s.phut_cho_phep_di_muon,
        )
        for s in shifts
    ]


@router.post("/export")
def export_attendance_excel(
    companyCode: str = "CT1",
    payload: Optional[dict] = Body(default=None),
    db: Session = Depends(get_db),
):
    company = db.query(CongTy).filter(CongTy.ma_cong_ty == companyCode.upper()).first()
    rows_data = []

    if company:
        records = (
            db.query(BangCongNgay)
            .join(NhanVien, NhanVien.id == BangCongNgay.nhan_vien_id)
            .filter(NhanVien.cong_ty_id == company.id)
            .order_by(BangCongNgay.ngay_lam_viec.desc())
            .all()
        )
        for rec in records:
            emp = rec.nhan_vien
            last_punch = rec.luot_quet_list[-1] if rec.luot_quet_list else None
            rows_data.append({
                "empCode": emp.ma_nhan_vien,
                "empName": emp.ho_va_ten,
                "dept": emp.phong_ban.ten_phong_ban if emp.phong_ban else "",
                "date": rec.ngay_lam_viec.strftime("%d/%m/%Y"),
                "checkIn": rec.gio_vao_thuc_te.strftime("%H:%M:%S") if rec.gio_vao_thuc_te else "--:--",
                "checkOut": rec.gio_ra_thuc_te.strftime("%H:%M:%S") if rec.gio_ra_thuc_te else "--:--",
                "method": "Khuôn mặt AI",
                "liveness": f"Khớp {float(last_punch.do_khop_phan_tram):.1f}% • Đạt"
                if last_punch and last_punch.do_khop_phan_tram is not None
                else "Hợp lệ",
                "status": CONG_LABELS.get(rec.trang_thai_cong, "Đúng giờ"),
            })

    if not rows_data and payload and isinstance(payload.get("logs"), list):
        rows_data = payload["logs"]

    wb = Workbook()
    ws = wb.active
    ws.title = "BaoCaoBangCong"

    title_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    thin_side = Side(style="thin", color="CBD5E1")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    ws.merge_cells("A1:I1")
    ws["A1"] = "BÁO CÁO TỔNG HỢP CHẤM CÔNG TOÀN CÔNG TY - LOTUSHR"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    ws["A1"].fill = title_fill
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:I2")
    approved_count = payload.get("approvedCount", 0) if payload else 0
    ws["A2"] = (
        f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | "
        f"Tổng lượt chấm công: {len(rows_data)} | Đơn đã duyệt: {approved_count}"
    )
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="334155")
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    headers = [
        "STT",
        "Mã NV",
        "Họ và tên",
        "Phòng ban",
        "Ngày",
        "Giờ Vào",
        "Giờ Ra",
        "Phương thức",
        "Trạng thái",
    ]
    ws.row_dimensions[4].height = 24
    for col_idx, h_text in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx, value=h_text)
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    for idx, item in enumerate(rows_data, start=1):
        r = 4 + idx
        vals = [
            idx,
            item.get("empCode", ""),
            item.get("empName", ""),
            item.get("dept", ""),
            item.get("date", ""),
            item.get("checkIn", "--:--"),
            item.get("checkOut", "--:--"),
            item.get("method", "Khuôn mặt AI"),
            item.get("status", ""),
        ]
        for c_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=c_idx, value=val)
            cell.font = Font(name="Calibri", size=10, color="0F172A")
            cell.border = border
            if idx % 2 == 0:
                cell.fill = alt_fill
            cell.alignment = Alignment(
                horizontal="center" if c_idx in (1, 2, 5, 6, 7) else "left",
                vertical="center",
            )

    col_widths = [6, 12, 24, 28, 14, 13, 13, 22, 18]
    for i, width in enumerate(col_widths, start=1):
        col_letter = ws.cell(row=4, column=i).column_letter
        ws.column_dimensions[col_letter].width = width

    local_target = Path(r"D:\cs445\Báo Cáo Bảng Công.xlsx")
    if local_target.parent.exists():
        try:
            wb.save(str(local_target))
        except Exception:
            pass

    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)

    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="Bao_Cao_Bang_Cong.xlsx"'},
    )
