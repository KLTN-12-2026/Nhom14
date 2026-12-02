// Lắng nghe sự kiện "hết phiên" từ apiClient khi token bị đẩy bởi lần đăng
// nhập ở thiết bị khác -> dọn session + báo người dùng + về trang đăng nhập.
import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { logout } from "../../services/authService";
import { tb } from "../../services/thongBaoService";

export default function HetPhienGuard() {
  const navigate = useNavigate();

  useEffect(() => {
    function xuLy() {
      logout();
      tb.loiModal("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại!");
      navigate("/dang-nhap", { replace: true });
    }
    window.addEventListener("rising-idea:het-phien", xuLy);
    return () => window.removeEventListener("rising-idea:het-phien", xuLy);
  }, [navigate]);

  return null;
}
