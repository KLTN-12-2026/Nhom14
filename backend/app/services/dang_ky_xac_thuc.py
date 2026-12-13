# Đăng ký có xác thực email: gửi mã 1 phút (dùng lại Gmail SMTP của dự án),
# lưu thông tin đăng ký TẠM trong collection quen_mat_khau với loai="dang_ky".
# Chỉ khi mã đúng + còn hạn mới tạo tài khoản thật trong nguoi_dung.
import asyncio
import random
import re
from datetime import datetime, timedelta, timezone

from app.config import email as email_config
from app.config.database import database
from app.services.nguoi_dung import DuplicateUserError
from app.utils.security import hash_password

THOI_HAN_PHUT = 1
GUI_LAI_GIAY = 60
LOAI = "dang_ky"


class GuiLaiQuaNhanhError(Exception):
    pass


class MaXacThucDangKyError(Exception):
    pass


def _gio_quoc_te(t):
    if t is None:
        return None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t


async def _yeu_cu_cu(email: str):
    return await database["quen_mat_khau"].find_one(
        {"email": (email or "").strip().lower(), "loai": LOAI},
        sort=[("ngay_tao", -1)],
    )


async def gui_ma(email: str, payload: dict) -> dict:
    """Gửi mã xác thực đăng ký. Payload được lưu tạm (đã băm mật khẩu)."""
    email = (email or "").strip().lower()

    # Chưa lưu tài khoản thật -> kiểm tra trùng email / tên tk / SĐT ngay từ
    # bước gửi mã (SĐT vẫn KHÔNG được trùng — giữ theo yêu cầu của dự án).
    da_co = await database["nguoi_dung"].find_one({
        "$or": [
            {"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}},
            {"ten_tk": payload["ten_tk"]},
            {"dien_thoai": payload["dien_thoai"]},
        ]
    })
    if da_co:
        raise DuplicateUserError(
            "Email, tên tài khoản hoặc số điện thoại đã được sử dụng."
        )

    # Băm mật khẩu ngay tại BE trước khi lưu tạm (không lưu plaintext).
    # Hỗ trợ cả luồng mới (mat_khau) lẫn bản ghi cũ (mat_khau_hash).
    payload_luu = dict(payload)
    mat_khau = payload_luu.pop("mat_khau", None)
    if mat_khau:
        payload_luu["mat_khau_hash"] = hash_password(mat_khau)
    elif not payload_luu.get("mat_khau_hash"):
        raise ValueError("Thiếu mật khẩu để đăng ký.")

    now = datetime.now(timezone.utc)
    cu = await _yeu_cu_cu(email)
    if cu:
        tao_cu = _gio_quoc_te(cu.get("ngay_tao"))
        if tao_cu and (now - tao_cu).total_seconds() < GUI_LAI_GIAY:
            con = int(GUI_LAI_GIAY - (now - tao_cu).total_seconds())
            raise GuiLaiQuaNhanhError(
                f"Vui lòng đợi {con} giây nữa để gửi lại mã xác thực."
            )

    ma = f"{random.randint(0, 999_999):06d}"

    # Vô hiệu các mã cũ cùng email + loại, rồi lưu mã mới kèm payload tạm
    await database["quen_mat_khau"].update_many(
        {"email": email, "loai": LOAI, "thoi_diem_su_dung": None},
        {"$set": {"thoi_diem_su_dung": now}},
    )
    await database["quen_mat_khau"].insert_one({
        "email": email,
        "loai": LOAI,
        "ma_xac_thuc": ma,
        "thoi_han": now + timedelta(minutes=THOI_HAN_PHUT),
        "thoi_diem_su_dung": None,
        "ngay_tao": now,
        "payload": payload_luu,
    })

    if email_config.da_cau_hinh():
        try:
            await asyncio.to_thread(
                email_config.gui_email,
                email,
                f"{email_config.TEN_UNG_DUNG} — Xác thực email đăng ký",
                email_config.noi_dung_ma_xac_thuc(
                    ma, payload.get("ho_ten", "bạn"), THOI_HAN_PHUT
                ),
            )
            return {"email": email, "da_gui_email": True,
                    "thoi_han_phut": THOI_HAN_PHUT}
        except Exception as error:
            print(f"[dang_ky_xac_thuc] Gui email loi: {error!r}")

    return {
        "email": email,
        "da_gui_email": False,
        "ma_xac_thuc": ma,
        "thoi_han_phut": THOI_HAN_PHUT,
    }


async def xac_thuc_va_tao(email: str, ma: str) -> dict:
    """Kiểm tra mã 1 lần (dùng xong tiêu dùng), rồi mới insert user."""
    email = (email or "").strip().lower()
    now = datetime.now(timezone.utc)

    yeu_cau = await database["quen_mat_khau"].find_one(
        {
            "email": email,
            "loai": LOAI,
            "ma_xac_thuc": (ma or "").strip(),
            "thoi_diem_su_dung": None,
        },
        sort=[("ngay_tao", -1)],
    )
    if not yeu_cau:
        raise MaXacThucDangKyError("Mã xác thực không đúng hoặc đã được sử dụng.")

    thoi_han = _gio_quoc_te(yeu_cau.get("thoi_han"))
    if not thoi_han or thoi_han < now:
        raise MaXacThucDangKyError("Mã xác thực đã hết hạn. Vui lòng yêu cầu mã mới.")

    # Tiêu dùng mã TRƯỚC (chỉ dùng 1 lần, kể cả insert sau đó lỗi)
    await database["quen_mat_khau"].update_one(
        {"_id": yeu_cau["_id"]},
        {"$set": {"thoi_diem_su_dung": now}},
    )

    payload = yeu_cau.get("payload") or {}
    from app.services.nguoi_dung import register_user

    mat_khau_hash = payload.get("mat_khau_hash")
    # Payload cũ (trước khi sửa): FE băm SHA-256 hex và lưu thẳng vào payload.
    # Hash này không tương thích với verify_password (pwdlib/Argon2) nên không
    # thể dùng để tạo tài khoản đăng nhập được. Buộc người dùng đăng ký lại.
    if isinstance(mat_khau_hash, str) and re.fullmatch(r"[a-f0-9]{64}", mat_khau_hash.strip(), re.IGNORECASE):
        raise MaXacThucDangKyError(
            "Phiên đăng ký này dùng định dạng mật khẩu cũ không còn hỗ trợ. "
            "Vui lòng đăng ký lại để tạo tài khoản."
        )

    user = await register_user({
        "ho_ten": payload["ho_ten"],
        "nam_sinh": datetime.fromisoformat(payload["nam_sinh"]).date(),
        "gioi_tinh": payload["gioi_tinh"],
        "dien_thoai": payload["dien_thoai"],
        "email": email,
        "ten_tk": payload["ten_tk"],
        "mat_khau_hash": mat_khau_hash,
    })
    return user
