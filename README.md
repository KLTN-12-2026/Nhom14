# Rising Idea - Nền tảng gọi vốn cộng đồng tích hợp trợ lý AI

> Đồ án tốt nghiệp — **Nhóm 14** · GVHD: ThS. Nguyễn Phúc Minh Tú

## 1. Mô tả về dự án

**Rising Idea** là nền tảng gọi vốn cộng đồng (crowdfunding) tích hợp trợ lý AI, nơi kết nối
người có ý tưởng với những người sẵn sàng đồng hành cùng dự án. Người dùng có thể công khai
ý tưởng của mình dưới 3 hình thức:

- **Gọi vốn cộng đồng** — kêu gọi cộng đồng cùng góp vốn hiện thực hóa dự án
- **Quyên góp** — kêu gọi đóng góp vì mục đích thiện nguyện, không nhằm lợi nhuận
- **Đầu tư** — mời gọi nhà đầu tư đồng vốn, chia sẻ lợi nhuận theo thỏa thuận

Mọi bài đăng được quản trị viên kiểm duyệt trước khi công khai; tiến độ gây quỹ, hạn gây quỹ
và lịch sử giao dịch được hiển thị minh bạch. Trợ lý AI **Rising Bot** (Google Gemini) hỗ trợ
người dùng tra cứu và sử dụng nền tảng.

**Hiện trạng:** Frontend nối API với backend theo nguyên tắc **BE-first** — dữ liệu thật
lưu trong **MongoDB Atlas**, frontend chỉ rơi về dữ liệu demo cục bộ khi backend tắt. Backend
Python + FastAPI đã hoàn thành các module của Sprint: tài khoản (kèm khôi phục mật khẩu qua
Gmail thật), ví số dư (nạp QR chờ duyệt, **rút tiền về ngân hàng có luồng tạm giữ**), bài đăng,
góp vốn, ví dự án escrow, tố cáo, thông báo, kiểm duyệt/ẩn–hiện bài, quản trị người dùng/nạp/rút,
tài liệu PDF/ảnh (GridFS) và trợ lý AI Rising Bot — chi tiết xem [`backend/Readme.md`](backend/Readme.md).

## 2. Tính năng

### Người dùng
- **Trang chủ**: giới thiệu nền tảng, dự án nổi bật, cách hoạt động + widget **trợ lý AI
  Rising Bot** (nút nổi góc phải, hội thoại nhiều lượt có nhớ ngữ cảnh)
- **Tài khoản**: đăng ký **2 bước** (nhập thông tin → xác thực email bằng mã 6 số
  hiệu lực **1 phút**, gửi lại tối đa 1 lần/phút; tài khoản chỉ được tạo sau khi mã đúng),
  đăng nhập (JWT, đẩy phiên cũ khi đăng nhập ở nơi khác), quên mật khẩu **3 bước qua Gmail thật**
  (mã 6 số, hiệu lực 1 phút, gửi lại sau 60 giây), đổi mật khẩu, thông tin cá nhân
  (sửa họ tên/năm sinh/giới tính/số điện thoại; **email và số dư chỉ xem**).
  Quy tắc chung: tên tài khoản 5–25 ký tự, mật khẩu 8–25 ký tự, chỉ cấm dấu tiếng Việt
  và khoảng trống (ký tự đặc biệt được phép), số điện thoại đúng 10 chữ số (không trùng).
- **Hướng dẫn sau đăng nhập**: popup hướng dẫn nhanh xuất hiện sau khi đăng nhập; có
  tùy chọn "Không hiển thị lại trong 1 ngày" (lưu theo tài khoản).
- **Bài đăng**: tạo bài mới (kèm chọn **loại bài đăng**), cập nhật/xóa bài, quản lý
  **Bài đăng của tôi**, xem danh sách bài công khai và chi tiết (ảnh, mô tả, tiến độ/hạn gây quỹ).
  Danh sách sắp xếp mặc định theo **% tiến độ cao nhất**, có nhãn **đã giải ngân/đã hoàn trả**
  trên thẻ bài. Hỗ trợ **nhiều ảnh** (tối đa 10, ảnh đầu là ảnh đại diện, lưu GridFS nên xem
  được từ mọi máy) và đính kèm **tài liệu PDF**. Cập nhật bài: bài **đã có đóng góp** chỉ sửa
  được tiêu đề/người tạo/mô tả/tài liệu/ảnh (không đổi mục tiêu & thời hạn); bài sau sửa được
  đánh dấu **"Đã chỉnh sửa"** và xem lại lịch sử. Bài **Đầu Tư** chỉ hiển thị số vốn yêu cầu,
  nhắc ghi thông tin liên hệ vào mô tả, **không có nút đầu tư/giao dịch ví** — hai bên tự liên lạc.
