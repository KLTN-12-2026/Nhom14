from pydantic import BaseModel, ConfigDict, Field


class FaqCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    cau_hoi: str = Field(min_length=1, max_length=500)
    cau_tra_loi: str = Field(min_length=1, max_length=10000)
    danh_muc: str | None = Field(default=None, max_length=100)


class FaqUpdate(FaqCreate):
    pass


class FaqTrangThai(BaseModel):
    trang_thai: str = Field(min_length=1, max_length=30)
