// FAQ lưu trong MongoDB (collection FAQ) — admin CRUD, người dùng chỉ xem
// các câu đang ở trạng thái Hien_thi.
import { goiApi } from './apiClient';

export function layDanhSachFaq(tuKhoa = '', danhMuc = '') {
  const params = new URLSearchParams();
  if (tuKhoa) params.set('tu_khoa', tuKhoa);
  if (danhMuc) params.set('danh_muc', danhMuc);
  const qs = params.toString();
  return goiApi(`/api/faq${qs ? `?${qs}` : ''}`, { token: false });
}

export function layTatCaFaqAdmin() {
  return goiApi('/api/faq/admin/tat-ca');
}

export function taoFaq(duLieu) {
  return goiApi('/api/faq', { method: 'POST', body: duLieu });
}

export function capNhatFaq(id, duLieu) {
  return goiApi(`/api/faq/${encodeURIComponent(id)}`, {
    method: 'PUT',
    body: duLieu,
  });
}

export function doiTrangThaiFaq(id, trangThai) {
  return goiApi(`/api/faq/${encodeURIComponent(id)}/trang-thai`, {
    method: 'PUT',
    body: { trang_thai: trangThai },
  });
}

export function xoaFaq(id) {
  return goiApi(`/api/faq/${encodeURIComponent(id)}`, { method: 'DELETE' });
}

export const DANH_MUC_FAQ = [
  'Tài khoản',
  'Bài đăng',
  'Ví & nạp tiền',
  'Trợ lý AI',
  'Khác',
];
