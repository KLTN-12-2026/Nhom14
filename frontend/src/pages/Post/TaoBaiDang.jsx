
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Navbar from '../../components/Navbar/Navbar';
import PostForm from '../../components/Post/PostForm';
import { taoBaiDang } from '../../services/postService';
import { tb } from '../../services/thongBaoService';
import { themThongBao } from '../../services/chuongService';
import { uploadTaiLieu } from '../../services/taiLieuService';

export default function TaoBaiDang() {
  const navigate = useNavigate();
  const [dangGui, setDangGui] = useState(false);

  async function handleCreate(formData) {
    if (dangGui) return;

    const { tepTaiLieu, ...duLieuBai } = formData;
    setDangGui(true);

    try {
      const { tu_be, baiDang } = await taoBaiDang(duLieuBai); // BE-first, BE tắt tự lưu cục bộ

      // Tài liệu đính kèm: upload lên BE sau khi bài đã có id thật.
      // Bài lưu cục bộ (BE tắt) thì giữ lại file trong trình duyệt.
      // tu_be = true nghĩa là bài ĐÃ lưu vào BE (xem postService)
      if (tepTaiLieu && baiDang?.id && tu_be) {
        try {
          await uploadTaiLieu(baiDang.id, tepTaiLieu);
        } catch (loiUpload) {
          tb.loi(`Đã tạo bài nhưng upload tài liệu thất bại: ${loiUpload.message}`);
        }
      }

      tb.thanhCong(
        tu_be
          ? 'Tạo bài đăng thành công! Bài đang chờ quản trị viên duyệt.'
          : 'Tạo bài đăng thành công (lưu tạm trên trình duyệt)! Bài đang chờ duyệt.'
      );

      // Chuông thông báo: nhắc «đang chờ duyệt» để người dùng không quên bài
      themThongBao({
        loai_thong_bao: 'Ket_Qua_Duyet',
        tieu_de: `Bài "${baiDang?.title || formData.title}" đang chờ duyệt`,
        noi_dung:
          'Quản trị viên sẽ kiểm tra nội dung trước khi công khai. Khi được duyệt, bài sẽ hiển thị trên danh mục dự án.',
        loai_doi_tuong: baiDang?.id ? `bai_dang:${baiDang.id}` : null,
      });

      navigate('/bai-dang-cua-toi');
    } catch (error) {
      tb.loi(error.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <div className="season-page min-h-screen">
      <Navbar />
      <div className="season-accent-bar" aria-hidden="true" />

      <main className="mx-auto max-w-5xl px-4 py-8 md:px-6">
        <div className="mb-6 text-sm text-gray-500">
          <Link to="/" className="season-link-hover">
            Trang chủ
          </Link>
          {' / '}
          <span className="text-gray-800">Tạo bài đăng</span>
        </div>

        <section className="season-card overflow-hidden rounded-2xl">
          <div className="season-card-header px-6 py-6 md:px-8">
            <p className="season-chip mb-2 inline-block rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wider">
              Rising Idea
            </p>
            <h1 className="text-2xl font-bold text-gray-900 md:text-3xl">
              Tạo bài đăng dự án
            </h1>
            <p className="mt-2 text-sm leading-6 text-gray-600">
              Chia sẻ ý tưởng của bạn và giới thiệu mục tiêu gây quỹ với cộng đồng.
            </p>
          </div>

          <div className="p-6 md:p-8">
            <p className="mb-6 text-sm text-gray-500">
              Các trường có dấu <span className="text-red-500">*</span> là bắt buộc.
            </p>
            <PostForm
              onSubmit={handleCreate}
              submitLabel="Tạo bài đăng"
            />
          </div>
        </section>
      </main>
    </div>
  );
}
