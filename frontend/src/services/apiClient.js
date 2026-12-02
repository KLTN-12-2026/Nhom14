// Client gọi API backend (FastAPI) — dùng chung cho mọi service.
//
// Cách dùng:
//   goiApi('/api/users/login', { method: 'POST', body, token: false })
//
// Đặc điểm:
//   - Gắn sẵn "Authorization: Bearer <token>" nếu có token lưu cục bộ
//   - BE trả 4xx/5xx -> ném Error với message = "detail" của BE
//   - Không kết nối được BE (tắt server/CORS) -> ném Error "KHONG_KET_NOI"
//     để các service rơi về chế độ demo cục bộ (localStorage).

export const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const TOKEN_KEY = 'rising-idea-token';

export const LOI_KHONG_KET_NOI = 'KHONG_KET_NOI';

export function layToken() {
  return localStorage.getItem(TOKEN_KEY) || null;
}

export function luuToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function coToken() {
  return layToken() !== null;
}

export async function goiApi(path, { method = 'GET', body, token = true, thoiGian = 15000 } = {}) {
  const headers = { 'Content-Type': 'application/json' };

  if (token) {
    const tokenGiaTri = layToken();
    if (tokenGiaTri) {
      headers.Authorization = `Bearer ${tokenGiaTri}`;
    }
  }

  // Chống treo vĩnh viễn: BE chạy nhưng request không trả lời (kết nối kẹt,
  // Atlas chậm...) thì hủy sau `thoiGian` ms -> service rơi về bản demo, UI
  // không đứng trên "Đang xử lý..." mãi.
  let signal;
  if (typeof AbortSignal !== 'undefined' && AbortSignal.timeout) {
    signal = AbortSignal.timeout(thoiGian);
  }

  let response;

  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch {
    // fetch chỉ ném Error khi không kết nối được (DNS/refused/CORS chặn/timeout)
    throw new Error(LOI_KHONG_KET_NOI);
  }

  const du_lieu = await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(
      du_lieu?.detail || `Lỗi máy chủ (${response.status})`
    );
    error.statusCode = response.status;

    // Phiên bị đẩy do đăng nhập ở nơi khác -> báo FE dọn session.
    if (response.status === 401 && du_lieu?.detail === "Het_Phien") {
      window.dispatchEvent(new Event("rising-idea:het-phien"));
    }
    throw error;
  }

  return du_lieu;
}

// Upload file (multipart/form-data) — KHÔNG tự set Content-Type: trình duyệt
// phải tự thêm boundary. Dùng cho API tài liệu đính kèm của bài đăng.
export async function goiApiForm(path, form, { thoiGian = 30000 } = {}) {
  const headers = {};
  const tokenGiaTri = layToken();
  if (tokenGiaTri) headers.Authorization = `Bearer ${tokenGiaTri}`;

  let signal;
  if (typeof AbortSignal !== 'undefined' && AbortSignal.timeout) {
    signal = AbortSignal.timeout(thoiGian);
  }

  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method: 'POST',
      headers,
      body: form,
      signal,
    });
  } catch {
    throw new Error(LOI_KHONG_KET_NOI);
  }

  const du_lieu = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(
      du_lieu?.detail || `Lỗi máy chủ (${response.status})`
    );
    error.statusCode = response.status;

    // Phiên bị đẩy do đăng nhập ở nơi khác -> báo FE dọn session.
    if (response.status === 401 && du_lieu?.detail === "Het_Phien") {
      window.dispatchEvent(new Event("rising-idea:het-phien"));
    }
    throw error;
  }
  return du_lieu;
}