- **Ví Rising Idea**: xem số dư khả dụng và **số dư đang tạm giữ** (do yêu cầu rút chờ duyệt),
  nạp số dư qua **QR ngân hàng** (chờ admin xác nhận), mỗi yêu cầu nạp có **mã `NAP...`**.
  **Rút tiền về ngân hàng** (US16): gửi yêu cầu kèm thông tin ngân hàng; số tiền được **tạm giữ**
  (trừ khỏi số dư khả dụng cho đến khi admin duyệt/từ chối). Lịch sử giao dịch hiển thị chi tiết
  cho giao dịch rút (ngân hàng, số TK, chủ TK, mã yêu cầu…).
- **Góp vốn / Quyên góp**: góp bằng số dư ví (quy trình 3 bước), trừ ví, cập nhật tiến độ, ghi lịch sử;
  danh sách người ủng hộ gộp theo tài khoản. Khi hết hạn chưa đủ vốn: **Gọi vốn** hoàn trả **95%**
  mỗi khoản (phí xử lý **5%**); **Quyên góp** hoàn trả **97%** mỗi khoản (phí **3%**).
  Bài **Đầu Tư** liên hệ trực tiếp, không qua luồng góp ví/escrow.
- **Tố cáo**: báo cáo bài vi phạm ngay trên trang chi tiết bài (chặn tố cáo trùng)
- **Chuông thông báo**: nhận thông báo khi bài được duyệt/từ chối/bị ẩn, khi có người góp…
  (đánh dấu đã đọc từng thông báo hoặc tất cả)
- **Tài nguyên / FAQ**: trang câu hỏi thường gặp tại `/tai-nguyen/faq`.

### Quản trị viên
- **Duyệt bài đăng**: danh sách chờ duyệt, xem chi tiết, phê duyệt hoặc từ chối kèm lý do;
  xử lý idempotent để tránh lỗi bấm lặp/đồng bộ chậm.
- **Duyệt nạp tiền**: đối chiếu mã `NAP...` và sao kê, duyệt để cộng ví hoặc từ chối kèm lý do.
- **Duyệt rút tiền (US24)**: xem danh sách yêu cầu rút chờ duyệt, duyệt để hoàn tất chuyển khoản
  (ghi nhận mã GD ngân hàng/ghi chú nếu có) hoặc từ chối kèm lý do (hệ thống hoàn tiền về ví người dùng).
- **Quản lý bài đăng**: ẩn/hiện bài đã duyệt, xem lịch sử duyệt, giải ngân/hoàn trả cho bài
  Gọi vốn/Quyên góp (bài Đầu tư không dùng luồng này). Với **Gọi vốn**, phí giải ngân theo quy định
  hiện hành (xem chi tiết backend); **Quyên góp** không thu phí giải ngân theo quy định hiện hành.
- **Xử lý tố cáo**: nhận tố cáo mới (chuông thông báo), xử lý hợp lệ/vô lý — hợp lệ có thể
  ẩn bài, người tố cáo và chủ bài đều nhận thông báo.
- **Quản lý người dùng**: gán vai trò, khóa/mở khóa tài khoản (**gửi email báo lý do bị khóa /
  báo khôi phục tới email đăng ký**), xem số bài bị ẩn/gỡ dưới icon avatar làm căn cứ quyết định,
  xem nhật ký quản trị (có phân trang trên giao diện). Tố cáo có thêm lý do **"Sai loại bài đăng"** (admin vẫn gõ tự do ô lý do).

> 📝 Khi backend **tắt**, frontend tự rơi về chế độ demo: dữ liệu mô phỏng trong localStorage,
> đăng nhập/phân quyền giả lập trong trình duyệt — dùng cho mục đích trình diễn giao diện.
> Khi backend **đang chạy**, mọi dữ liệu và xác thực đều là thật (JWT + MongoDB Atlas).

## 3. Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Frontend | [React 19](https://react.dev), [Vite 8](https://vite.dev), [React Router 7](https://reactrouter.com), [Tailwind CSS 4](https://tailwindcss.com), ESLint 10 |
| Backend | Python 3.11 + FastAPI, MongoDB **Atlas** (pymongo async), JWT (`PyJWT`) + argon2 |
| Email | Gmail SMTP (`smtplib`) — gửi mã khôi phục mật khẩu |
| Trợ lý AI | **Google Gemini** REST API (mô hình `gemini-3.5-flash-lite`) |
| Dữ liệu demo (BE tắt) | localStorage của trình duyệt |

