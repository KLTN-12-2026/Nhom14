
import asyncio

from bson import ObjectId
from datetime import datetime, timezone

from app.config.database import database
from app.utils.auth import TEN_CHUC_VU_ADMIN


class KhongTimThayNguoiDungError(Exception):
    pass


class ThaoTacKhongHopLeError(Exception):
    """Ví dụ: khóa chính mình, thiếu vai trò, thao tác trên chính mình."""
    pass


def _noi_dung_email_trang_thai(ho_ten: str, la_khoa: bool, ly_do: str) -> str:
    if la_khoa:
        return f"""
        <div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;
                    padding:24px;border:1px solid #eee;border-radius:12px">
          <h2 style="color:#dc2626">Rising Idea — Thông báo khóa tài khoản</h2>
          <p>Xin chào <b>{ho_ten}</b>,</p>
          <p>Tài khoản của bạn đã bị khóa do phát hiện hành vi vi phạm quy định
             của hệ thống (spam, nội dung bài đăng vi phạm hoặc từ 3 bài đăng
             bị ẩn/gỡ).</p>
          <p><b>Lý do:</b> {ly_do or 'Vi phạm quy định của hệ thống.'}</p>
          <p>Nếu bạn cho rằng đây là nhầm lẫn, vui lòng liên hệ quản trị viên
             để được kiểm tra lại.</p>
        </div>
        """
    return f"""
        <div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;
                    padding:24px;border:1px solid #eee;border-radius:12px">
          <h2 style="color:#059669">Rising Idea — Khôi phục tài khoản</h2>
          <p>Xin chào <b>{ho_ten}</b>,</p>
          <p>Sau khi điều tra và xác minh, chúng tôi xác nhận tài khoản của bạn
             không vi phạm. Tài khoản đã được <b>mở khóa</b> và bạn có thể đăng
             nhập bình thường.</p>
        </div>
        """


def _iso(thoi_gian):
    if not thoi_gian:
        return None
    if thoi_gian.tzinfo is None:
        thoi_gian = thoi_gian.replace(tzinfo=timezone.utc)
    return thoi_gian.isoformat()


async def _ghi_nhat_ky(
    id_quan_tri_vien: ObjectId,
    hanh_dong: str,
    loai_doi_tuong: str,
    ly_do: str = "",
):
    # Collection nhat_ky_quan_tri theo tài liệu database
    await database["nhat_ky_quan_tri"].insert_one({
        "id_quan_tri_vien": id_quan_tri_vien,
        "hanh_dong": hanh_dong,
        "loai_doi_tuong": loai_doi_tuong,
        "ly_do": ly_do.strip(),
        "ngay_tao": datetime.now(timezone.utc),
    })


async def _vai_tro_cua(id_nguoi_dung: ObjectId) -> str:
    """Đọc vai trò qua nguoi_dung_cv + chuc_vu; không có nhiệm -> Nguoi_Dung."""
    phan_quyen = await database["nguoi_dung_cv"].find_one({
        "id_nguoi_dung": id_nguoi_dung
    })

    if not phan_quyen:
        return "Nguoi_Dung"

    id_chuc_vu = phan_quyen.get("id_chuc_vu")
    if isinstance(id_chuc_vu, str) and ObjectId.is_valid(id_chuc_vu):
        id_chuc_vu = ObjectId(id_chuc_vu)

    chuc_vu = await database["chuc_vu"].find_one({"_id": id_chuc_vu})

    if chuc_vu and chuc_vu.get("ten_cv") in TEN_CHUC_VU_ADMIN:
        return "Quan_Tri_Vien"

    return "Nguoi_Dung"


def _chuan_hoa(nguoi_dung: dict, vai_tro: str) -> dict:
    nam_sinh = nguoi_dung.get("nam_sinh")
    # BSON date -> "YYYY-MM-DD" cho FE hiển thị
    if hasattr(nam_sinh, "date"):
        nam_sinh = nam_sinh.date().isoformat()

    return {
        "id": str(nguoi_dung["_id"]),
        "ten_tk": nguoi_dung["ten_tk"],
        "ho_ten": nguoi_dung.get("ho_ten", ""),
        "email": nguoi_dung.get("email", ""),
        "nam_sinh": nam_sinh,
        "gioi_tinh": nguoi_dung.get("gioi_tinh", ""),
        "dien_thoai": nguoi_dung.get("dien_thoai", ""),
        "vai_tro": vai_tro,
        # Tài khoản cũ chưa có trường trang_thai -> mặc định Hoat_Dong
        "trang_thai": nguoi_dung.get("trang_thai", "Hoat_Dong"),
        "ngay_tao": _iso(nguoi_dung.get("ngay_tao")),
        "ngay_cap_nhat": _iso(nguoi_dung.get("ngay_cap_nhat")),
    }


