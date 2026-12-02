from fastapi import APIRouter, HTTPException, status

from app.schemas.dang_ky_xac_thuc import (
    GuiMaDangKyRequest,
    XacThucDangKyRequest,
)
from app.services import dang_ky_xac_thuc as dich_vu
from app.services.dang_ky_xac_thuc import (
    GuiLaiQuaNhanhError,
    MaXacThucDangKyError,
)
from app.services.nguoi_dung import (
    DuplicateUserError,
    ThongTinKhongHopLeError,
)

router = APIRouter(prefix="/api/auth/dang-ky", tags=["Dang Ky Xac Thuc"])


@router.post("/gui-ma", status_code=status.HTTP_201_CREATED)
async def gui_ma_dang_ky(yeu_cau: GuiMaDangKyRequest):
    """Bước 1: gửi mã xác thực (1 phút), LƯU TẠM payload — chưa tạo user."""
    payload = yeu_cau.model_dump()
    payload["nam_sinh"] = payload["nam_sinh"].isoformat()
    try:
        return await dich_vu.gui_ma(payload["email"], payload)
    except DuplicateUserError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except GuiLaiQuaNhanhError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(error)
        )
    except ThongTinKhongHopLeError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/xac-thuc", status_code=status.HTTP_201_CREATED)
async def xac_thuc_dang_ky(yeu_cau: XacThucDangKyRequest):
    """Bước 2: mã đúng + còn hạn -> MỚI insert tài khoản vào DB."""
    try:
        user = await dich_vu.xac_thuc_va_tao(
            yeu_cau.email, yeu_cau.ma_xac_thuc
        )
        return {
            "thanhCong": True,
            "message": "Đăng ký thành công! Bạn có thể đăng nhập ngay.",
            "ten_tk": user["ten_tk"],
        }
    except MaXacThucDangKyError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except DuplicateUserError as error:
        raise HTTPException(status_code=409, detail=str(error))
