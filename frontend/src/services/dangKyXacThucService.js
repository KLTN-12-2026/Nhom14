// Đăng ký có xác thực email: bước 1 gửi mã (payload tạm, chưa tạo user),
// bước 2 nhập mã đúng thì BE mới insert tài khoản vào DB.
import { goiApi } from './apiClient';

export function guiMaDangKy(payload) {
  return goiApi('/api/auth/dang-ky/gui-ma', {
    method: 'POST',
    token: false,
    body: payload,
  });
}

export function xacThucDangKy(email, maXacThuc) {
  return goiApi('/api/auth/dang-ky/xac-thuc', {
    method: 'POST',
    token: false,
    body: { email, ma_xac_thuc: maXacThuc },
  });
}