async def _tim_theo_ten(ten_tk: str) -> dict:
    nguoi_dung = await database["nguoi_dung"].find_one({
        "ten_tk": ten_tk
    })

    if not nguoi_dung:
        raise KhongTimThayNguoiDungError("Không tìm thấy tài khoản.")

    return nguoi_dung


async def lay_danh_sach_nguoi_dung(tim_kiem: str | None = None) -> list:
    """Danh sách người dùng cho trang Quản trị - PB17 (mới nhất trước)."""
    dieu_kien: dict = {}

    if tim_kiem:
        regex = {"$regex": tim_kiem, "$options": "i"}
        dieu_kien = {
            "$or": [
                {"ten_tk": regex},
                {"ho_ten": regex},
                {"email": regex},
            ]
        }

    cursor = database["nguoi_dung"].find(dieu_kien, {
        "mat_khau": 0
    }).sort("ngay_tao", -1)

    ket_qua = []
    async for nguoi_dung in cursor:
        vai_tro = await _vai_tro_cua(nguoi_dung["_id"])
        item = _chuan_hoa(nguoi_dung, vai_tro)
        # Số bài bị ẩn/gỡ — chỉ admin thấy (endpoint này yêu cầu quyền admin)
        item["so_bai_bi_an"] = await database["bai_dang"].count_documents({
            "id_nguoi_dang": nguoi_dung["_id"],
            "trang_thai": {"$in": ["Da_An", "Da_Xoa"]},
        })
        ket_qua.append(item)

    return ket_qua


async def doi_vai_tro(
    ten_tk: str,
    vai_tro_moi: str,
    id_quan_tri_vien: ObjectId,
) -> dict:
    """Đổi vai trò người dùng: cập nhật/ghi mới nguoi_dung_cv - PB17."""
    nguoi_dung = await _tim_theo_ten(ten_tk)

    if nguoi_dung["_id"] == id_quan_tri_vien:
        raise ThaoTacKhongHopLeError(
            "Không thể thay đổi quyền của chính tài khoản đang đăng nhập."
        )

    ten_cv_muc_tieu = "Quan_Tri_Vien" if vai_tro_moi == "Quan_Tri_Vien" else "Nguoi_Dung"

    chuc_vu = await database["chuc_vu"].find_one({
        "ten_cv": ten_cv_muc_tieu
    })

    if not chuc_vu:
        # Tự tạo nếu dữ liệu seed thiếu (bản demo dùng được mọi lúc)
        result = await database["chuc_vu"].insert_one({
            "ten_cv": ten_cv_muc_tieu,
            "mo_ta_cv": (
                "Quản trị hệ thống"
                if vai_tro_moi == "Quan_Tri_Vien"
                else "Người dùng thông thường"
            ),
        })
        id_chuc_vu_muc_tieu = result.inserted_id
    else:
        id_chuc_vu_muc_tieu = chuc_vu["_id"]

    now = datetime.now(timezone.utc)

    await database["nguoi_dung_cv"].update_one(
        {"id_nguoi_dung": nguoi_dung["_id"]},
        {
            "$set": {
                "id_chuc_vu": id_chuc_vu_muc_tieu,
                "ngay_phan_quyen": now,
            }
        },
        upsert=True,
    )

    await _ghi_nhat_ky(
        id_quan_tri_vien,
        "Cap_Nhat_Vai_Tro",
        f"nguoi_dung:{ten_tk}",
        ten_cv_muc_tieu,
    )

    return _chuan_hoa(nguoi_dung, vai_tro_moi)


