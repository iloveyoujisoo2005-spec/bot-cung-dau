# kb_trung.py — Kịch bản bậc trung (Tài nhân, Chiêu nghi)

SU_KIEN_TRUNG_GOC = [
    {
        "ma": "m_01",
        "tieu_de": "🌙 THÁNH CHỈ: LẬT THẺ THỊ TẨM!",
        "mo_ta": (
            "Đèn lồng đỏ rực treo cao trước điện {label}. Từ xa vọng lại tiếng chén ngọc vỡ tan "
            "của phe đối địch đang nghiến răng trong bóng tối."
        ),
        "lua_chon": [
            ("Xuất cung rạng rỡ, dẫm dư luận", {"merit": 38, "silver": 65, "reputation": 8, "scars": 1}, "{label} bước ra giữa ánh đuốc trong sự ghen tị đỏ mắt.", "Thăng tiến vượt bậc nhưng kéo theo làn sóng mưu hại.", "Đứng ở tâm bão sủng ái.", "🌙 Đêm nay {label} được lật thẻ thị tẩm — cả hậu cung dậy sóng!", {"ty_le": 0.30, "bien_dong": {"merit": -20, "scars": 1}, "loi": "Bẫy hương liệu: trâm ngọc bị cài hương lạ khiến ngươi thất thố trước ngự tiền!"}),
            ("Nhường cơ hội lấy lòng Thái hậu", {"prestige": 24, "reputation": 16, "silver": 15}, "{label} khéo léo dâng lời chúc an khang.", "Có chỗ dựa lớn nhưng chậm bước thăng bậc.", "Đổi sủng ái nhất thời lấy thế lực lâu dài.", None, None),
            ("Cáo bệnh gài bẫy kẻ dò la", {"schemes": 20, "reputation": -6, "silver": 20, "scars": 1}, "Cửa cung khép hờ, ánh nến lay động sau rèm.", "Nắm được mưu kế nhưng mang tiếng kiêu ngạo.", "Tự giăng lưới, chờ con mồi.", None, None),
        ],
    },
    {
        "ma": "m_02",
        "tieu_de": "💎 Trâm ngọc thất lạc trong yến tiệc",
        "mo_ta": (
            "Một chiếc trâm quý biến mất ngay sau khi {label} rời bàn. "
            "Từng ánh mắt nghi ngờ dồn thẳng về phía ngươi giữa tiếng nhạc chùng xuống."
        ),
        "lua_chon": [
            ("Tự nguyện cho khám xét", {"reputation": 18, "prestige": 14, "merit": 12}, "{label} mở rộng cửa điện, thản nhiên đón đoàn kiểm tra.", "Rửa sạch nghi vấn nhưng làm mất mặt kẻ gài bẫy.", "Uy tín tăng mạnh sau một ván cược.", "💎 {label} tự minh oan trước toàn yến tiệc — kẻ gài bẫy tái mặt!", None),
            ("Đưa ngân lượng tìm người thế mạng", {"silver": -60, "schemes": 22, "scars": 2}, "Một cung nữ nhận tội thay trong im lặng.", "Thoát án nhưng để lại vết nhơ nặng.", "Che được một vết nứt, khoét sâu một hố chôn.", None, {"ty_le": 0.35, "bien_dong": {"reputation": -15, "scars": 1}, "loi": "Bẫy lộ đầu mối: người thế mạng khai ngược khi bị tra hỏi!"}),
            ("Đổi hướng tố cáo kẻ ngồi cạnh", {"schemes": 18, "reputation": -12, "scars": 1}, "{label} chỉ ngược lại người vừa rót rượu cho mình.", "Tạo đại loạn ngay trên bàn tiệc.", "Hậu cung rạn nứt không thể hàn gắn.", None, None),
        ],
    },
    {
        "ma": "m_03",
        "tieu_de": "🍶 Rượu giao bôi bị tráo hương",
        "mo_ta": (
            "Hương quế nồng gắt bốc lên từ ly rượu chúc thọ của {label}. "
            "Phi tần ngồi đối diện khẽ mỉm cười: *\"Uống cạn mới tỏ tấm lòng.\"*"
        ),
        "lua_chon": [
            ("Đổi ly bằng lời chúc phản đòn", {"prestige": 22, "merit": 18, "reputation": 10}, "{label} nâng ly chúc sức khỏe đối phương trước sự ngỡ ngàng của cả điện.", "Đảo ngược thế ép cung nhưng kết thù sâu.", "Uy vọng bật tăng.", "🍶 {label} ép ngược đối thủ trên bàn tiệc — hậu cung nín thở!", None),
            ("Đổ xuống chậu hoa giả vờ say", {"schemes": 20, "silver": -25, "scars": 1}, "{label} khéo léo che giấu bằng cơn choáng nhẹ.", "Thoát hiểm nhưng tốn bạc dọn dẹp.", "Phe địch nghi ngờ ngươi đã biết trước.", None, {"ty_le": 0.30, "bien_dong": {"reputation": -12, "scars": 1}, "loi": "Bẫy thử độc: thái giám phát hiện hoa héo rũ ngay dưới chân ghế!"}),
            ("Trình thái y kiểm tra tại chỗ", {"merit": 24, "reputation": -10, "scars": 1}, "{label} gọi thẳng người kiểm độc giữa tiệc.", "Vạch trần âm mưu nhưng làm náo loạn đại lễ.", "Cả cung chia hai phe cãi vã.", None, None),
        ],
    },
    {
        "ma": "m_04",
        "tieu_de": "🧧 Thư chúc thọ hóa thành lời giễu",
        "mo_ta": (
            "Khi hồng bao mở ra, nét chữ chúc phúc của {label} bỗng biến thành câu đối châm biếm gia thế. "
            "Tiếng cười khúc khích vang lên từ góc phải."
        ),
        "lua_chon": [
            ("Đọc lái thành thơ chúc tụng", {"prestige": 24, "merit": 20, "reputation": 14}, "{label} ứng khẩu đổi vần, biến mũi dao thành lời ngợi ca.", "Tỏa sáng giữa sóng gió.", "Danh vọng lan rộng.", "🧧 {label} ứng biến xuất thần trước toàn yến tiệc!", None),
            ("Ép đối chiếu mực bút tại chỗ", {"schemes": 22, "reputation": -10, "scars": 1}, "{label} yêu cầu kiểm tra giấy mực của từng cung.", "Lật được kẻ đứng sau nhưng mất vẻ khoan dung.", "Thù hận chồng chất.", None, {"ty_le": 0.32, "bien_dong": {"reputation": -14, "scars": 1}, "loi": "Bẫy tráo bút: nét mực đối chiếu lại trùng khớp với cung của {label}!"}),
            ("Nhận lỗi sơ suất để hạ nhiệt", {"silver": -45, "reputation": -12, "scars": 1}, "{label} cúi đầu nhận sai cho qua chuyện.", "Tốn kém và mất điểm nhưng dập ồn ào nhanh.", "Dư luận vẫn rỉ tai.", None, None),
        ],
    },
]

