// Trang FAQ DUY NHẤT: người dùng xem/tìm/lọc/mở rộng; admin có thêm thanh
// công cụ tạo/sửa/ẩn/xóa ngay trên cùng trang (không cần trang quản lý riêng).
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';

import FooterTrangChu from '../../components/Home/FooterTrangChu';
import Button from '../../components/Button/Button';
import { isAdmin } from '../../services/authService';
import { tb } from '../../services/thongBaoService';
import {
  layDanhSachFaq, layTatCaFaqAdmin, taoFaq, capNhatFaq,
  doiTrangThaiFaq, xoaFaq, DANH_MUC_FAQ,
} from '../../services/faqService';
import { LOI_KHONG_KET_NOI } from '../../services/apiClient';

const CAU_HOI_MAU = [
  {
    cau_hoi: 'Rising Idea là nền tảng gì?',
    cau_tra_loi: 'Rising Idea là nền tảng gọi vốn cộng đồng tích hợp trợ lý AI. Tại đây bạn có thể tạo dự án gọi vốn, quyên góp hoặc kêu gọi đầu tư, kết nối trực tiếp với cộng đồng ủng hộ. Mọi bài đăng đều được quản trị viên kiểm duyệt trước khi công khai; tiến độ gây quỹ và lịch sử giao dịch được hiển thị minh bạch.',
    danh_muc: 'Khác',
  },
  {
    cau_hoi: 'Làm thế nào để tạo một bài đăng gọi vốn?',
    cau_tra_loi: 'Sau khi đăng nhập, chọn "Tạo bài đăng" trên thanh điều hướng hoặc trong mục quản lý bài đăng của tôi. Điền đầy đủ thông tin dự án, mục tiêu, thời hạn và ảnh bìa; có thể đính kèm thêm tài liệu PDF và nhiều ảnh. Sau khi gửi, bài sẽ ở trạng thái chờ duyệt và chỉ được công khai khi quản trị viên phê duyệt.',
    danh_muc: 'Bài đăng',
  },
  {
    cau_hoi: 'Tôi có thể ủng hộ dự án bằng những cách nào?',
    cau_tra_loi: 'Bạn có thể góp vốn, quyên góp hoặc đăng ký đầu tư tùy theo loại dự án. Đối với Gọi vốn và Quyên góp, tiền được trừ từ ví số dư và chuyển vào ví dự án để giữ chờ xử lý. Bài Đầu Tư thì không đi qua ví — thông tin liên hệ được ghi trong mô tả để hai bên tự trao đổi. Khi dự án kết thúc, quản trị viên sẽ giải ngân cho người gọi vốn hoặc hoàn trả cho người ủng hộ.',
    danh_muc: 'Ví & nạp tiền',
  },
  {
    cau_hoi: 'Nạp tiền vào ví để làm gì và nạp bằng cách nào?',
    cau_tra_loi: 'Số dư ví dùng để ủng hộ các dự án trên hệ thống. Vào "Ví của tôi" → "Nạp tiền", chọn mức nạp hoặc nhập số tiền, sau đó quét mã QR ngân hàng và chuyển khoản đúng nội dung mã giao dịch NAP... được hiển thị. Yêu cầu nạp sẽ ở trạng thái chờ xác nhận; tiền chỉ được cộng vào ví sau khi quản trị viên đối chiếu sao kê và phê duyệt.',
    danh_muc: 'Ví & nạp tiền',
  },
  {
    cau_hoi: 'Trợ lý AI Rising Bot hỗ trợ những gì?',
    cau_tra_loi: 'Rising Bot trả lời các câu hỏi về cách sử dụng nền tảng và có thể đánh giá một dự án cụ thể. Từ trang chi tiết bài đăng, bấm "Hỏi AI đánh giá dự án này" để bot tự mở và phân tích dự án bạn đang xem — kể cả khi bạn gửi kèm ảnh. Hội thoại được lưu theo từng phiên và bot có thể dùng lại ngữ cảnh dự án trong lượt hỏi tiếp theo.',
    danh_muc: 'Trợ lý AI',
  },
  {
    cau_hoi: 'Dự án hết hạn mà không đạt mục tiêu thì sao?',
    cau_tra_loi: 'Khi hết hạn mà chưa đủ vốn, quản trị viên sẽ thực hiện hoàn trả tiền cho từng người ủng hộ. Phí xử lý được trừ theo loại bài: 5% cho Gọi vốn và 3% cho Quyên góp; phần còn lại được chuyển về ví người góp. Trang dự án lúc đó sẽ hiển thị trạng thái "đã kết thúc" và không nhận ủng hộ thêm.',
    danh_muc: 'Bài đăng',
  },
  {
    cau_hoi: 'Tôi quên mật khẩu thì phải làm sao?',
    cau_tra_loi: 'Tại trang Đăng nhập, bấm "Quên mật khẩu?" rồi nhập email đã dùng để đăng ký. Hệ thống gửi mã xác thực 6 số qua Gmail, có hiệu lực trong 1 phút và chỉ dùng được một lần; nếu chưa nhận được, bạn có thể bấm "Gửi lại mã" sau 60 giây. Nhập đúng mã, đặt mật khẩu mới (8–25 ký tự) rồi đăng nhập lại. Bạn cũng có thể bấm "← Quay lại đăng nhập" để trở về.',
    danh_muc: 'Tài khoản',
  },
];

