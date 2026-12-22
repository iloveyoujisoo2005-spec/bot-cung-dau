def _ev(ma: str, tieu_de: str, mo_ta: str, o1: tuple, o2: tuple, o3: tuple | None = None) -> dict:
    lua_chon = [o1, o2] + ([o3] if o3 else [])
    return {"ma": ma, "tieu_de": tieu_de, "mo_ta": mo_ta, "lua_chon": lua_chon}

def _make_cap(cap: int, ten_cap: str, base_cong: int, base_tam: int, base_bac: int) -> list[dict]:
    de_tai = [
        ("🧺", "Giỏ Đồ Giặt Lệch Sổ", "{label} thấy đồ lễ của viện bị đổi nhầm sang ca trực khác."),
        ("🍵", "Chén Trà Nguội Đêm Canh", "Một tiểu thái giám dâng trà cho {label} ngay trước giờ nghị sự."),
        ("📜", "Trang Sổ Bị Xé Lệch", "{label} phát hiện một góc sổ kiểm kê bị rách trước giờ đối chiếu."),
        ("🕯️", "Đèn Lồng Tắt Giữa Hành Lang", "Gió đêm làm tắt dãy đèn trước lối vào của {label}."),
        ("🌸", "Bồn Hoa Trước Cổng Viện", "Khu vực kế bên phàn nàn chậu hoa của {label} chắn lối đi."),
        ("🪡", "Đường Chỉ Rút Trên Áo Lễ", "Vạt áo chuẩn bị ra mắt của {label} sút chỉ ngay phút chót."),
        ("📣", "Tin Đồn Hành Lang Tây", "Lời xì xầm về xuất thân của {label} lan nhanh sau buổi chầu."),
        ("💰", "Bổng Lộc Chậm Duyệt", "Phòng tài vụ báo ngân lượng đợt này của {label} bị hoãn."),
        ("🗝️", "Chìa Khóa Tủ Lạc Chỗ", "Chùm chìa khóa kho phụ của {label} không khớp sổ giao nhận."),
        ("🌧️", "Mưa Rào Tràn Vào Hiên", "Cơn mưa bất chợt làm ướt một phần hồ sơ của {label}."),
        ("🎭", "Vở Kịch Ẩn Dụ Đêm Yến", "Ánh mắt các phe đổ dồn về {label} khi câu thoại chạm ngai chủ."),
        ("💎", "Viên Ngọc Có Vết Rạn", "Món quà dâng tặng của {label} bị soi có tì vết mờ."),
        ("🕵️", "Bóng Người Sau Rèm Lưới", "{label} bắt gặp kẻ dò xét gần lối đi riêng của cung viện."),
        ("📖", "Bản Sao Chiếu Cũ", "Tờ sao tiền lệ rơi gần bàn làm việc của {label}."),
        ("🔥", "Lò Sưởi Bốc Khói Ngược", "Khói ám vào rèm cửa phòng {label} giữa lúc khách ghé thăm."),
        ("💌", "Thư Mời Không Dấu Triện", "Một mảnh giấy hẹn gặp lúc chạng vạng gửi tới {label}."),
        ("⚖️", "Phiên Đối Chất Ngắn", "Một nhóm người đặt câu hỏi gay gắt về cách xử lý của {label}."),
        ("🌿", "Luống Thảo Dược Héo Úa", "Vườn thuốc do {label} phụ trách bỗng xuống sắc bất thường."),
        ("🔔", "Chuông Báo Lệch Nhịp", "Tiếng chuông canh vang sớm khiến hàng ngũ quanh {label} xáo trộn."),
        ("👑", "Ánh Nhìn Hướng Về Trung Cung", "Trước thềm xét phong mới, {label} phải chọn thế đứng cho mình."),
    ]
    out = []
    for idx, (icon, ten, mo_ta) in enumerate(de_tai, start=1):
        ma = f"c{cap}_{idx:02d}"
        m = base_cong + (idx % 4) * 2
        s = base_tam + (idx % 3) * 2
        b = base_bac + (idx % 3) * 5
        o1 = (
            "Giữ lệ, xử lý công khai",
            {"merit": m, "reputation": 6, "prestige": 4},
            f"{label} giữ thế {ten_cap} rõ ràng trước mọi người.",
            "Bảo toàn thanh danh và công trạng.",
            "Khó ai bắt bẻ về mặt nghi lễ.",
        )
        o2 = (
            "Xoay trục ngầm, giữ lợi thế",
            {"schemes": s, "silver": b, "scars": 1 if idx % 2 == 0 else 0},
            f"{label} khéo léo đổi góc nhìn sau rèm.",
            "Thu thêm ngân lượng hoặc tin tình báo.",
            "Cần dè chừng dư luận phản đòn.",
        )
        o3 = (
            "Đòn phủ đầu phản chế",
            {"merit": m + 3, "schemes": s + 2, "reputation": -5, "scars": 1},
            f"{label} đẩy ngược sức ép về phía kẻ giật dây.",
            "Lật thế cờ nhanh nhưng dễ kết oán.",
            "Vết nhơ có thể nhích thêm.",
        ) if idx % 3 == 0 else None
        out.append(_ev(ma, f"{icon} {ten} ({ten_cap})", mo_ta, o1, o2, o3))
    return out

TEN_CAP_11 = {
    0: ("Cung nữ", 4, 4, 8),
    1: ("Thường tại", 6, 5, 10),
    2: ("Đáp ứng", 8, 6, 12),
    3: ("Tài nhân", 10, 8, 15),
    4: ("Mỹ nhân", 12, 9, 18),
    5: ("Tiệp dư", 14, 11, 22),
    6: ("Dung hoa", 16, 12, 25),
    7: ("Chiêu nghi", 18, 14, 30),
    8: ("Đức phi", 22, 16, 35),
    9: ("Quý phi", 26, 18, 40),
    10: ("Hoàng hậu", 30, 22, 50),
}

SU_KIEN_THEO_CAP: dict[int, list[dict]] = {
    cap: _make_cap(cap, ten, cong, tam, bac)
    for cap, (ten, cong, tam, bac) in TEN_CAP_11.items()
}

# Tương thích ngược với bot hiện tại
SU_KIEN_NOI_NHIP = SU_KIEN_THEO_CAP[0][:6] + SU_KIEN_THEO_CAP[1][:4]
SU_KIEN_THEO_BAC = {
    "thap": SU_KIEN_THEO_CAP[0] + SU_KIEN_THEO_CAP[1] + SU_KIEN_THEO_CAP[2],
    "trung": SU_KIEN_THEO_CAP[3] + SU_KIEN_THEO_CAP[4] + SU_KIEN_THEO_CAP[5] + SU_KIEN_THEO_CAP[6],
    "cao": SU_KIEN_THEO_CAP[7] + SU_KIEN_THEO_CAP[8] + SU_KIEN_THEO_CAP[9],
}
SU_KIEN_HOANG_HAU = SU_KIEN_THEO_CAP[10]
