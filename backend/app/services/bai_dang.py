
from datetime import date, datetime, time, timezone
import base64
import binascii
import re
from pathlib import Path

from bson import ObjectId
from bson.errors import InvalidId
from gridfs import AsyncGridFSBucket
from pymongo.errors import InvalidDocument

from app.config.database import database

# Ảnh bài đăng lưu trong GridFS (MongoDB Atlas) để máy nào cũng xem được.
# DB chỉ giữ đường dẫn /api/media/<gridfs_id> — không lưu base64.
BUCKET_ANH = AsyncGridFSBucket(database, bucket_name="hinh_anh_bai_dang")

# Thư mục ảnh cũ (trước khi chuyển GridFS) — vẫn phục vụ để không gãy ảnh.
MEDIA_DIR = Path(__file__).resolve().parents[2] / "media"

# Bài đã phát sinh đóng góp: KHÔNG được đổi mục tiêu / thời hạn
_COL_GOP = ("khoan_gop_von", "khoan_quyen_gop", "khoan_dau_tu")


class BaiDaCoGopError(Exception):
    """Bài đã có người góp -> chỉ được sửa các thông tin giới hạn."""


async def _bai_da_co_gop(id_bai: ObjectId) -> bool:
    for ten in _COL_GOP:
        if await database[ten].find_one({"id_bai_dang": id_bai}):
            return True
    return False

_TIEN_TO_DATA_URL = "data:image/"


def _kieu_anh_tu_data_url(dau_phan: str) -> str:
    kieu = dau_phan[len(_TIEN_TO_DATA_URL):].split(";", 1)[0] or "jpeg"
    kieu = kieu.lower().strip()
    if kieu in ("png", "gif", "webp", "jpeg", "jpg"):
        return "jpeg" if kieu == "jpg" else kieu
    return "jpeg"


async def luu_anh_data_url(gia_tri: str) -> str:
    """Ảnh data URL -> lưu GridFS, trả về đường dẫn công khai /api/media/<id>.
    Ảnh đã là URL (http... hoặc /api/media/...) giữ nguyên."""
    if not gia_tri.startswith(_TIEN_TO_DATA_URL):
        return gia_tri

    dau_phan, _, du_lieu = gia_tri.partition(",")
    if not du_lieu:
        return gia_tri

    kieu = _kieu_anh_tu_data_url(dau_phan)
    try:
        noi_dung = base64.b64decode(du_lieu)
    except (binascii.Error, ValueError):
        return gia_tri

    if not noi_dung:
        return gia_tri

    id_gridfs = await BUCKET_ANH.upload_from_stream(
        f"anh-bai-dang.{kieu}",
        noi_dung,
        metadata={"loai_file": kieu, "content_type": f"image/{kieu}"},
    )
    return f"/api/media/{str(id_gridfs)}"


async def doc_anh_media(ten_file: str) -> tuple[bytes, str] | None:
    """Đọc ảnh từ GridFS theo ObjectId, hoặc từ thư mục media cũ theo tên file."""
    ten_file = (ten_file or "").strip()
    if not ten_file:
        return None

    if ObjectId.is_valid(ten_file):
        try:
            grid_out = await BUCKET_ANH.open_download_stream(ObjectId(ten_file))
            du_lieu = await grid_out.read()
            meta = grid_out.metadata or {}
            content_type = meta.get("content_type") or f"image/{meta.get('loai_file', 'jpeg')}"
            return du_lieu, content_type
        except Exception:
            # Không có trong GridFS ảnh -> thử file cũ trên đĩa
            pass

    an_toan = re.fullmatch(r"[A-Za-z0-9._-]+", ten_file)
    if not an_toan:
        return None

    tep = MEDIA_DIR / ten_file
    if not tep.is_file():
        return None

    duoi = tep.suffix.lower().lstrip(".")
    content_type = {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "gif": "image/gif",
        "webp": "image/webp",
    }.get(duoi, "application/octet-stream")
    return tep.read_bytes(), content_type


# Trạng thái bài đăng dùng chuẩn snake_case không dấu (đúng tài liệu database)
TRANG_THAI_MO_TA = {
    "Cho_Duyet": "Chờ duyệt",
    "Da_Duyet": "Đang diễn ra",
    "Tu_Choi": "Đã từ chối",
    "Da_An": "Đã ẩn",
}

