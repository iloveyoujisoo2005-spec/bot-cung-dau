# kb_thap.py — Kịch bản bậc thấp (Cung nữ, Thường tại)

SU_KIEN_THAP = [
    {
        "ma": "t_01",
        "tieu_de": "🧹 Bị Ma ma lôi ra làm bia đỡ đạn",
        "mo_ta": (
            "Dung Ma Ma ném khay sứ vỡ trước mặt {label}, tiếng vang dội khắp sân gạch: "
            "*\"Có kẻ làm hỏng đồ ngự — hôm nay lấy ngươi ra làm gương cho cả đám!\"*"
        ),
        "lua_chon": [
            ("Cắn răng chịu phạt, giữ miệng", {"merit": 12, "reputation": 6, "silver": -15}, "Đòn roi giáng xuống nhưng {label} không hé nửa lời.", "Giữ được tiếng ngoan hiền nhưng hao ngân lượng.", "Đau xác, lòng dạ cứng thêm.", None, None),
            ("Chỉ thẳng kẻ giật dây", {"schemes": 14, "reputation": -10, "silver": 10, "scars": 1}, "{label} tố cáo ngay giữa sân điện trước ánh mắt sững sờ.", "Thiếu chứng cứ nên dễ bị phản pháo; kẻ bị chỉ mặt ghi hận.", "Canh bạc lật mặt đầy rủi ro.", "⚡ {label} dám chỉ mặt kẻ giật dây trước mặt Ma ma!", {"ty_le": 0.30, "bien_dong": {"reputation": -10, "scars": 1}, "loi": "Bẫy đổi trắng thay đen: kẻ bị tố cáo khóc lóc đảo ngược tình thế!"}),
            ("Đút lót thái giám dẫn đường", {"silver": -25, "prestige": 10, "merit": 8}, "Một nén bạc trượt gọn vào tay áo người dẫn chuyện.", "Thoát án nhanh nhưng tạo thói quen mua chuộc.", "Êm chuyện trước mắt, nợ ân tình ngầm.", None, None),
        ],
    },
    {
        "ma": "t_02",
        "tieu_de": "🍚 Phần cơm ngự bị cắt bớt",
        "mo_ta": (
            "Bữa tối của {label} chỉ còn cơm nguội và đĩa rau úa. Kẻ đưa đồ ăn cười khẩy: "
            "*\"Cấp bậc chưa tới đâu mà cũng đòi ăn nóng như người ta à?\"*"
        ),
        "lua_chon": [
            ("Im lặng ăn hết, ghi nhớ", {"schemes": 14, "merit": 10, "scars": 1}, "{label} không tranh cãi, chỉ nhìn thẳng vào mắt kẻ đó.", "Nuôi ý chí phản công nhưng chưa có uy lực trấn áp.", "Bụng đói nhưng đầu óc tỉnh táo.", None, None),
            ("Đập bát đòi gặp chưởng sự", {"prestige": 16, "reputation": -8, "scars": 1}, "Tiếng sành sứ vỡ vang cả dãy hành lang.", "Ép được người ta nể sợ nhưng mang tiếng ngang ngược.", "Dữ dằn từ những ngày đầu.", None, None),
            ("Chia phần cho cung nữ nhỏ", {"reputation": 14, "silver": -15}, "{label} san sẻ phần còn lại cho người cùng cảnh.", "Được lòng cấp dưới nhưng hao ngân lượng.", "Tích được chút nhân tâm.", None, None),
        ],
    },
]
