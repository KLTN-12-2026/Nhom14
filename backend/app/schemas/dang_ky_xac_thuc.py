from datetime import date
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GuiMaDangKyRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    ho_ten: str = Field(min_length=2, max_length=50)
    nam_sinh: date
    gioi_tinh: str
    dien_thoai: str = Field(min_length=10, max_length=10)
    email: str = Field(min_length=5, max_length=150)
    ten_tk: str = Field(min_length=5, max_length=25)
    # FE băm Argon2 trước khi gửi — BE không nhận mật khẩu plaintext ở bước 1
    mat_khau_hash: str = Field(min_length=20)

    @field_validator("ten_tk")
    @classmethod
    def kiem_tra_ten_tk(cls, gia_tri: str) -> str:
        # str_strip_whitespace đã cắt 2 đầu; chặn nốt space ở giữa + dấu VN.
        # Ký tự đặc biệt khác (@, #, -, !...) vẫn hợp lệ.
        if re.search(r"\s", gia_tri) or re.search(r"[À-ỹà-ỹđĐ]", gia_tri):
            raise ValueError(
                "Tên đăng nhập không được chứa dấu cách hoặc dấu tiếng Việt."
            )
        return gia_tri


class XacThucDangKyRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: str = Field(min_length=5, max_length=150)
    ma_xac_thuc: str = Field(min_length=4, max_length=10)