## 4. Yêu cầu môi trường

- **Node.js ≥ 20.19** (khuyến nghị bản LTS mới nhất) kèm **npm** — để chạy frontend
- **Python 3.11+** — để chạy backend
- **MongoDB Atlas** — cluster cloud của nhóm (thông tin trong file `.env` của backend)
- **Gmail + App Password** — để gửi email khôi phục mật khẩu (xem `backend/Readme.md` mục 6)
- **Google Gemini API key** — lấy miễn phí tại https://aistudio.google.com/apikey
- Trình duyệt hiện đại (Chrome, Edge, Firefox…)

## 5. Chạy ứng dụng

### 1. Khởi động backend (chạy trước — để frontend có dữ liệu thật)

```bash
cd backend
python -m venv .venv            # chỉ cần chạy lần đầu
.venv\Scripts\activate          # PowerShell / CMD trên Windows
pip install -r requirements.txt # chỉ cần chạy lần đầu
uvicorn app.main:app --reload --port 8000
```

Trước lần chạy đầu: copy `backend/.env.example` thành `backend/.env` rồi điền
`MONGODB_URI` (MongoDB Atlas của nhóm), `SECRET_KEY`, `SMTP_USER/SMTP_PASSWORD`
(Gmail App Password — tùy chọn, cho tính năng quên mật khẩu) và `GEMINI_API_KEY`
(Google Gemini — tùy chọn, cho trợ lý AI Rising Bot).
Hướng dẫn đầy đủ tại [`backend/Readme.md`](backend/Readme.md) mục 6.

### 2. Khởi động frontend

```bash
cd frontend
npm install     # chỉ cần chạy lần đầu (hoặc khi đổi Dependencies)
npm run dev
```

> Frontend vẫn chạy được khi backend tắt (chế độ demo localStorage) — nhưng để trải nghiệm
> đầy đủ tính năng thật (tài khoản, ví, góp vốn, tố cáo, trợ lý AI) hãy bật backend trước.

### 3. Bắt đầu sử dụng

1. Mở trình duyệt tại địa chỉ: **http://localhost:5173**
2. Đăng nhập tại `/dang-nhap` bằng tài khoản đã tạo trong MongoDB (đăng ký tại `/dang-ky`),
   hoặc dùng tài khoản mẫu khi chạy ở chế độ demo (backend tắt):

   | Tài khoản | Mật khẩu | Vai trò | Số dư ví |
   |---|---|---|---|
   | `nhatquang` | `Demo123456` | Người dùng | 2.500.000 ₫ |
   | `demo@gmail.com` | `Demo123456` | Người dùng | 1.000.000 ₫ |
   | `admin1` | `admin123456@` | Quản trị viên | 0 ₫ |

3. Kịch bản gợi ý:
   - **Đăng ký** tài khoản mới → **Nạp số dư** vào ví → (tuỳ chọn) **Rút tiền** (yêu cầu sẽ tạm giữ đến khi admin duyệt) → **Tạo bài đăng** (chọn 1 trong 3 loại hình) → bài ở trạng thái chờ duyệt
   - Đăng nhập **quản trị viên** → `/admin/duyet-bai` → duyệt bài; xử lý **Duyệt nạp tiền** và **Duyệt rút tiền** tại menu admin tương ứng
   - Tài khoản thường → mở bài đã duyệt → **Góp vốn / Quyên góp** bằng số dư ví. Bài **Đầu Tư** xem số tiền cần đầu tư và liên hệ trực tiếp.
   - Thử **Tố cáo** bài vi phạm → admin xử lý tại `/admin/xu-ly-to-cao`
   - Bấm nút 🤖 góc phải trang chủ → hỏi **Rising Bot**: *"Làm sao để nạp/rút tiền?"*, *"Đăng dự án thế nào?"*…

## 6. Các địa chỉ trên máy cá nhân

