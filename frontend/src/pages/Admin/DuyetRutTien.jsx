import { useCallback, useEffect, useMemo, useState } from 'react';
import Button from '../../components/Button/Button';
import KhungQuanTri from '../../components/Admin/KhungQuanTri';
import PhanTrang from '../../components/Common/PhanTrang';
import { tb } from '../../services/thongBaoService';
import {
  layYeuCauRutTien,
  duyetRutTien,
  tuChoiRutTien,
} from '../../services/rutTienAdminService';

const VND = new Intl.NumberFormat('vi-VN', {
  style: 'currency',
  currency: 'VND',
  maximumFractionDigits: 0,
});

const TRANG_THAI = {
  Cho_Xu_Ly: { nhan: 'Chờ duyệt', style: 'bg-amber-100 text-amber-800' },
  Thanh_cong: { nhan: 'Đã duyệt', style: 'bg-emerald-100 text-emerald-800' },
  That_bai: { nhan: 'Từ chối', style: 'bg-rose-100 text-rose-800' },
};

const ngay = (gia_tri) =>
  gia_tri ? new Date(gia_tri).toLocaleString('vi-VN') : '—';

const SO_DONG_MOI_TRANG = 10;

export default function DuyetRutTien() {
  const [danh_sach, setDanhSach] = useState(null);
  const [loi, setLoi] = useState('');
  const [bo_loc, setBoLoc] = useState('Cho_Xu_Ly');
  const [trang, setTrang] = useState(1);

  const [dang_duyet, setDangDuyet] = useState(null);
  const [dang_tu_choi, setDangTuChoi] = useState(null);
  const [ghi_chu, setGhiChu] = useState('');
  const [ma_nh, setMaNh] = useState('');
  const [ly_do, setLyDo] = useState('');
  const [dang_gui, setDangGui] = useState(false);

  const tai = useCallback(async () => {
    try {
      const ket_qua = await layYeuCauRutTien();
      if (ket_qua === null) {
        setDanhSach([]);
        setLoi('Không kết nối được hệ thống BE. Khởi động backend rồi bấm Làm mới.');
        return;
      }
      setDanhSach(ket_qua);
      setLoi('');
    } catch (error) {
      setDanhSach([]);
      setLoi(error.message);
    }
  }, []);

  useEffect(() => {
    let con_hieu_luc = true;
    (async () => {
      try {
        const ket_qua = await layYeuCauRutTien();
        if (!con_hieu_luc) return;
        if (ket_qua === null) {
          setDanhSach([]);
          setLoi('Không kết nối được hệ thống BE.');
          return;
        }
        setDanhSach(ket_qua);
        setLoi('');
      } catch (error) {
        if (!con_hieu_luc) return;
        setDanhSach([]);
        setLoi(error.message);
      }
    })();
    return () => { con_hieu_luc = false; };
  }, []);

  const so_dem = useMemo(() => {
    const ds = danh_sach || [];
    return {
      all: ds.length,
      Cho_Xu_Ly: ds.filter((d) => d.trang_thai === 'Cho_Xu_Ly').length,
      Thanh_cong: ds.filter((d) => d.trang_thai === 'Thanh_cong').length,
      That_bai: ds.filter((d) => d.trang_thai === 'That_bai').length,
    };
  }, [danh_sach]);

  const hien_thi = useMemo(() => {
    const ds = danh_sach || [];
    if (bo_loc === 'all') return ds;
    return ds.filter((d) => d.trang_thai === bo_loc);
  }, [danh_sach, bo_loc]);

  const soTrang = Math.max(1, Math.ceil(hien_thi.length / SO_DONG_MOI_TRANG));
  const trangChot = Math.min(trang, soTrang);
  const hien_thi_trang = hien_thi.slice((trangChot - 1) * SO_DONG_MOI_TRANG, trangChot * SO_DONG_MOI_TRANG);

  async function xacNhanDuyet() {
    if (!dang_duyet || dang_gui) return;
    setDangGui(true);
    try {
      await duyetRutTien(dang_duyet.id, ghi_chu, ma_nh);
      tb.thanhCong(`Đã duyệt rút ${VND.format(dang_duyet.so_tien)} cho @${dang_duyet.ten_tk || 'người dùng'}.`);
      setDangDuyet(null);
      setGhiChu('');
      setMaNh('');
      await tai();
    } catch (error) {
      tb.loi(error.message);
    } finally {
      setDangGui(false);
    }
  }

  async function xacNhanTuChoi() {
    if (!dang_tu_choi || dang_gui) return;
    if (!ly_do.trim()) {
      tb.loi('Vui lòng nhập lý do từ chối.');
      return;
    }
    setDangGui(true);
    try {
      await tuChoiRutTien(dang_tu_choi.id, ly_do);
      tb.thanhCong('Đã từ chối yêu cầu rút tiền.');
      setDangTuChoi(null);
      setLyDo('');
      await tai();
    } catch (error) {
      tb.loi(error.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <KhungQuanTri tieuDe="Duyệt rút tiền" moTa="Kiểm tra thông tin ngân hàng, chuyển khoản thực tế rồi duyệt hoặc từ chối (từ chối sẽ hoàn tiền về ví).">
      <div className="mb-7 grid gap-4 sm:grid-cols-4">
        {[
          ['Tất cả', 'all'],
          [TRANG_THAI.Cho_Xu_Ly.nhan, 'Cho_Xu_Ly'],
          [TRANG_THAI.Thanh_cong.nhan, 'Thanh_cong'],
          [TRANG_THAI.That_bai.nhan, 'That_bai'],
        ].map(([nhan, gia_tri]) => (
          <button
            type="button"
            key={gia_tri}
            onClick={() => { setBoLoc(gia_tri); setTrang(1); }}
            className={`rounded-2xl border bg-white p-5 text-left shadow-sm transition ${bo_loc === gia_tri ? 'border-gray-900 ring-2 ring-amber-300' : 'border-gray-200 hover:-translate-y-0.5 hover:shadow-md'}`}
          >
            <span className="inline-block rounded-full bg-gray-100 px-2.5 py-0.5 text-[11px] font-bold text-gray-600">{nhan}</span>
            <p className="mt-2 font-so text-3xl font-extrabold text-gray-900">{so_dem[gia_tri] ?? 0}</p>
          </button>
        ))}
      </div>

      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-slate-500">Chuyển khoản đúng thông tin ngân hàng, sau đó duyệt và ghi mã GD ngân hàng (nếu có).</p>
        <Button variant="outline" onClick={tai}>🔄 Làm mới</Button>
      </div>

      {loi && <p className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-700">{loi}</p>}

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full min-w-[1000px] text-left text-sm">
          <thead className="bg-slate-100 text-slate-600">
            <tr>
              <th className="p-4">Người yêu cầu</th>
              <th className="p-4">Số tiền</th>
              <th className="p-4">Ngân hàng</th>
              <th className="p-4">STK / Chủ TK</th>
              <th className="p-4">Thời gian</th>
              <th className="p-4">Trạng thái</th>
              <th className="p-4">Thao tác</th>
            </tr>
          </thead>
          <tbody>
            {hien_thi_trang.map((dong) => {
              const trang_thai = TRANG_THAI[dong.trang_thai] || { nhan: dong.trang_thai, style: 'bg-slate-100 text-slate-700' };
              return (
                <tr key={dong.id} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="p-4">
                    <p className="font-semibold">{dong.ho_ten || dong.ten_tk || '—'}</p>
                    <p className="text-xs text-slate-500">@{dong.ten_tk || '—'}{dong.email ? ` · ${dong.email}` : ''}</p>
                  </td>
                  <td className="p-4 font-bold text-gray-900">{VND.format(dong.so_tien)}</td>
                  <td className="p-4">{dong.ten_ngan_hang || '—'}</td>
                  <td className="p-4">
                    <p>{dong.so_tai_khoan || '—'}</p>
                    <p className="text-xs text-slate-500">{dong.ten_chu_tai_khoan || '—'}</p>
                  </td>
                  <td className="p-4 whitespace-nowrap text-slate-500">{ngay(dong.ngay_tao)}</td>
                  <td className="p-4">
                    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${trang_thai.style}`}>{trang_thai.nhan}</span>
                    {dong.ly_do_tu_choi && <p className="mt-1 max-w-[220px] text-xs text-rose-600">Lý do: {dong.ly_do_tu_choi}</p>}
                  </td>
                  <td className="p-4">
                    {dong.trang_thai === 'Cho_Xu_Ly' ? (
                      <div className="flex flex-wrap gap-2">
                        <Button size="sm" onClick={() => { setGhiChu(''); setMaNh(''); setDangDuyet(dong); }}>✅ Duyệt</Button>
                        <Button size="sm" variant="danger" onClick={() => { setLyDo(''); setDangTuChoi(dong); }}>🚫 Từ chối</Button>
                      </div>
                    ) : (
                      <span className="text-xs text-slate-400">{dong.ngay_duyet ? `Xử lý ${ngay(dong.ngay_duyet)}` : 'Đã xử lý'}</span>
                    )}
                  </td>
                </tr>
              );
            })}
            {!hien_thi_trang.length && (
              <tr><td colSpan="7" className="px-6 py-14 text-center text-slate-500">{danh_sach === null ? 'Đang tải...' : 'Không có yêu cầu.'}</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <PhanTrang trang={trangChot} soTrang={soTrang} onDoiTrang={setTrang} />

      {dang_duyet && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onMouseDown={(e) => { if (e.target === e.currentTarget && !dang_gui) setDangDuyet(null); }}>
          <section role="dialog" aria-modal="true" className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl">
            <h2 className="text-lg font-bold">Duyệt yêu cầu rút tiền</h2>
            <p className="mt-2 text-sm text-slate-500">Xác nhận đã chuyển khoản cho người dùng.</p>
            <div className="mt-4 rounded-2xl bg-slate-50 p-4 text-sm">
              <p className="flex justify-between gap-3 py-1"><span className="text-slate-500">Người nhận</span><b>@{dang_duyet.ten_tk || '—'}</b></p>
              <p className="flex justify-between gap-3 py-1"><span className="text-slate-500">Số tiền</span><b className="text-emerald-700">{VND.format(dang_duyet.so_tien)}</b></p>
              <p className="py-1 text-slate-500">Ngân hàng: <b className="text-slate-800">{dang_duyet.ten_ngan_hang}</b></p>
              <p className="py-1 text-slate-500">STK: <b className="text-slate-800">{dang_duyet.so_tai_khoan}</b></p>
              <p className="py-1 text-slate-500">Chủ TK: <b className="text-slate-800">{dang_duyet.ten_chu_tai_khoan}</b></p>
            </div>
            <label className="mt-4 block text-sm font-semibold text-slate-700" htmlFor="ma_nh">Mã GD ngân hàng (tùy chọn)</label>
            <input id="ma_nh" className="mt-1 w-full rounded-lg border border-slate-300 p-3 text-sm" value={ma_nh} onChange={(e) => setMaNh(e.target.value)} />
            <label className="mt-4 block text-sm font-semibold text-slate-700" htmlFor="ghi_chu_duyet_rut">Ghi chú (tùy chọn)</label>
            <textarea id="ghi_chu_duyet_rut" rows="2" className="mt-1 w-full rounded-lg border border-slate-300 p-3 text-sm" value={ghi_chu} onChange={(e) => setGhiChu(e.target.value)} />
            <div className="mt-5 flex justify-end gap-3">
              <Button variant="outline" onClick={() => setDangDuyet(null)} disabled={dang_gui}>Hủy</Button>
              <Button onClick={xacNhanDuyet} disabled={dang_gui}>{dang_gui ? 'Đang xử lý...' : '✅ Xác nhận đã chuyển khoản'}</Button>
            </div>
          </section>
        </div>
      )}

      {dang_tu_choi && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onMouseDown={(e) => { if (e.target === e.currentTarget && !dang_gui) setDangTuChoi(null); }}>
          <section role="dialog" aria-modal="true" className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl">
            <h2 className="text-lg font-bold">Từ chối yêu cầu rút tiền</h2>
            <p className="mt-2 text-sm text-slate-500">Tiền sẽ được hoàn lại vào ví người dùng.</p>
            <div className="mt-4 rounded-2xl bg-slate-50 p-4 text-sm">
              <p className="flex justify-between gap-3 py-1"><span className="text-slate-500">Người yêu cầu</span><b>@{dang_tu_choi.ten_tk || '—'}</b></p>
              <p className="flex justify-between gap-3 py-1"><span className="text-slate-500">Số tiền</span><b>{VND.format(dang_tu_choi.so_tien)}</b></p>
            </div>
            <label className="mt-4 block text-sm font-semibold text-slate-700" htmlFor="ly_do_tu_choi_rut">Lý do từ chối <span className="text-rose-500">*</span></label>
            <textarea id="ly_do_tu_choi_rut" rows="3" className="mt-1 w-full rounded-lg border border-slate-300 p-3 text-sm" value={ly_do} onChange={(e) => setLyDo(e.target.value)} />
            <div className="mt-5 flex justify-end gap-3">
              <Button variant="outline" onClick={() => setDangTuChoi(null)} disabled={dang_gui}>Hủy</Button>
              <Button variant="danger" onClick={xacNhanTuChoi} disabled={dang_gui}>{dang_gui ? 'Đang xử lý...' : '🚫 Xác nhận từ chối'}</Button>
            </div>
          </section>
        </div>
      )}
    </KhungQuanTri>
  );
}