async def _doi_trang_thai(
    ten_tk: str,
    trang_thai_moi: str,
    ly_do: str,
    id_quan_tri_vien: ObjectId,
    hanh_dong: str,
) -> dict:
    nguoi_dung = await _tim_theo_ten(ten_tk)

    if nguoi_dung["_id"] == id_quan_tri_vien:
        raise ThaoTacKhongHopLeError(
            "Không thể thao tác trên chính tài khoản đang đăng nhập."
        )

    await database["nguoi_dung"].update_one(
        {"_id": nguoi_dung["_id"]},
        {
            "$set": {
                "trang_thai": trang_thai_moi,
                "ngay_cap_nhat": datetime.now(timezone.utc),
            }
        }
    )

    await _ghi_nhat_ky(
        id_quan_tri_vien,
        hanh_dong,
        f"nguoi_dung:{ten_tk}",
        ly_do,
    )

    # Gửi email tới đúng địa chỉ người dùng dùng để đăng ký — báo lý do bị
    # khóa / báo đã khôi phục. Lỗi gửi mail không được làm hỏng thao tác.
    try:
        from app.config import email as email_config

        email_nhan = (nguoi_dung.get("email") or "").strip()
        if email_config.da_cau_hinh() and email_nhan:
            la_khoa = trang_thai_moi == "Bi_Khoa"
            await asyncio.to_thread(
                email_config.gui_email,
                email_nhan,
                f"{email_config.TEN_UNG_DUNG} — "
                + ("Thông báo khóa tài khoản" if la_khoa
                   else "Khôi phục tài khoản"),
                _noi_dung_email_trang_thai(
                    nguoi_dung.get("ho_ten", "bạn"),
                    la_khoa,
                    ly_do,
                ),
            )
    except Exception as error:
        print(f"[nguoi_dung_admin] Gui email that bai: {error!r}")

    return {"ten_tk": ten_tk, "trang_thai": trang_thai_moi}


async def khoa_tai_khoan(
    ten_tk: str,
    ly_do: str,
    id_quan_tri_vien: ObjectId,
) -> dict:
    """Khóa tài khoản (trang_thai Bi_Khoa; đăng nhập bị chặn) - PB17."""
    return await _doi_trang_thai(
        ten_tk,
        "Bi_Khoa",
        ly_do,
        id_quan_tri_vien,
        "Khoa_Tai_Khoan",
    )


async def mo_khoa_tai_khoan(
    ten_tk: str,
    id_quan_tri_vien: ObjectId,
) -> dict:
    """Mở khóa tài khoản (trang_thai về Hoat_Dong)."""
    return await _doi_trang_thai(
        ten_tk,
        "Hoat_Dong",
        "",
        id_quan_tri_vien,
        "Mo_Khoa_Tai_Khoan",
    )


async def doc_nhat_ky() -> list:
    """Nhật ký quản trị (nhat_ky_quan_tri) mới nhất trước.

    Trả thêm ho_ten_quan_tri_vien để FE hiển thị tên người đã thao tác
    thay vì ObjectId (@6af0...). Dùng 1 query lấy bản đồ id -> họ tên.
    """
    cursor = database["nhat_ky_quan_tri"].find({}).sort("ngay_tao", -1)

    dong_list = await cursor.to_list(length=None)

    # Bản đồ id người dùng -> họ tên / tên tài khoản (dự phòng)
    id_can = [
        dong["id_quan_tri_vien"]
        for dong in dong_list
        if isinstance(dong.get("id_quan_tri_vien"), ObjectId)
    ]
    ban_do_ten = {}
    if id_can:
        async for nguoi in database["nguoi_dung"].find(
            {"_id": {"$in": list(set(id_can))}},
            {"ho_ten": 1, "ten_tk": 1},
        ):
            ban_do_ten[nguoi["_id"]] = (
                nguoi.get("ho_ten") or nguoi.get("ten_tk") or ""
            )

    ket_qua = []
    for dong in dong_list:
        id_admin = dong.get("id_quan_tri_vien")
        ket_qua.append({
            "id": str(dong["_id"]),
            "id_quan_tri_vien": str(id_admin) if id_admin else None,
            "ho_ten_quan_tri_vien": ban_do_ten.get(id_admin, ""),
            "hanh_dong": dong["hanh_dong"],
            "loai_doi_tuong": dong.get("loai_doi_tuong", ""),
            "ly_do": dong.get("ly_do", ""),
            "ngay_tao": _iso(dong.get("ngay_tao")),
        })

    return ket_qua