LOAI_BAI_DANG_HOP_LE = ("Gọi Vốn", "Quyên Góp", "Đầu Tư")


class KhongTimThayBaiDangError(Exception):
    pass


class KhongCoQuyenBaiDangError(Exception):
    pass


def _date_to_datetime(ngay: date | None):
    # Chuyển date -> datetime UTC (bai_dang lưu kiểu BSON date)
    if ngay is None:
        return None

    return datetime.combine(ngay, time.min, tzinfo=timezone.utc)


def _utc_aware(thoi_gian: datetime):
    # MongoDB trả datetime "naive" (mất timezone) khi đọc từ DB, còn dữ liệu
    # guest mới từ FE luôn có tzinfo UTC -> so sánh >= giữa 2 kiểu văng
    # TypeError (can't compare offset-naive and offset-aware datetimes).
    if thoi_gian is None or thoi_gian.tzinfo is not None:
        return thoi_gian

    return thoi_gian.replace(tzinfo=timezone.utc)


def _tien(gia_tri) -> float:
    """Số tiền -> float an toàn: chấp nhận float/int/str/Decimal128."""
    if gia_tri is None:
        return 0.0
    try:
        return float(str(gia_tri))
    except (TypeError, ValueError):
        return 0.0


def _chuan_hoa(
    doc: dict,
    hinh_anh: list | None = None,
    ten_nguoi_dang: str | None = None,
) -> dict:
    # Đưa tài liệu MongoDB về dạng JSON thân thiện FE:
    # ObjectId -> str, datetime -> ISO, kèm hinh_anh[] theo hinh_anh_bai_dang.
    # Phòng thủ: dùng .get() cho mọi trường — bản ghi cũ thiếu trường
    # (tạo từ phiên trước/seed khác) vẫn trả JSON, không crash endpoint
    # (crash ngoài ExceptionMiddleware sẽ mất CORS header -> FE tưởng BE tắt).
    thoi_gian_bat_dau = doc.get("thoi_gian_bat_dau")
    thoi_gian_ket_thuc = doc.get("thoi_gian_ket_thuc")
    ngay_tao = doc.get("ngay_tao")
    ngay_cap_nhat = doc.get("ngay_cap_nhat") or ngay_tao

    return {
        "id": str(doc["_id"]),
        "loai_bai_dang": doc.get("loai_bai_dang", ""),
        "tieu_de": doc.get("tieu_de", ""),
        "da_chinh_sua": bool(doc.get("da_chinh_sua", False)),
        # Ghép tên tại thời điểm đọc (bai_dang vẫn chỉ lưu id_nguoi_dang):
        # truy vấn trang chi tiết/danh sách thêm bảng tên người dùng theo id,
        # ai xem (kể cả tài khoản thường) cũng thấy tên người đăng.
        "ten_nguoi_dang": ten_nguoi_dang or None,
        "noi_dung": doc.get("noi_dung", ""),
        "trang_thai": doc.get("trang_thai", "Cho_Duyet"),
        "muc_tieu": _tien(doc.get("muc_tieu")),
        # Tổng đã huy động (khoan_gop_von/khoan_quyen_gop/khoan_dau_tu
        # cộng dồn vào bai_dang sau mỗi lần góp) — FE đọc trực tiếp
        # cho thanh tiến độ, không cần gọi thêm API danh sách người góp.
        "so_tien_da_gop": _tien(doc.get("so_tien_da_gop")),
        "don_vi_tien_te": doc.get("don_vi_tien_te", "VND"),
        "thoi_gian_bat_dau": thoi_gian_bat_dau.isoformat()
        if thoi_gian_bat_dau
        else None,
        "thoi_gian_ket_thuc": thoi_gian_ket_thuc.isoformat()
        if thoi_gian_ket_thuc
        else None,
        "id_nguoi_dang": str(doc["id_nguoi_dang"])
        if doc.get("id_nguoi_dang")
        else None,
        "id_nguoi_duyet": str(doc["id_nguoi_duyet"])
        if doc.get("id_nguoi_duyet")
        else None,
        "ngay_tao": ngay_tao.isoformat() if ngay_tao else None,
        "ngay_cap_nhat": ngay_cap_nhat.isoformat() if ngay_cap_nhat else None,
        "hinh_anh": hinh_anh or [],
    }


