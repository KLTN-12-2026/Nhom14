
import re
from datetime import datetime, time, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.config.database import database
from app.config.security import create_access_token
from app.utils.security import hash_password, verify_password


class DuplicateUserError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class ThongTinKhongHopLeError(Exception):
    """Định dạng tên tài khoản / email không hợp lệ."""


class TaiKhoanBiKhoaError(Exception):
    """Đăng nhập bị chặn vì tài khoản bị khóa (PB17)."""
    pass


async def register_user(user_data: dict) -> dict:
    collection = database["nguoi_dung"]

    # Khớp FE: tên tài khoản không chứa dấu cách, email đúng định dạng —
    # FE báo modal, BE cũng chặn để API trực tiếp không lọt dữ liệu rác.
    ten = str(user_data.get("ten_tk") or "").strip()
    mail = str(user_data.get("email") or "").strip()
    # Chỉ cấm khoảng trống và dấu tiếng Việt — ký tự đặc biệt khác hợp lệ
    if not ten or any(c.isspace() for c in ten) or re.search(r"[À-ỹà-ỹđĐ]", ten):
        raise ThongTinKhongHopLeError(
            "Tên tài khoản không được chứa dấu cách hoặc dấu tiếng Việt!"
        )
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", mail):
        raise ThongTinKhongHopLeError(
            "Email chưa đúng định dạng (ví dụ: ten@gmail.com)!"
        )

    checks = [
        ("email", user_data["email"], "Email đã được sử dụng."),
        ("dien_thoai", user_data["dien_thoai"], "Số điện thoại đã được sử dụng."),
        ("ten_tk", user_data["ten_tk"], "Tên tài khoản đã được sử dụng.")
    ]

    for field, value, message in checks:
        if await collection.find_one({field: value}):
            raise DuplicateUserError(message)

    now = datetime.now(timezone.utc)

    nam_sinh = datetime.combine(
        user_data["nam_sinh"],
        time.min,
        tzinfo=timezone.utc
    )

    new_user = {
        "ho_ten": user_data["ho_ten"],
        "nam_sinh": nam_sinh,
        "gioi_tinh": user_data["gioi_tinh"],
        "dien_thoai": user_data["dien_thoai"],
        "email": user_data["email"],
        "ten_tk": user_data["ten_tk"],
        "mat_khau": user_data.get("mat_khau_hash")
        or hash_password(user_data["mat_khau"]),
        "trang_thai": "Hoat_Dong",
        "ngay_tao": now,
        "ngay_cap_nhat": now
    }

    try:
        await collection.insert_one(new_user)
    except DuplicateKeyError:
        raise DuplicateUserError(
            "Email, số điện thoại hoặc tên tài khoản đã được sử dụng."
        )

    return {
        key: value
        for key, value in new_user.items()
        if key != "mat_khau"
    }


async def login_user(ten_tk: str, mat_khau: str):
    collection = database["nguoi_dung"]

    user = await collection.find_one({"ten_tk": ten_tk})

    if not user:
        raise InvalidCredentialsError()

    if not verify_password(mat_khau, user["mat_khau"]):
        raise InvalidCredentialsError()

    # PB17: tài khoản bị khóa không cho đăng nhập vào hệ thống
    if user.get("trang_thai", "Hoat_Dong") in ("Bi_Khoa", "Vo_Hieu_Hoa"):
        raise TaiKhoanBiKhoaError()

    # Mỗi lần đăng nhập tăng "phien" — phiên cũ (mọi thiết bị) sẽ bị từ chối
    # bởi get_current_user khi so sánh số trong token với số trong DB.
    phien_moi = int(user.get("phien", 0)) + 1
    cap_nhat = {"phien": phien_moi}

    # Nâng cấp tự động các tài khoản cũ bị lưu hash SHA-256 (luồng đăng ký cũ
    # băm ở FE) sang hash pwdlib/Argon2 chuẩn của hệ thống.
    mat_khau_luu = user.get("mat_khau") or ""
    if isinstance(mat_khau_luu, str) and re.fullmatch(r"[a-f0-9]{64}", mat_khau_luu.strip(), re.IGNORECASE):
        cap_nhat["mat_khau"] = hash_password(mat_khau)
        cap_nhat["ngay_cap_nhat"] = datetime.now(timezone.utc)

    await collection.update_one(
        {"_id": user["_id"]},
        {"$set": cap_nhat},
    )

    token = create_access_token({
        "sub": str(user["_id"]),
        "phien": phien_moi,
    })

    # Vai trò xác định qua chuc_vu + nguoi_dung_cv (tài liệu database) —
    # trả ngay trong response để FE không phải probe thêm HTTP.
    from app.utils.auth import la_admin

    la_quan_tri = await la_admin(user)

    return {
        "access_token": token,
        "token_type": "bearer",
        "vai_tro": "Quan_Tri_Vien" if la_quan_tri else "Nguoi_Dung",
        "user": {
            "ho_ten": user["ho_ten"],
            "ten_tk": user["ten_tk"],
            "email": user["email"]
        }
    }


async def get_user_by_id(user_id: str):
    if not ObjectId.is_valid(user_id):
        return None

    return await database["nguoi_dung"].find_one({
        "_id": ObjectId(user_id)
    })


async def update_user(user_id: str, update_data: dict):
    collection = database["nguoi_dung"]

    user = await get_user_by_id(user_id)

    if not user:
        return None

    update_data = {
        key: value
        for key, value in update_data.items()
        if value is not None
    }

    if not update_data:
        return user

    for field in ["email", "dien_thoai"]:
        if field in update_data:
            existing = await collection.find_one({
                field: update_data[field],
                "_id": {"$ne": user["_id"]}
            })

            if existing:
                raise DuplicateUserError(
                    f"{field} đã được sử dụng."
                )

    if "nam_sinh" in update_data:
        update_data["nam_sinh"] = datetime.combine(
            update_data["nam_sinh"],
            time.min,
            tzinfo=timezone.utc
        )

    update_data["ngay_cap_nhat"] = datetime.now(timezone.utc)

    try:
        await collection.update_one(
            {"_id": user["_id"]},
            {"$set": update_data}
        )
    except DuplicateKeyError:
        raise DuplicateUserError(
            "Email hoặc số điện thoại đã được sử dụng."
        )

    return await get_user_by_id(user_id)


async def change_password(
    user_id: str,
    mat_khau_cu: str,
    mat_khau_moi: str
):
    collection = database["nguoi_dung"]

    user = await get_user_by_id(user_id)

    if not user:
        return False

    if not verify_password(mat_khau_cu, user["mat_khau"]):
        raise InvalidCredentialsError()

    if verify_password(mat_khau_moi, user["mat_khau"]):
        raise ValueError("Mật khẩu mới phải khác mật khẩu cũ.")

    await collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "mat_khau": hash_password(mat_khau_moi),
                "ngay_cap_nhat": datetime.now(timezone.utc)
            }
        }
    )

    return True
