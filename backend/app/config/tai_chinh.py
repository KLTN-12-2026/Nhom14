"""Quy tắc tài chính dùng chung cho ví, góp vốn và ví dự án.

Mọi mức tiền trong hệ thống là VND. Các hàm làm tròn ở đây dùng
ROUND_HALF_UP (làm tròn lên .5) thay vì round() mặc định của Python
(banker's rounding) để số tiền hiển thị/ghi DB luôn đúng kỳ vọng.
"""

from decimal import Decimal, ROUND_HALF_UP


# Giới hạn mỗi khoản ủng hộ / góp vốn / đầu tư qua ví
MONEY_MIN_GOP = 10_000.0
MONEY_MAX_GOP = 500_000_000.0

# Phí nền tảng khi GIẢI NGÂN (chỉ áp dụng cho bài Gọi vốn):
# Trừ 3% trên số tiền MỤC TIÊU (không tính số tiền dư vượt mục tiêu).
# Số tiền phí được chuyển vào ví admin thực hiện giải ngân.
TY_LE_PHI_GIAI_NGAN_GOI_VON = 0.03

# Phí xử lý hoàn trả khi dự án thất bại (trừ trên từng khoản góp):
# - Gọi vốn cộng đồng: người góp nhận 95%, nền tảng giữ 5% (trừ 5% mỗi khoản).
# - Quyên góp: người góp nhận 97%, nền tảng giữ 3% (trừ 3% mỗi khoản).
TY_LE_PHI_HOAN_TRA = 0.05
TY_LE_PHI_HOAN_TRA_QUYEN_GOP = 0.03


def lam_tron_tien(so_tien: float) -> float:
    """Làm tròn VND đến đồng theo ROUND_HALF_UP."""
    return float(
        Decimal(str(so_tien)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )


def tinh_phi(so_tien: float, ty_le: float) -> float:
    """Tính phí trên một khoản tiền, làm tròn đến đồng."""
    return lam_tron_tien(float(so_tien) * float(ty_le))