async def lay_ban_do_ten_nguoi_dang(danh_sach_id: list) -> dict:
    # Ghép tên hiển thị theo id người dùng tại thời điểm đọc — collection
    # bai_dang vẫn chỉ lưu id_nguoi_dang (không đổi schema DB). Một truy vấn
    # duy nhất với $in cho cả danh sách nên chi phí thấp.
    id_hop_le = [
        ObjectId(ma) for ma in danh_sach_id if ma and ObjectId.is_valid(ma)
    ]
    if not id_hop_le:
        return {}

    cursor = database["nguoi_dung"].find({"_id": {"$in": id_hop_le}})

    return {
        str(nguoi_dung["_id"]): (
            nguoi_dung.get("ho_ten") or nguoi_dung.get("ten_tk") or ""
        )
        async for nguoi_dung in cursor
    }


async def doc_hinh_anh(id_bai_dang: ObjectId) -> list:
    cursor = database["hinh_anh_bai_dang"].find(
        {"id_bai_dang": id_bai_dang}
    ).sort("thu_tu_hien_thi", 1)

    return [
        {
            "id": str(anh["_id"]),
            "duong_dan_hinh_anh": anh["duong_dan_hinh_anh"],
            "thu_tu_hien_thi": anh["thu_tu_hien_thi"],
        }
        async for anh in cursor
    ]


async def _luu_hinh_anh(id_bai_dang: ObjectId, hinh_anh: list[str]):
    # Xóa ảnh cũ rồi ghi lại theo thứ tự mới (dạng giản tiện - đủ dùng)
    await database["hinh_anh_bai_dang"].delete_many({
        "id_bai_dang": id_bai_dang
    })

    if not hinh_anh:
        return

    tai_lieu = []
    for thu_tu, duong_dan in enumerate(hinh_anh):
        duong_dan_luu = await luu_anh_data_url(duong_dan)
        tai_lieu.append({
            "id_bai_dang": id_bai_dang,
            "duong_dan_hinh_anh": duong_dan_luu,
            "thu_tu_hien_thi": thu_tu + 1,
        })

    await database["hinh_anh_bai_dang"].insert_many(tai_lieu)


async def tao_bai_dang(du_lieu: dict, id_nguoi_dang: ObjectId) -> dict:
    collection = database["bai_dang"]
    now = datetime.now(timezone.utc)

    bai_dang = {
        "loai_bai_dang": du_lieu["loai_bai_dang"],
        "tieu_de": du_lieu["tieu_de"],
        "noi_dung": du_lieu["noi_dung"],
        # Bài mới luôn chờ duyệt (PB19: admin kiểm tra trước khi công khai)
        "trang_thai": "Cho_Duyet",
        "muc_tieu": float(du_lieu["muc_tieu"]),
        "don_vi_tien_te": du_lieu.get("don_vi_tien_te", "VND"),
        "thoi_gian_bat_dau": _date_to_datetime(du_lieu.get("thoi_gian_bat_dau")) or now,
        "thoi_gian_ket_thuc": _date_to_datetime(du_lieu["thoi_gian_ket_thuc"]),
        "id_nguoi_dang": id_nguoi_dang,
        "id_nguoi_duyet": None,
        "ngay_tao": now,
        "ngay_cap_nhat": now,
    }

    # Mốc kết thúc phải sau mốc bắt đầu
    if bai_dang["thoi_gian_bat_dau"] >= bai_dang["thoi_gian_ket_thuc"]:
        raise ValueError(
            "Thời gian kết thúc phải sau thời gian bắt đầu."
        )

    try:
        result = await collection.insert_one(bai_dang)
        bai_dang["_id"] = result.inserted_id
    except InvalidDocument as error:
        raise ValueError(f"Dữ liệu bài đăng không hợp lệ: {error}")

    await _luu_hinh_anh(bai_dang["_id"], du_lieu.get("hinh_anh") or [])

    return _chuan_hoa(
        bai_dang,
        await doc_hinh_anh(bai_dang["_id"]),
        (await lay_ban_do_ten_nguoi_dang([str(id_nguoi_dang)])).get(
            str(id_nguoi_dang)
        ),
    )


async def doc_bai_dang(id_bai_dang: str) -> dict | None:
    if not ObjectId.is_valid(id_bai_dang):
        return None

    return await database["bai_dang"].find_one({
        "_id": ObjectId(id_bai_dang)
    })


