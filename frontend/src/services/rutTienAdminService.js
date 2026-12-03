// Duyệt rút tiền phía quản trị viên — BE-first.
import { goiApi, LOI_KHONG_KET_NOI } from './apiClient';

const DUONG_DAN = '/api/admin/rut-tien';

export async function layYeuCauRutTien(trangThai = '') {
  const query = trangThai
    ? `?trang_thai=${encodeURIComponent(trangThai)}`
    : '';

  try {
    const danh_sach = await goiApi(`${DUONG_DAN}${query}`);
    return Array.isArray(danh_sach) ? danh_sach : [];
  } catch (error) {
    if (error.message === LOI_KHONG_KET_NOI) return null;
    throw error;
  }
}

export async function duyetRutTien(idGiaoDich, ghiChu = '', maGiaoDichNganHang = '') {
  return goiApi(
    `${DUONG_DAN}/${encodeURIComponent(idGiaoDich)}/duyet`,
    { method: 'PUT', body: { ghi_chu: ghiChu.trim(), ma_giao_dich_ngan_hang: maGiaoDichNganHang.trim() } }
  );
}

export async function tuChoiRutTien(idGiaoDich, lyDo) {
  if (!lyDo.trim()) {
    throw new Error('Vui lòng nhập lý do từ chối.');
  }

  return goiApi(
    `${DUONG_DAN}/${encodeURIComponent(idGiaoDich)}/tu-choi`,
    { method: 'PUT', body: { ly_do: lyDo.trim() } }
  );
}
