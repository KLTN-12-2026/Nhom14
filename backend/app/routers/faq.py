from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.faq import FaqCreate, FaqUpdate, FaqTrangThai
from app.services import faq as dich_vu
from app.services.faq import FaqKhongHopLeError, KhongTimThayFaqError
from app.utils.auth import get_current_admin_user

router = APIRouter(prefix="/api/faq", tags=["FAQ"])


@router.get("")
async def danh_sach_faq(tu_khoa: str = "", danh_muc: str = ""):
    """Công khai: chỉ FAQ đang HIỂN THỊ, lọc từ khóa/danh mục."""
    return await dich_vu.danh_sach_cong_khai(tu_khoa, danh_muc)


@router.get("/admin/tat-ca")
async def danh_sach_faq_admin(
    current_user: dict = Depends(get_current_admin_user),
):
    """Admin thấy cả FAQ đang ẩn."""
    return await dich_vu.danh_sach_admin()


@router.post("", status_code=status.HTTP_201_CREATED)
async def tao_faq(
    yeu_cau: FaqCreate,
    current_user: dict = Depends(get_current_admin_user),
):
    try:
        return await dich_vu.tao(
            yeu_cau.cau_hoi, yeu_cau.cau_tra_loi, yeu_cau.danh_muc,
            current_user["_id"],
        )
    except FaqKhongHopLeError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.put("/{id_faq}")
async def cap_nhat_faq(
    id_faq: str,
    yeu_cau: FaqUpdate,
    current_user: dict = Depends(get_current_admin_user),
):
    try:
        return await dich_vu.cap_nhat(
            id_faq, yeu_cau.cau_hoi, yeu_cau.cau_tra_loi, yeu_cau.danh_muc
        )
    except KhongTimThayFaqError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except FaqKhongHopLeError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.put("/{id_faq}/trang-thai")
async def doi_trang_thai_faq(
    id_faq: str,
    yeu_cau: FaqTrangThai,
    current_user: dict = Depends(get_current_admin_user),
):
    try:
        return await dich_vu.doi_trang_thai(id_faq, yeu_cau.trang_thai)
    except KhongTimThayFaqError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except FaqKhongHopLeError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/{id_faq}")
async def xoa_faq(
    id_faq: str,
    current_user: dict = Depends(get_current_admin_user),
):
    """Xóa mềm — đổi trạng thái sang Ẩn."""
    try:
        await dich_vu.xoa_mem(id_faq)
        return {"thanhCong": True, "message": "Đã ẩn FAQ (xóa mềm)."}
    except KhongTimThayFaqError as error:
        raise HTTPException(status_code=404, detail=str(error))