async def lay_bai_dang_theo_id(
    id_bai_dang: str,
    id_nguoi_hien_tai: ObjectId | None = None,
    la_quan_tri: bool = False,
) -> dict:
    """Chi tiết 1 bài — PB10.

    Bài CÔNG KHAI (Da_Duyet) ai cũng xem được; bài Chờ duyệt / Từ chối /
    Bị ẩn chỉ CHỦ BÀI hoặc QUẢN TRỊ VIÊN xem được (người lạ coi như 404).
    """
    bai_dang = await doc_bai_dang(id_bai_dang)

    if not bai_dang:
        raise KhongTimThayBaiDangError("Không tìm thấy bài đăng.")

    if (
        bai_dang.get("trang_thai") != "Da_Duyet"
        and not la_quan_tri
        and id_nguoi_hien_tai != bai_dang.get("id_nguoi_dang")
    ):
        raise KhongTimThayBaiDangError("Không tìm thấy bài đăng.")

    return _chuan_hoa(
        bai_dang,
        await doc_hinh_anh(bai_dang["_id"]),
        (await lay_ban_do_ten_nguoi_dang([str(bai_dang.get("id_nguoi_dang"))])).get(
            str(bai_dang.get("id_nguoi_dang"))
        ),
    )


async def lay_bai_dang_cong_khai(
    loai: str | None = None,
    tim_kiem: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list:
    # Chỉ bài đã duyệt mới hiển thị công khai (PB10)
    dieu_kien: dict = {"trang_thai": "Da_Duyet"}

    if loai:
        dieu_kien["loai_bai_dang"] = loai

    if tim_kiem:
        dieu_kien["tieu_de"] = {"$regex": tim_kiem, "$options": "i"}

    cursor = database["bai_dang"].find(dieu_kien).sort(
        "ngay_tao", -1
    ).skip(max(0, skip)).limit(max(1, min(100, limit)))

    danh_sach = []
    async for bai_dang in cursor:
        danh_sach.append(bai_dang)

    # Ghép tên người đăng một truy vấn cho cả danh sách
    ban_do_ten = await lay_ban_do_ten_nguoi_dang(
        [str(bai_dang.get("id_nguoi_dang")) for bai_dang in danh_sach]
    )

    return [
        _chuan_hoa(
            bai_dang,
            await doc_hinh_anh(bai_dang["_id"]),
            ban_do_ten.get(str(bai_dang.get("id_nguoi_dang"))),
        )
        for bai_dang in danh_sach
    ]


async def lay_bai_dang_cua_toi(id_nguoi_dang: ObjectId) -> list:
    # Tất cả trạng thái - phục vụ trang "Bài đăng của tôi" (PB09)
    cursor = database["bai_dang"].find({
        "id_nguoi_dang": id_nguoi_dang
    }).sort("ngay_tao", -1)

    danh_sach = []
    async for bai_dang in cursor:
        danh_sach.append(bai_dang)

    ban_do_ten = await lay_ban_do_ten_nguoi_dang(
        [str(bai_dang.get("id_nguoi_dang")) for bai_dang in danh_sach]
    )

    return [
        _chuan_hoa(
            bai_dang,
            await doc_hinh_anh(bai_dang["_id"]),
            ban_do_ten.get(str(bai_dang.get("id_nguoi_dang"))),
        )
        for bai_dang in danh_sach
    ]


async def cap_nhat_bai_dang(id_bai_dang: str, du_lieu: dict,
                            id_nguoi_dang: ObjectId) -> dict:
    bai_dang = await doc_bai_dang(id_bai_dang)

    if not bai_dang:
        raise KhongTimThayBaiDangError("Không tìm thấy bài đăng.")

    if str(bai_dang["id_nguoi_dang"]) != str(id_nguoi_dang):
        raise KhongCoQuyenBaiDangError(
            "Chỉ chủ sở hữu mới được cập nhật bài đăng."
        )

    du_lieu_moi = {
        key: value for key, value in du_lieu.items() if value is not None
    }

    if not du_lieu_moi:
        return await lay_bai_dang_theo_id(
            id_bai_dang, id_nguoi_hien_tai=id_nguoi_dang
        )

    # Bài đã có đóng góp -> giữ nguyên mục tiêu & thời hạn (kể cả FE có gửi)
    if await _bai_da_co_gop(bai_dang["_id"]):
        khoa = {"muc_tieu", "thoi_gian_bat_dau", "thoi_gian_ket_thuc"}
        if khoa.intersection(du_lieu_moi):
            raise BaiDaCoGopError(
                "Bài đăng đã phát sinh đóng góp — chỉ có thể cập nhật tiêu đề, "
                "người tạo, mô tả, tài liệu chi tiết và ảnh dự án."
            )

    if "thoi_gian_bat_dau" in du_lieu_moi:
        du_lieu_moi["thoi_gian_bat_dau"] = _date_to_datetime(
            du_lieu_moi["thoi_gian_bat_dau"]
        )

    if "thoi_gian_ket_thuc" in du_lieu_moi:
        du_lieu_moi["thoi_gian_ket_thuc"] = _date_to_datetime(
            du_lieu_moi["thoi_gian_ket_thuc"]
        )

    if "muc_tieu" in du_lieu_moi:
        du_lieu_moi["muc_tieu"] = float(du_lieu_moi["muc_tieu"])

    bat_dau = du_lieu_moi.get(
        "thoi_gian_bat_dau", bai_dang.get("thoi_gian_bat_dau")
    )
    ket_thuc = du_lieu_moi.get(
        "thoi_gian_ket_thuc", bai_dang.get("thoi_gian_ket_thuc")
    )

    if bat_dau and ket_thuc:
        # Mọi phép so sánh đều dùng chuẩn UTC-aware (Mongo trả naive)
        bat_dau = _utc_aware(bat_dau)
        ket_thuc = _utc_aware(ket_thuc)

    if bat_dau and ket_thuc and bat_dau >= ket_thuc:
        raise ValueError("Thời gian kết thúc phải sau thời gian bắt đầu.")

    now = datetime.now(timezone.utc)
    du_lieu_moi["ngay_cap_nhat"] = now
    # Đánh dấu bài đã từng chỉnh sửa để FE hiện nhãn "Đã chỉnh sửa"
    du_lieu_moi["da_chinh_sua"] = True

    # Sửa bài sau khi duyệt -> phải duyệt lại (PB08 ràng buộc)
    if bai_dang["trang_thai"] == "Da_Duyet":
        du_lieu_moi["trang_thai"] = "Cho_Duyet"
        du_lieu_moi["id_nguoi_duyet"] = None

    await database["bai_dang"].update_one(
        {"_id": bai_dang["_id"]},
        {"$set": du_lieu_moi}
    )

    # Ghi vết chỉnh sửa vào lich_su_duyet_bai để xem lại lịch sử (dùng chung
    # timeline với duyệt/từ chối/ẩn/hiện trên trang quản trị)
    await database["lich_su_duyet_bai"].insert_one({
        "id_bai_dang": bai_dang["_id"],
        "id_nguoi_duyet": id_nguoi_dang,
        "hanh_dong": "Cap_Nhat",
        "ly_do": "Người gọi vốn cập nhật nội dung bài đăng.",
        "ngay_tao": now,
    })

    if "hinh_anh" in du_lieu:
        await _luu_hinh_anh(
            bai_dang["_id"],
            du_lieu["hinh_anh"] or []
        )

    return await lay_bai_dang_theo_id(
        id_bai_dang, id_nguoi_hien_tai=id_nguoi_dang
    )


async def xoa_bai_dang(id_bai_dang: str, id_nguoi_dang: ObjectId) -> None:
    bai_dang = await doc_bai_dang(id_bai_dang)

    if not bai_dang:
        raise KhongTimThayBaiDangError("Không tìm thấy bài đăng.")

    if str(bai_dang["id_nguoi_dang"]) != str(id_nguoi_dang):
        raise KhongCoQuyenBaiDangError(
            "Chỉ chủ sở hữu mới được xóa bài đăng."
        )

    await database["bai_dang"].delete_one({"_id": bai_dang["_id"]})
    await database["hinh_anh_bai_dang"].delete_many({
        "id_bai_dang": bai_dang["_id"]
    })


# ---------- Quản trị viên (PB18, PB19) ----------


async def lay_bai_dang_quan_tri(trang_thai: str | None = None) -> list:
    dieu_kien: dict = {}

    if trang_thai:
        dieu_kien["trang_thai"] = trang_thai

    cursor = database["bai_dang"].find(dieu_kien).sort("ngay_tao", -1)

    danh_sach = []
    async for bai_dang in cursor:
        danh_sach.append(bai_dang)

    ban_do_ten = await lay_ban_do_ten_nguoi_dang(
        [str(bai_dang.get("id_nguoi_dang")) for bai_dang in danh_sach]
    )

    return [
        _chuan_hoa(
            bai_dang,
            await doc_hinh_anh(bai_dang["_id"]),
            ban_do_ten.get(str(bai_dang.get("id_nguoi_dang"))),
        )
        for bai_dang in danh_sach
    ]


async def duyet_bai_dang(id_bai_dang: str, hanh_dong: str,
                         ly_do: str, id_nguoi_duyet: ObjectId) -> dict:
    bai_dang = await doc_bai_dang(id_bai_dang)

    if not bai_dang:
        raise KhongTimThayBaiDangError("Không tìm thấy bài đăng.")

    if hanh_dong == "Tu_Choi" and not ly_do.strip():
        raise ValueError("Vui lòng nhập lý do từ chối.")

    trang_thai_moi = "Da_Duyet" if hanh_dong == "Duyet" else "Tu_Choi"

    # Idempotent: request lặp (bấm 2 lần / timeout rồi retry / 2 tab) mà
    # bài đã ở đúng trạng thái đích -> trả thành công, KHÔNG ghi trùng
    # lịch sử, nhật ký hay gửi thông báo lần 2.
    if bai_dang["trang_thai"] == trang_thai_moi:
        return await lay_bai_dang_theo_id(id_bai_dang, la_quan_tri=True)

    if bai_dang["trang_thai"] != "Cho_Duyet":
        raise ValueError(
            "Bài đăng không còn ở trạng thái chờ duyệt — có thể đã được "
            "xử lý ở tab khác. Vui lòng làm mới danh sách."
        )

    now = datetime.now(timezone.utc)

    await database["bai_dang"].update_one(
        {"_id": bai_dang["_id"]},
        {
            "$set": {
                "trang_thai": trang_thai_moi,
                "id_nguoi_duyet": id_nguoi_duyet,
                "ngay_cap_nhat": now,
            }
        }
    )

    # Ghi lịch sử duyệt (collection lich_su_duyet_bai theo tài liệu database)
    await database["lich_su_duyet_bai"].insert_one({
        "id_bai_dang": bai_dang["_id"],
        "id_nguoi_duyet": id_nguoi_duyet,
        "hanh_dong": hanh_dong,
        "ly_do": ly_do.strip(),
        "ngay_tao": now,
    })

    # Ghi nhật ký quản trị (nhat_ky_quan_tri)
    await database["nhat_ky_quan_tri"].insert_one({
        "id_quan_tri_vien": id_nguoi_duyet,
        "hanh_dong": f"Duyet_Bai_{hanh_dong}",
        "loai_doi_tuong": f"bai_dang:{id_bai_dang}",
        "ly_do": ly_do.strip(),
        "ngay_tao": now,
    })

    # Thông báo cho người đăng kết quả duyệt (module thong_bao)
    try:
        from app.services.thong_bao import tao_thong_bao

        if trang_thai_moi == "Da_Duyet":
            await tao_thong_bao(
                bai_dang["id_nguoi_dang"],
                loai_thong_bao="Ket_Qua_Duyet",
                tieu_de=f'Bài "{bai_dang.get("tieu_de", "")}" đã được duyệt ✅',
                noi_dung=(
                    "Chúc mừng! Bài đăng của bạn đã được quản trị viên phê "
                    "duyệt và đang hiển thị công khai trên danh mục dự án."
                ),
                loai_doi_tuong=f"bai_dang:{id_bai_dang}",
            )
        else:
            await tao_thong_bao(
                bai_dang["id_nguoi_dang"],
                loai_thong_bao="Ket_Qua_Duyet",
                tieu_de=f'Bài "{bai_dang.get("tieu_de", "")}" đã bị từ chối 🚫',
                noi_dung=(
                    f"Lý do: {ly_do.strip()}. Bạn có thể chỉnh sửa nội dung "
                    "và gửi duyệt lại bất cứ lúc nào."
                ),
                loai_doi_tuong=f"bai_dang:{id_bai_dang}",
            )
    except Exception:
        # Thông báo là phụ trợ — lỗi không được làm sập duyệt bài
        pass

    # la_quan_tri=True: bài vừa bị từ chối là Tu_Choi, không công khai —
    # thiếu cờ này sẽ làm lay_bai_dang_theo_id ném 404 dù DB đã cập nhật.
    return await lay_bai_dang_theo_id(id_bai_dang, la_quan_tri=True)


async def an_hien_bai_dang(
    id_bai_dang: str,
    hanh_dong: str,
    ly_do: str,
    id_nguoi_duyet: ObjectId,
) -> dict:
    """Ẩn / Hiện bài đã duyệt - PB18 (trạng thái Da_An / Da_Duyet).

    Bài bị ẩn biến mất khỏi danh sách công khai (lay_bai_dang_cong_khai
    chỉ trả Da_Duyet) và hiển thị rõ trong trang quản lý. Mỗi lần ẩn/hiện
    đều ghi lich_su_duyet_bai để truy vết như duyệt/từ chối.
    """
    bai_dang = await doc_bai_dang(id_bai_dang)

    if not bai_dang:
        raise KhongTimThayBaiDangError("Không tìm thấy bài đăng.")

    if hanh_dong == "An":
        if bai_dang["trang_thai"] == "Da_An":
            raise ValueError("Bài đăng đã ở trạng thái ẩn.")
        trang_thai_moi = "Da_An"
    elif hanh_dong == "Hien":
        if bai_dang["trang_thai"] != "Da_An":
            raise ValueError("Chỉ hiện lại bài đang bị ẩn.")
        trang_thai_moi = "Da_Duyet"
    else:
        raise ValueError("Hành động không hợp lệ. Nhận 'An' hoặc 'Hien'.")

    now = datetime.now(timezone.utc)

    await database["bai_dang"].update_one(
        {"_id": bai_dang["_id"]},
        {"$set": {"trang_thai": trang_thai_moi, "ngay_cap_nhat": now}},
    )

    await database["lich_su_duyet_bai"].insert_one({
        "id_bai_dang": bai_dang["_id"],
        "id_nguoi_duyet": id_nguoi_duyet,
        "hanh_dong": "An_Bai" if hanh_dong == "An" else "Hien_Bai",
        "ly_do": ly_do.strip(),
        "ngay_tao": now,
    })

    # Ghi nhật ký quản trị (nhat_ky_quan_tri)
    await database["nhat_ky_quan_tri"].insert_one({
        "id_quan_tri_vien": id_nguoi_duyet,
        "hanh_dong": "An_Bai" if hanh_dong == "An" else "Hien_Bai",
        "loai_doi_tuong": f"bai_dang:{id_bai_dang}",
        "ly_do": ly_do.strip(),
        "ngay_tao": now,
    })

    # Thông báo cho người đăng khi bài bị ẩn (khi hiện lại không cần báo)
    if hanh_dong == "An":
        try:
            from app.services.thong_bao import tao_thong_bao

            await tao_thong_bao(
                bai_dang["id_nguoi_dang"],
                loai_thong_bao="He_Thong",
                tieu_de=f'Bài "{bai_dang.get("tieu_de", "")}" đã bị ẩn 🙈',
                noi_dung=(
                    f"Lý do: {ly_do.strip() or 'vi phạm quy định nội dung'}. "
                    "Liên hệ quản trị viên nếu bạn cho rằng đây là nhầm lẫn."
                ),
                loai_doi_tuong=f"bai_dang:{id_bai_dang}",
            )
        except Exception:
            pass

    return await lay_bai_dang_theo_id(id_bai_dang, la_quan_tri=True)


async def doc_lich_su_duyet(id_bai_dang: str) -> list:
    cursor = database["lich_su_duyet_bai"].find({
        "id_bai_dang": ObjectId(id_bai_dang)
    }).sort("ngay_tao", -1)

    return [
        {
            "id": str(duyet["_id"]),
            "id_bai_dang": str(duyet["id_bai_dang"]),
            "id_nguoi_duyet": str(duyet["id_nguoi_duyet"]),
            "hanh_dong": duyet["hanh_dong"],
            "ly_do": duyet.get("ly_do", ""),
            "ngay_tao": duyet["ngay_tao"].isoformat(),
        }
        async for duyet in cursor
    ]
