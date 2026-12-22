# kb_noi_nhip.py — Sự kiện nối nhịp chung (lời thoại & dư âm dày hơn)

SU_KIEN_NOI_NHIP = [
    {
        "ma": "nn_01",
        "tieu_de": "🍵 Trà ngự có mùi lạ",
        "mo_ta": (
            "Hoàng thượng nhấp một ngụm trà sen rồi khựng lại, chén ngọc đặt xuống khẽ vang *\"cạch\"*. "
            "Ánh mắt bệ hạ quét chậm qua {label}: *\"Hương vị hôm nay… sao lại gắt đến thế? Ai đứng sau chén trà này?\"*"
        ),
        "lua_chon": [
            (
                "Đổ vấy cho nô tỳ mới",
                {"schemes": 14, "reputation": -8, "silver": 20, "scars": 1},
                "Nô tỳ bị lôi đi giữa tiếng khóc nghẹn, còn {label} mỉm cười nhạt như chẳng hề liên quan.",
                "Tạo được phe cánh ngầm nhưng mang tiếng tàn nhẫn; kẻ dưới dễ phản cung khi có biến.",
                "Cả điện xì xào — ngươi thắng ván này nhưng nợ một món máu trong bóng tối.",
                "🍵 Sau chén trà lạ, {label} đẩy tội cho nô tỳ — hậu cung bắt đầu rỉ tai nhau.",
                {"ty_le": 0.25, "bien_dong": {"reputation": -10, "scars": 1}, "loi": "Bẫy phản cung: nô tỳ gào lên tố cáo ngươi đứng sau!"},
            ),
            (
                "Quỳ nhận lỗi thay người khác",
                {"merit": 16, "reputation": 10, "silver": -15},
                "{label} quỳ thẳng lưng, trán chạm gạch lạnh: *\"Thần thiếp sơ suất, xin chịu mọi trách nhiệm.\"*",
                "Được tiếng nhân hậu nhưng hao ngân lượng; kẻ thù thấy điểm yếu sẽ ép thêm ở lượt sau.",
                "Tên tuổi sáng lên giữa đại sảnh, song túi tiền vơi đi đáng kể.",
                None,
                None,
            ),
            (
                "Nếm thử trước mặt bệ hạ",
                {"prestige": 14, "reputation": 6, "silver": 10, "scars": 1},
                "{label} nâng chén tự nếm trước sự nín thở của cả điện, cổ họng rát bỏng từng nhịp.",
                "Khí chất bùng nổ nhưng mạo hiểm tính mạng; nếu có kẻ muốn hạ độc, ngươi đã tự lộ tầm ngắm.",
                "Sóng gió tạm lắng, nhưng lưỡi dao đã khóa chặt vào gáy ngươi.",
                None,
                {"ty_le": 0.20, "bien_dong": {"merit": -15, "scars": 1}, "loi": "Bẫy tráo chén: thuốc ngấm nhẹ khiến ngươi choáng váng trước mặt bệ hạ!"},
            ),
        ],
    },
    {
        "ma": "nn_02",
        "tieu_de": "🕯️ Tiếng cười sau bình phong",
        "mo_ta": (
            "{label} bước qua hành lang dài, ánh nến hắt bóng lên bức bình phong sơn mài. "
            "Sau lớp lụa mỏng vang lên tiếng cười khẩy: *\"Xuất thân thế kia mà cũng mơ chạm tới ngự tiền?\"*"
        ),
        "lua_chon": [
            (
                "Vén rèm châm chọc lại",
                {"schemes": 12, "reputation": -6, "silver": 10, "scars": 1},
                "{label} hất rèm bước vào, lời qua tiếng lại nảy lửa ngay giữa hành lang.",
                "Mất bớt vẻ đoan trang nhưng lập chiến tuyến rõ ràng; từ nay đi đâu cũng có người soi mói.",
                "Danh dự xước nhẹ, thù hận kết chặt từ hôm nay.",
                "🔥 {label} vén rèm đấu khẩu giữa hành lang — phe phái bắt đầu lộ mặt.",
                None,
            ),
            (
                "Ghi sổ đen, tung tin sau",
                {"schemes": 18, "silver": 15, "reputation": -4},
                "{label} mỉm cười lùi bước, từng cái tên và mốc giờ được khắc sâu vào trí nhớ.",
                "Tích được vốn liếng mưu kế, nhưng nếu lộ tay sẽ bị quy tội đứng sau giật dây.",
                "Im lặng tích độc, chờ ngày phản đòn.",
                None,
                {"ty_le": 0.22, "bien_dong": {"silver": -25, "scars": 1}, "loi": "Bẫy lộ sổ: mật thám cài cắm phát hiện ngươi ghi chép!"},
            ),
            (
                "Giả điếc, gom ngân lượng lập thế",
                {"merit": 10, "silver": 28, "reputation": 4},
                "{label} coi như gió thoảng qua tai, lặng lẽ thu xếp phần mình cho ổn thỏa.",
                "Giữ được an toàn ngắn hạn, nhưng phe mạnh tưởng ngươi nhu nhược nên sẽ lấn tới.",
                "Túi dày thêm, uy thế chưa kịp bật.",
                None,
                None,
            ),
        ],
    },
]