def _mo_rong_trung(base: list[dict]) -> list[dict]:
    bien_the = [
        ("rèm_lụa", "🎐 Rèm lụa rách trước giờ bái kiến", "Gió lùa làm rách tấm lụa thêu của {label}, để lộ ánh mắt dò xét từ các cung lân cận."),
        ("đàn_ngọc", "🎶 Dây đàn đứt giữa khúc tấu ngự", "Tiếng đàn chát chúa vang lên ngay lúc {label} dâng nhạc, mọi ánh nhìn đổ dồn về ngón tay ngươi."),
        ("hương_trầm", "🌫️ Lư hương tỏa khói lạ trong điện", "Mùi trầm đổi khác khiến {label} phải che khăn, tin đồn bắt đầu lan về sức khỏe của ngươi."),
        ("sổ_lễ", "📒 Sổ lễ vật thiếu tên cung {label}", "Danh sách dâng cống bất ngờ thiếu dòng của {label} giữa lúc quần thần đang điểm danh."),
    ]
    out = list(base)
    for tag, title, desc in bien_the:
        src = base[len(out) % len(base)]
        out.append({
            "ma": f"m_var_{tag}",
            "tieu_de": title,
            "mo_ta": desc + " " + src["mo_ta"],
            "lua_chon": src["lua_chon"],
        })
    return out

SU_KIEN_TRUNG = _mo_rong_trung(SU_KIEN_TRUNG_GOC)