| Địa chỉ | Mô tả |
|---|---|
| `http://localhost:5173` | Frontend (chế độ phát triển) — trang chủ |
| `http://localhost:5173/dang-ky` | Đăng ký |
| `http://localhost:5173/dang-nhap` | Đăng nhập |
| `http://localhost:5173/quen-mat-khau` | Quên mật khẩu (gửi mã qua Gmail) |
| `http://localhost:5173/doi-mat-khau` | Đổi mật khẩu |
| `http://localhost:5173/thong-tin-ca-nhan` | Thông tin cá nhân |
| `http://localhost:5173/nap-so-du` | Nạp số dư ví / gửi yêu cầu rút tiền |
| `http://localhost:5173/lich-su-so-du` | Lịch sử giao dịch ví |
| `http://localhost:5173/xem-bai-dang` | Danh sách bài đăng công khai |
| `http://localhost:5173/tai-nguyen/faq` | Tài nguyên — câu hỏi thường gặp (FAQ) |
| `http://localhost:5173/bai-dang/tao-moi` | Tạo bài đăng |
| `http://localhost:5173/bai-dang-cua-toi` | Bài đăng của tôi |
| `http://localhost:5173/bai-dang/:id` | Chi tiết bài đăng (góp vốn / quyên góp / đầu tư) |
| `http://localhost:5173/bai-dang/:id/chinh-sua` | Cập nhật bài đăng |
| `http://localhost:5173/admin/duyet-bai` | Quản trị — duyệt bài đăng |
| `http://localhost:5173/admin/duyet-nap-tien` | Quản trị — duyệt nạp tiền QR |
| `http://localhost:5173/admin/duyet-rut-tien` | Quản trị — duyệt rút tiền |
| `http://localhost:5173/admin/quan-ly-bai-dang` | Quản trị — quản lý bài (ẩn/hiện, giải ngân/hoàn trả) |
| `http://localhost:5173/admin/xu-ly-to-cao` | Quản trị — xử lý tố cáo |
| `http://localhost:5173/admin/quan-ly-nguoi-dung` | Quản trị — quản lý người dùng |
| `http://localhost:8000` | Backend — thông báo API đang chạy |
| `http://localhost:8000/health` | Backend — kiểm tra tình trạng máy chủ |
| `http://localhost:8000/docs` | Backend — tài liệu API (Swagger UI) |

## 7. Chạy frontend từ bản build

```bash
cd frontend
npm run build      # tạo bản dựng tối ưu trong thư mục dist/
npm run preview    # chạy thử bản dựng tại http://localhost:4173
```

## 8. Cấu hình dịch vụ

- **Frontend — không cần biến môi trường**: địa chỉ API mặc định `http://localhost:8000/api`
  (đổi được bằng biến `VITE_API_URL`). Khi backend tắt, frontend dùng dữ liệu demo trong
  localStorage với các khóa:
  - `rising-idea-accounts` — danh sách tài khoản (mật khẩu băm SHA-256)
  - `rising-idea-session` — phiên đăng nhập hiện tại
  - `rising-idea-user:<tên tài khoản>` — thông tin cá nhân + số dư ví của từng tài khoản
  - `rising-idea-posts` — danh sách bài đăng (tự nạp dữ liệu mẫu khi trống)
  - `rising-idea-wallet-transactions:<tên tài khoản>` — lịch sử giao dịch ví của từng tài khoản
- Muốn "reset" dữ liệu mẫu: mở DevTools (F12) → Application → Local Storage → xóa các khóa trên
- **Backend — file `backend/.env`** (copy từ `.env.example`):
  - `MONGODB_URI` — connection string **MongoDB Atlas** của nhóm; `DATABASE_NAME` — tên database
    (mặc định `crowdfunding_db`)
  - `SECRET_KEY` — khóa ký JWT; `ACCESS_TOKEN_EXPIRE_MINUTES` — thời hạn token (mặc định 60)
  - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` — Gmail App Password để gửi email
    khôi phục mật khẩu (chưa cấu hình → tính năng quên mật khẩu chạy ở chế độ demo)
  - `GEMINI_API_KEY`, `GEMINI_MODEL` — Google Gemini cho trợ lý AI Rising Bot
    (key miễn phí tại https://aistudio.google.com/apikey; mặc định `gemini-3.5-flash-lite`;
    chưa cấu hình → chatbot chạy ở chế độ demo theo từ khóa)
  - Các biến môi trường này đã bị `.gitignore` chặn — không commit giá trị thật lên git

## 9. Dừng ứng dụng

- Nhấn **Ctrl + C** trong cửa sổ terminal đang chạy `npm run dev` (hoặc `npm run preview`
  hay `uvicorn`) rồi xác nhận `Y` nếu được hỏi
- Dữ liệu demo localStorage vẫn được giữ lại cho lần chạy sau; xóa khóa theo mục 8 nếu muốn
  làm mới. Dữ liệu thật nằm trong MongoDB Atlas, không bị mất khi tắt ứng dụng
