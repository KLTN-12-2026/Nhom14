# FAQ lưu trong collection `FAQ`:
#   _id, cau_hoi, cau_tra_loi, danh_muc (nullable), trang_thai (Hien_thi|An),
#   id_nguoi_tao (ref nguoi_dung._id), ngay_tao, ngay_cap_nhat
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId

from app.config.database import database

COLLECTION = "FAQ"
DANH_MUC_CHON = ("Tài khoản", "Bài đăng", "Ví & nạp tiền", "Trợ lý AI", "Khác")
TRANG_THAI_HIEN = "Hien_thi"
TRANG_THAI_AN = "An"


class FaqKhongHopLeError(Exception):
    pass


class KhongTimThayFaqError(Exception):
    pass


def _chuan_hoa(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "cau_hoi": doc.get("cau_hoi", ""),
        "cau_tra_loi": doc.get("cau_tra_loi", ""),
        "danh_muc": doc.get("danh_muc") or "",
        "trang_thai": doc.get("trang_thai", TRANG_THAI_HIEN),
        "id_nguoi_tao": str(doc["id_nguoi_tao"]) if doc.get("id_nguoi_tao") else None,
        "ngay_tao": doc.get("ngay_tao").isoformat() if doc.get("ngay_tao") else None,
        "ngay_cap_nhat": (
            doc.get("ngay_cap_nhat").isoformat() if doc.get("ngay_cap_nhat") else None
        ),
    }


def _validate(cau_hoi: str, cau_tra_loi: str) -> None:
    if not cau_hoi or not cau_hoi.strip():
        raise FaqKhongHopLeError("Câu hỏi không được để trống.")
    if not cau_tra_loi or not cau_tra_loi.strip():
        raise FaqKhongHopLeError("Câu trả lời không được để trống.")


async def danh_sach_cong_khai(tu_khoa: str = "", danh_muc: str = "") -> list:
    """Chỉ trả FAQ đang HIỂN THỊ, lọc theo từ khóa & danh mục."""
    dieu_kien = {"trang_thai": TRANG_THAI_HIEN}
    if tu_khoa:
        dieu_kien["$or"] = [
            {"cau_hoi": {"$regex": tu_khoa, "$options": "i"}},
            {"cau_tra_loi": {"$regex": tu_khoa, "$options": "i"}},
        ]
    if danh_muc:
        dieu_kien["danh_muc"] = danh_muc

    cursor = database[COLLECTION].find(dieu_kien).sort("ngay_tao", 1)
    return [_chuan_hoa(d) async for d in cursor]


async def danh_sach_admin() -> list:
    """Admin thấy cả FAQ đang ẩn."""
    cursor = database[COLLECTION].find({}).sort("ngay_tao", -1)
    return [_chuan_hoa(d) async for d in cursor]


async def tao(cau_hoi: str, cau_tra_loi: str, danh_muc: str | None,
              id_nguoi_tao: ObjectId) -> dict:
    _validate(cau_hoi, cau_tra_loi)
    now = datetime.now(timezone.utc)
    doc = {
        "cau_hoi": cau_hoi.strip(),
        "cau_tra_loi": cau_tra_loi.strip(),
        "danh_muc": (danh_muc or "").strip() or None,
        "trang_thai": TRANG_THAI_HIEN,
        "id_nguoi_tao": id_nguoi_tao,
        "ngay_tao": now,
        "ngay_cap_nhat": now,
    }
    result = await database[COLLECTION].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _chuan_hoa(doc)


async def _tim(id_faq: str) -> dict:
    try:
        oid = ObjectId(id_faq)
    except (InvalidId, TypeError):
        raise KhongTimThayFaqError("Mã FAQ không hợp lệ.")
    doc = await database[COLLECTION].find_one({"_id": oid})
    if not doc:
        raise KhongTimThayFaqError("Không tìm thấy FAQ.")
    return doc


async def cap_nhat(id_faq: str, cau_hoi: str, cau_tra_loi: str,
                   danh_muc: str | None) -> dict:
    await _tim(id_faq)
    _validate(cau_hoi, cau_tra_loi)
    await database[COLLECTION].update_one(
        {"_id": ObjectId(id_faq)},
        {"$set": {
            "cau_hoi": cau_hoi.strip(),
            "cau_tra_loi": cau_tra_loi.strip(),
            "danh_muc": (danh_muc or "").strip() or None,
            "ngay_cap_nhat": datetime.now(timezone.utc),
        }},
    )
    return _chuan_hoa(await _tim(id_faq))


async def doi_trang_thai(id_faq: str, trang_thai: str) -> dict:
    if trang_thai not in (TRANG_THAI_HIEN, TRANG_THAI_AN):
        raise FaqKhongHopLeError("Trạng thái không hợp lệ.")
    await _tim(id_faq)
    await database[COLLECTION].update_one(
        {"_id": ObjectId(id_faq)},
        {"$set": {
            "trang_thai": trang_thai,
            "ngay_cap_nhat": datetime.now(timezone.utc),
        }},
    )
    return _chuan_hoa(await _tim(id_faq))


async def xoa_mem(id_faq: str) -> dict:
    """Xóa mềm: chuyển trạng thái sang Ẩn, người dùng thường không thấy."""
    return await doi_trang_thai(id_faq, TRANG_THAI_AN)
