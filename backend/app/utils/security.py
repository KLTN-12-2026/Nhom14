
import hashlib
import re

from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

# Dấu vết hash SHA-256 hex (luồng đăng ký cũ băm ở FE, không tương thích pwdlib).
_SHA256_HEX_RE = re.compile(r"^[a-f0-9]{64}$", re.IGNORECASE)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def _la_sha256_hex(hashed_password: str) -> bool:
    return bool(_SHA256_HEX_RE.fullmatch((hashed_password or "").strip()))


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    # Tương thích ngược: tài khoản cũ lưu SHA-256 hex (do FE băm trước đây).
    # So sánh an toàn bằng SHA-256 của mật khẩu nhập vào.
    if _la_sha256_hex(hashed_password):
        tinh = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()
        return tinh.lower() == hashed_password.strip().lower()

    return password_hash.verify(
        plain_password,
        hashed_password
    )
