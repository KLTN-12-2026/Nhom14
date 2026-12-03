from fastapi import APIRouter, Depends, HTTPException

from app.schemas.so_du import DuyetRutTienRequest, TuChoiNapTienRequest
from app.services import so_du as dich_vu
from app.services.so_du import (
    GiaoDichDaXuLyError,
    GiaTriKhongHopLeError,
    KhongTimThayGiaoDichError,
)
from app.utils.auth import get_current_admin_user


router = APIRouter(
    prefix="/api/admin/rut-tien",
    tags=["Admin - Rut Tien"]
)


@router.get("")
async def danh_sach_rut_tien(
    trang_thai: str | None = None,
    current_user: dict = Depends(get_current_admin_user),
):
    """Danh sách yêu cầu rút tiền cho admin xử lý."""
    try:
        return await dich_vu.lay_yeu_cau_rut_tien(trang_thai=trang_thai)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.put("/{id_giao_dich}/duyet")
async def duyet_rut_tien(
    id_giao_dich: str,
    yeu_cau: DuyetRutTienRequest,
    current_user: dict = Depends(get_current_admin_user),
):
    """Xác nhận đã chuyển khoản rút tiền cho người dùng."""
    try:
        return await dich_vu.duyet_yeu_cau_rut_tien(
            id_giao_dich,
            current_user["_id"],
            ghi_chu=yeu_cau.ghi_chu,
            ma_giao_dich_ngan_hang=yeu_cau.ma_giao_dich_ngan_hang,
        )
    except KhongTimThayGiaoDichError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except (GiaoDichDaXuLyError, GiaTriKhongHopLeError) as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.put("/{id_giao_dich}/tu-choi")
async def tu_choi_rut_tien(
    id_giao_dich: str,
    yeu_cau: TuChoiNapTienRequest,
    current_user: dict = Depends(get_current_admin_user),
):
    """Từ chối yêu cầu rút tiền (bắt buộc lý do) -> hoàn tiền về ví."""
    try:
        return await dich_vu.tu_choi_yeu_cau_rut_tien(
            id_giao_dich,
            current_user["_id"],
            ly_do=yeu_cau.ly_do,
        )
    except KhongTimThayGiaoDichError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except (GiaoDichDaXuLyError, GiaTriKhongHopLeError) as error:
        raise HTTPException(status_code=400, detail=str(error))
