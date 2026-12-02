import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AuthForm from "../../components/Auth/AuthForm";
import Navbar from "../../components/Navbar/Navbar";
import { tb } from "../../services/thongBaoService";
import { bamMatKhau } from "../../services/authService";
import { guiMaDangKy, xacThucDangKy } from "../../services/dangKyXacThucService";

const SLIDE_MS = 500;

export default function DangKy() {
  const navigate = useNavigate();
  const [leaving, setLeaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  // Luồng đăng ký 2 bước: bước 1 gửi mã (chưa lưu DB), bước 2 nhập mã mới tạo user
  const [dangXacThuc, setDangXacThuc] = useState(false);
  const [payload, setPayload] = useState(null);
  const [maXacNhan, setMaXacNhan] = useState("");
  const [giayGuiLai, setGiayGuiLai] = useState(0);

  useEffect(() => {
    if (giayGuiLai <= 0) return undefined;
    const id = window.setInterval(() => {
      setGiayGuiLai((g) => (g > 0 ? g - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, [giayGuiLai]);

  function goToLogin() {
    if (leaving) return;
    setLeaving(true);
    setTimeout(() => navigate("/dang-nhap"), SLIDE_MS);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (submitting) return;

    const formData = new FormData(event.currentTarget);

    // Kiểm tra thủ trước khi gửi — báo lỗi bằng modal popup (tự tắt sau
    // vài giây hoặc bấm OK), giống trang Đăng nhập, thay khung báo lỗi
    // mặc định của trình duyệt.
    const raw = (name) => String(formData.get(name) || "");
    const coDauCachThua = (name) => raw(name) !== raw(name).trim();

    const hoTen = raw("name").trim();
    const tenTk = raw("username").trim();
    const email = raw("email").trim();
    const namSinh = raw("nam_sinh").trim();
    const dienThoai = raw("dien_thoai").trim();
    const password = raw("password");
    const xacNhanMatKhau = raw("confirmPassword");

    // Báo lỗi nếu người dùng nhập thừa dấu cách ở đầu/cuối ô (trim tự cắt
    // khiến họ không biết mình gõ sai) — riêng mật khẩu giữ nguyên.
    if (
      ["name", "username", "email", "dien_thoai"].some(coDauCachThua)
    ) {
      tb.loiModal(
        "Thông tin có chứa dấu cách thừa ở đầu hoặc cuối. Vui lòng kiểm tra lại!"
      );
      return;
    }

    if (!hoTen) {
      tb.loiModal("Bạn chưa nhập họ và tên!");
      return;
    }

    if (!tenTk) {
      tb.loiModal("Bạn chưa nhập tên đăng nhập!");
      return;
    }

    // Tên đăng nhập: 5-25 ký tự, không dấu, không khoảng trống
    if (tenTk.length < 5 || tenTk.length > 25) {
      tb.loiModal("Tên đăng nhập phải từ 5 đến 25 ký tự!");
      return;
    }
    // Chỉ cấm khoảng trống và dấu tiếng Việt — mọi ký tự đặc biệt khác
    // (@, #, -, !...) đều được phép.
    if (/\s/.test(tenTk) || /[À-ỹà-ỹđĐ]/.test(tenTk)) {
      tb.loiModal("Tên đăng nhập không được chứa dấu cách hoặc dấu tiếng Việt!");
      return;
    }

    if (!email) {
      tb.loiModal("Bạn chưa nhập email!");
      return;
    }

    if (!/^\S+@\S+\.\S+$/.test(email)) {
      tb.loiModal("Email chưa đúng định dạng (ví dụ: ten@gmail.com)!");
      return;
    }

    if (!namSinh) {
      tb.loiModal("Bạn chưa chọn ngày sinh!");
      return;
    }

    if (!/^[0-9]{10,11}$/.test(dienThoai)) {
      tb.loiModal("Số điện thoại phải gồm 10 hoặc 11 chữ số!");
      return;
    }

    // Mật khẩu: 8-25 ký tự, không dấu, không khoảng trống
    if (password.length < 8 || password.length > 25) {
      tb.loiModal("Mật khẩu phải từ 8 đến 25 ký tự!");
      return;
    }
    if (/\s/.test(password) || /[À-ỹà-ỹđĐ]/.test(password)) {
      tb.loiModal("Mật khẩu không được chứa dấu cách hoặc dấu tiếng Việt!");
      return;
    }

    if (password !== xacNhanMatKhau) {
      tb.loiModal("Mật khẩu xác nhận không khớp!");
      return;
    }

    setSubmitting(true);

    try {
      // Băm mật khẩu ở FE — BE chỉ nhận hash trong payload tạm, không lưu
      // plaintext và KHÔNG tạo tài khoản cho tới khi xác thực mã thành công.
      const matKhauHash = await bamMatKhau(password);
      const duLieu = {
        ho_ten: hoTen,
        ten_tk: tenTk,
        email,
        nam_sinh: namSinh,
        gioi_tinh: String(formData.get("gioi_tinh") || ""),
        dien_thoai: dienThoai,
        mat_khau_hash: matKhauHash,
      };

      const result = await guiMaDangKy(duLieu);

      setPayload(duLieu);
      setDangXacThuc(true);
      setMaXacNhan("");
      setGiayGuiLai(60);
      tb.thanhCong(
        result.da_gui_email
          ? `Mã xác thực đã gửi tới ${result.email} (hiệu lực ${result.thoi_han_phut || 1} phút).`
          : `Chưa cấu hình email — mã demo: ${result.ma_xac_thuc} (hiệu lực ${result.thoi_han_phut || 1} phút).`
      );
    } catch (error) {
      tb.loiModal(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  // Bước 2: nhập mã đúng -> BE mới insert tài khoản vào database
  async function handleXacThuc(event) {
    event.preventDefault();
    if (!payload) return;
    if (!maXacNhan.trim()) {
      tb.loiModal("Vui lòng nhập mã xác thực!");
      return;
    }

    setSubmitting(true);
    try {
      await xacThucDangKy(payload.email, maXacNhan.trim());
      setPayload(null);
      navigate("/dang-nhap", {
        state: {
          thongBao: "Đăng ký thành công! Vui lòng đăng nhập bằng tài khoản mới.",
        },
      });
    } catch (error) {
      tb.loiModal(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function guiLaiMa() {
    if (!payload || giayGuiLai > 0 || submitting) return;
    setSubmitting(true);
    try {
      const result = await guiMaDangKy(payload);
      setMaXacNhan("");
      setGiayGuiLai(60);
      tb.thanhCong(
        result.da_gui_email
          ? `Mã mới đã gửi tới ${result.email}.`
          : `Mã demo mới: ${result.ma_xac_thuc}.`
      );
    } catch (error) {
      tb.loiModal(error.message);
      if (error.statusCode === 429) setGiayGuiLai(60);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <Navbar />

      {/* Dải màu thương hiệu mảnh dưới navbar thay cho Hero để trang gọn, tập trung vào form */}
      <div
        className="h-1.5 bg-gradient-to-r from-violet-500 via-rose-400 to-amber-400"
        aria-hidden="true"
      />

      <main className="flex flex-1 items-center justify-center p-4 sm:p-8">
        <div className="relative min-h-135 w-full max-w-4xl overflow-hidden rounded-3xl bg-white shadow-2xl shadow-amber-200/40 ring-1 ring-gray-100 sm:flex">

          {/* Panel chào mừng (bên trái): nền tối + glow amber, sang trái khi chuyển */}
          <section
            className={`relative z-10 hidden w-1/2 flex-col items-center justify-center overflow-hidden bg-slate-950 px-8 text-center text-white transition-transform duration-500 ease-in-out sm:flex ${
              leaving ? "translate-x-full" : "translate-x-0"
            }`}
          >
            {/* Khối sáng màu trang trí khớp glow trang chủ */}
            <div
              className="pointer-events-none absolute -left-20 top-0 h-64 w-64 rounded-full bg-amber-400/25 blur-3xl"
              aria-hidden="true"
            />
            <div
              className="pointer-events-none absolute -right-20 bottom-0 h-72 w-72 rounded-full bg-violet-600/25 blur-3xl"
              aria-hidden="true"
            />

            <div className="relative">
              <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-400 text-3xl font-extrabold text-gray-900 shadow-lg shadow-amber-500/30">
                RI
              </div>

              <h2 className="font-inknut text-3xl font-extrabold">
                Xin chào!
              </h2>

              <p className="mx-auto mt-4 max-w-xs text-sm leading-6 text-slate-300">
                Tạo tài khoản để đăng bài, gọi vốn và đồng hành cùng cộng đồng
                Rising Idea.
              </p>

              <button
                type="button"
                onClick={goToLogin}
                className="mt-8 rounded-full bg-amber-400 px-8 py-3 font-extrabold text-gray-900 shadow-md transition hover:scale-105 hover:bg-amber-300"
              >
                Đã có tài khoản — Đăng nhập
              </button>
            </div>
          </section>

          {/* Form đăng ký (bên phải) */}
          <section
            className={`flex w-full items-center justify-center p-7 pb-14 transition-all duration-500 ease-in-out sm:w-1/2 sm:p-10 ${
              leaving ? "opacity-0 sm:-translate-x-full" : "opacity-100 sm:translate-x-0"
            }`}
          >
            <AuthForm
              type="register"
              onSubmit={handleSubmit}
              disabled={submitting}
              kiemTraHTML={false}
            />
          </section>

          {/* Nút chuyển đổi trên mobile */}
          <div className="absolute bottom-3 left-0 z-20 flex w-full justify-center sm:hidden">
            <button
              type="button"
              onClick={goToLogin}
              className="rounded-full px-4 py-2 text-sm font-semibold text-amber-600 hover:bg-amber-50"
            >
              Đã có tài khoản? Đăng nhập
            </button>
          </div>
        </div>
      </main>

      {/* Modal xác thực email — hiện sau khi bấm Đăng ký, thay cho panel Nhập mã */}
      {dangXacThuc && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget && !submitting) {
              setDangXacThuc(false);
              setPayload(null);
              setMaXacNhan("");
            }
          }}
        >
          <form
            role="dialog"
            aria-modal="true"
            aria-label="Xác thực email đăng ký"
            onSubmit={handleXacThuc}
            className="w-full max-w-md rounded-3xl bg-white p-7 shadow-2xl sm:p-8"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-widest text-amber-600">
                  Bước cuối — xác thực email
                </p>
                <h2 className="mt-1 font-inknut text-2xl font-extrabold text-gray-900">
                  Nhập mã xác thực
                </h2>
              </div>
              <button
                type="button"
                onClick={() => {
                  setDangXacThuc(false);
                  setPayload(null);
                  setMaXacNhan("");
                }}
                aria-label="Đóng"
                className="rounded-lg p-2 text-gray-500 transition hover:bg-gray-100 hover:text-gray-800"
              >
                ✕
              </button>
            </div>

            <p className="mt-3 text-sm leading-6 text-gray-500">
              Mã đã được gửi tới <b className="text-gray-800">{payload?.email}</b>.
              Nhập mã để hoàn tất — tài khoản sẽ được tạo sau khi mã đúng.
            </p>

            <label className="mt-5 block">
              <span className="mb-1.5 block text-sm font-semibold text-gray-700">
                Mã xác thực
              </span>
              <input
                type="text"
                value={maXacNhan}
                onChange={(e) => setMaXacNhan(e.target.value)}
                placeholder="Nhập mã xác nhận"
                className="w-full rounded-xl border border-gray-200 bg-slate-50 px-4 py-2.5 text-sm outline-none transition focus:border-amber-400 focus:bg-white"
              />
            </label>

            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="text-[11px] text-gray-500">
                Mã có hiệu lực 1 phút.
              </span>
              <button
                type="button"
                onClick={guiLaiMa}
                disabled={giayGuiLai > 0 || submitting}
                className="text-xs font-bold text-amber-700 transition hover:text-amber-900 disabled:cursor-not-allowed disabled:text-gray-400"
              >
                {giayGuiLai > 0
                  ? `Gửi lại sau ${giayGuiLai}s`
                  : "Gửi lại mã"}
              </button>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => {
                  setDangXacThuc(false);
                  setPayload(null);
                  setMaXacNhan("");
                }}
                className="rounded-xl border border-gray-200 px-5 py-2.5 text-sm font-semibold text-gray-600 transition hover:border-amber-400"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="rounded-xl bg-amber-400 px-6 py-2.5 text-sm font-extrabold text-gray-900 shadow-md transition hover:bg-amber-300 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? "Đang xử lý..." : "Xác nhận & tạo tài khoản"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