const formRong = { cau_hoi: '', cau_tra_loi: '', danh_muc: '' };

const FAQ = () => {
  const [danhSach, setDanhSach] = useState(CAU_HOI_MAU);
  const [tuKhoa, setTuKhoa] = useState('');
  const [danhMuc, setDanhMuc] = useState('');
  const [moId, setMoId] = useState(null);

  // Phần admin (chỉ render khi isAdmin())
  const [form, setForm] = useState(formRong);
  const [dangSua, setDangSua] = useState(null);
  const [dangLuu, setDangLuu] = useState(false);
  const laAdmin = isAdmin();

  // Tải danh sách: admin thấy cả FAQ ẩn, user thường chỉ thấy Hien_thi.
  const taiDanhSach = useCallback(async () => {
    try {
      const ds = laAdmin
        ? await layTatCaFaqAdmin()
        : await layDanhSachFaq();
      if (Array.isArray(ds)) setDanhSach(ds);
    } catch (error) {
      // BE tắt -> giữ câu mẫu; lỗi nghiệp vụ thật thì không ghi đè dữ liệu
      if (error.message === LOI_KHONG_KET_NOI) setDanhSach(CAU_HOI_MAU);
    }
  }, [laAdmin]);

  useEffect(() => {
    let conGan = true;
    const goi = laAdmin ? layTatCaFaqAdmin() : layDanhSachFaq();
    goi
      .then((ds) => { if (conGan && Array.isArray(ds)) setDanhSach(ds); })
      .catch((error) => {
        if (conGan && error.message === LOI_KHONG_KET_NOI) setDanhSach(CAU_HOI_MAU);
      });
    return () => { conGan = false; };
  }, [laAdmin]);

  const danhMucCo = useMemo(() => {
    const tap = new Set(danhSach.map((x) => x.danh_muc).filter(Boolean));
    return DANH_MUC_FAQ.filter((m) => tap.has(m));
  }, [danhSach]);

  const loc = useMemo(() => {
    const kw = tuKhoa.trim().toLowerCase();
    return danhSach.filter((x) => {
      const hopTuKhoa = !kw || `${x.cau_hoi} ${x.cau_tra_loi}`.toLowerCase().includes(kw);
      const hopDanhMuc = !danhMuc || x.danh_muc === danhMuc;
      return hopTuKhoa && hopDanhMuc;
    });
  }, [danhSach, tuKhoa, danhMuc]);

  async function luu(event) {
    event.preventDefault();
    if (!form.cau_hoi.trim() || !form.cau_tra_loi.trim()) {
      tb.loiModal('Câu hỏi và câu trả lời không được để trống!');
      return;
    }
    setDangLuu(true);
    try {
      if (dangSua) await capNhatFaq(dangSua, form);
      else await taoFaq(form);
      tb.thanhCong(dangSua ? 'Cập nhật FAQ thành công!' : 'Tạo FAQ thành công!');
      setForm(formRong);
      setDangSua(null);
      await taiDanhSach();
    } catch (e) {
      tb.loi(e.message);
    } finally {
      setDangLuu(false);
    }
  }

  async function doiTrangThai(item) {
    const moi = item.trang_thai === 'Hien_thi' ? 'An' : 'Hien_thi';
    try {
      await doiTrangThaiFaq(item.id, moi);
      tb.thanhCong(moi === 'An' ? 'Đã ẩn FAQ.' : 'Đã hiện FAQ.');
      await taiDanhSach();
    } catch (e) { tb.loi(e.message); }
  }

  async function xoa(item) {
    const dongY = await tb.xacNhan({
      tieuDe: 'Xóa FAQ?',
      noiDung: `FAQ "${item.cau_hoi}" sẽ bị ẩn (xóa mềm) và không hiển thị cho người dùng.`,
      nhanXacNhan: 'Xóa FAQ',
    });
    if (!dongY) return;
    try {
      await xoaFaq(item.id);
      tb.thanhCong('Đã xóa (ẩn) FAQ.');
      await taiDanhSach();
    } catch (e) { tb.loi(e.message); }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="border-b border-teal-700 bg-teal-500 py-8 text-center shadow-sm">
        <h1 className="font-inknut text-3xl font-extrabold tracking-wide text-white sm:text-4xl">FAQ</h1>
        <p className="mt-2 text-sm text-teal-50">Câu hỏi thường gặp về Rising Idea</p>
        <Link to="/" className="mt-4 inline-block text-xs font-semibold text-white/90 hover:underline">← Trang chủ</Link>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-10 sm:px-6">
        {/* Tìm kiếm + lọc danh mục */}
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={tuKhoa}
            onChange={(e) => setTuKhoa(e.target.value)}
            placeholder="Tìm kiếm câu hỏi..."
            className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-teal-400"
          />
          <select
            value={danhMuc}
            onChange={(e) => setDanhMuc(e.target.value)}
            className="rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-teal-400"
          >
            <option value="">Tất cả danh mục</option>
            {danhMucCo.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>

        <p className="mt-3 text-xs text-gray-500">{loc.length} câu hỏi</p>

        <div className="mt-4 divide-y divide-slate-300">
          {loc.map((muc, viTri) => {
            const id = muc.id || `mau-${viTri}`;
            const mo = moId === id;
            return (
              <section key={id} className="py-4">
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setMoId(mo ? null : id)}
                    aria-expanded={mo}
                    className="flex flex-1 items-center justify-between gap-3 rounded-full bg-teal-100 px-5 py-3 text-left transition hover:bg-teal-200"
                  >
                    <span className="text-sm font-bold text-teal-900">{muc.cau_hoi}</span>
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-teal-600 text-xs font-bold text-teal-700" aria-hidden="true">
                      {mo ? '−' : '+'}
                    </span>
                  </button>
                  {/* Chỉ admin thấy trạng thái + nút quản lý */}
                  {laAdmin && (
                    <div className="flex shrink-0 items-center gap-1.5">
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${muc.trang_thai === 'An' ? 'bg-slate-200 text-slate-600' : 'bg-emerald-100 text-emerald-700'}`}>
                        {muc.trang_thai === 'An' ? 'Ẩn' : 'Hiện'}
                      </span>
                      <button type="button" onClick={() => { setDangSua(id); setForm({ cau_hoi: muc.cau_hoi, cau_tra_loi: muc.cau_tra_loi, danh_muc: muc.danh_muc || '' }); }} className="rounded-lg px-2 py-1 text-xs font-bold text-amber-700 hover:bg-amber-50">Sửa</button>
                      <button type="button" onClick={() => doiTrangThai(muc)} className="rounded-lg px-2 py-1 text-xs font-bold text-slate-600 hover:bg-slate-100">{muc.trang_thai === 'An' ? 'Hiện' : 'Ẩn'}</button>
                      <button type="button" onClick={() => xoa(muc)} className="rounded-lg px-2 py-1 text-xs font-bold text-rose-600 hover:bg-rose-50">Xóa</button>
                    </div>
                  )}
                </div>
                {mo && (
                  <p className="mt-3 px-2 whitespace-pre-line text-sm leading-7 text-slate-700">
                    {muc.cau_tra_loi}
                  </p>
                )}
              </section>
            );
          })}
          {!loc.length && <p className="py-10 text-center text-sm text-gray-500">Không tìm thấy câu hỏi phù hợp.</p>}
        </div>

        {/* Form tạo/sửa — CHỈ admin */}
        {laAdmin && (
          <form onSubmit={luu} className="mt-8 rounded-2xl border border-violet-200 bg-violet-50/60 p-5">
            <h2 className="mb-3 text-base font-extrabold text-gray-900">
              {dangSua ? 'Chỉnh sửa FAQ' : 'Thêm FAQ mới'} <span className="text-xs font-semibold text-violet-600">(chỉ Admin)</span>
            </h2>
            <div className="space-y-3">
              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-gray-700">Câu hỏi</span>
                <input value={form.cau_hoi} onChange={(e) => setForm({ ...form, cau_hoi: e.target.value })}
                  placeholder="Nhập câu hỏi" className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-teal-400" />
              </label>
              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-gray-700">Câu trả lời</span>
                <textarea rows="3" value={form.cau_tra_loi} onChange={(e) => setForm({ ...form, cau_tra_loi: e.target.value })}
                  placeholder="Nhập câu trả lời" className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-teal-400" />
              </label>
              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-gray-700">Danh mục (không bắt buộc)</span>
                <select value={form.danh_muc} onChange={(e) => setForm({ ...form, danh_muc: e.target.value })}
                  className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm outline-none focus:border-teal-400">
                  <option value="">— Không chọn —</option>
                  {DANH_MUC_FAQ.map((m) => <option key={m} value={m}>{m}</option>)}
                </select>
              </label>
            </div>
            <div className="mt-4 flex gap-3">
              <Button type="submit" disabled={dangLuu}>{dangLuu ? 'Đang lưu...' : dangSua ? 'Cập nhật' : 'Thêm FAQ'}</Button>
              {dangSua && <Button type="button" variant="outline" onClick={() => { setDangSua(null); setForm(formRong); }}>Hủy</Button>}
            </div>
          </form>
        )}
      </main>

      <FooterTrangChu />
    </div>
  );
};

export default FAQ;
