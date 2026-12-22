SU_KIEN_NOI_NHIP = [
    {
        "ma": "nn_01",
        "tieu_de": "📜 Sổ Bộ Mùa Thu Bị Xé",
        "mo_ta": "{label} phát hiện một trang sổ chi tiêu nội khố bị xé mất ngay trước giờ kiểm toán.",
        "lua_chon": [
            (
                "Tự mình chép lại",
                {"merit": 15, "prestige": 5, "silver": -15},
                "{label} thức trắng đêm đối chiếu từng khoản.",
                "Giữ được sự minh bạch trước Nội Các.",
                "Các ma ma trong cung bắt đầu nể trọng."
            ),
            (
                "Báo thẳng Ngự Sử Đài",
                {"reputation": 10, "schemes": 10, "scars": 1},
                "Vụ việc bị đưa ra công đường.",
                "Gây chấn động nhỏ nhưng dễ bị phe đối lập ghim.",
                "Có người âm thầm ghi tên ngươi vào sổ đen.",
                None,
                {"ty_le": 0.35, "loi": "Bị vu ngược tội làm loạn.", "bien_dong": {"reputation": -10, "scars": 1}},
            ),
            (
                "Giữ lại làm quân bài",
                {"schemes": 15, "silver": 20},
                "{label} giấu trang sổ rách vào tay áo.",
                "Có thêm lợi thế ngầm cho sau này.",
                "Một ánh mắt sau rèm đã thoáng thấy."
            ),
        ],
    },
    {
        "ma": "nn_02",
        "tieu_de": "🍵 Chén Trà Nóng Ở Hành Lang Tây",
        "mo_ta": "Một tiểu thái giám run rẩy dâng cho {label} chén trà sen không rõ nguồn gốc.",
        "lua_chon": [
            (
                "Đổ đi trước mặt mọi người",
                {"prestige": 10, "reputation": 5},
                "Chén trà vỡ tan trên nền đá lạnh.",
                "Khẳng định sự cảnh giác và uy nghiêm.",
                "Phe đứng sau không dám hành động vội."
            ),
            (
                "Cho người thử độc",
                {"silver": -20, "merit": 10, "schemes": 10},
                "{label} lặng lẽ gọi thái y kiểm tra.",
                "Lấy được chút bằng chứng nhưng tốn ngân lượng.",
                "Tin đồn lan nhẹ trong các viện nhỏ."
            ),
        ],
    },
]

SU_KIEN_THEO_BAC = {
    "thap": [
        {
            "ma": "thap_01",
            "tieu_de": "🧹 Đêm Trực Ở Tiểu Sử Quán",
            "mo_ta": "{label} được giao trực kho thư tịch cũ, tình cờ nghe hai thị vệ bàn về chiếu chỉ mật.",
            "lua_chon": [
                (
                    "Ghi nhớ từng chữ",
                    {"schemes": 15, "merit": 10},
                    "{label} lặng lẽ khắc cốt ghi tâm.",
                    "Hiểu thêm về cục diện phe Tả Tướng.",
                    "Chờ thời cơ thích hợp để dùng."
                ),
                (
                    "Đánh tiếng cảnh báo",
                    {"prestige": 10, "reputation": 10},
                    "{label} cố ý làm rơi chùm chìa khóa.",
                    "Hai thị vệ tản đi, tránh được rắc rối.",
                    "Giữ được sự an toàn nơi hậu viện."
                ),
            ],
        },
        {
            "ma": "thap_02",
            "tieu_de": "🎁 Lụa Thưởng Tháng Bảy",
            "mo_ta": "Phòng Nội Vụ phát nhầm cho {label} một xấp gấm vốn dành cho bậc Tài nhân.",
            "lua_chon": [
                (
                    "Trả lại ngay lập tức",
                    {"reputation": 15, "merit": 12},
                    "{label} kính cẩn đem trả.",
                    "Được khen là biết giữ lễ nghi.",
                    "Danh tiếng trong cung tăng nhẹ."
                ),
                (
                    "Đổi lấy bạc lẻ",
                    {"silver": 45, "schemes": 5, "scars": 1},
                    "{label} nhờ người bán kín ra ngoài.",
                    "Túi tiền rủng rỉnh nhưng dễ bị soi.",
                    "Cần cẩn trọng với quản sự sổ đen.",
                    None,
                    {"ty_le": 0.4, "loi": "Bị phát giác ăn chặn.", "bien_dong": {"silver": -30, "reputation": -10}},
                ),
            ],
        },
    ],
    "trung": [
        {
            "ma": "trung_01",
            "tieu_de": "⚖️ Cuộc Đối Chất Ở Điện Thanh Tâm",
            "mo_ta": "Một nhóm phi tần tố cáo {label} vượt quyền khi tự ý điều động cung nhân.",
            "lua_chon": [
                (
                    "Dùng lý lẽ phản bác",
                    {"merit": 25, "prestige": 15},
                    "{label} viện dẫn rõ gia pháp tiền triều.",
                    "Đối phương đuối lý, phải lui bước.",
                    "Vị thế của ngươi vững chắc hơn."
                ),
                (
                    "Bỏ bạc ém chuyện",
                    {"silver": -40, "reputation": 5},
                    "Vụ việc được khép lại nhanh chóng.",
                    "Mất tiền nhưng giữ được bình yên.",
                    "Một vài người vẫn còn nghi hoặc."
                ),
                (
                    "Gài bẫy ngược người tố cáo",
                    {"schemes": 20, "merit": 15, "scars": 1},
                    "{label} tung tin về sổ chi tiêu riêng của đối phương.",
                    "Lật ngược thế cờ đầy ngoạn mục.",
                    "Thù oán trong hậu cung càng sâu.",
                    None,
                    {"ty_le": 0.35, "loi": "Bị phản phệ vì chứng cứ yếu.", "bien_dong": {"merit": -15, "scars": 1}},
                ),
            ],
        },
    ],
    "cao": [
        {
            "ma": "cao_01",
            "tieu_de": "📜 Tấu Sớ Của Tả Tướng",
            "mo_ta": "Phe Tả Tướng ngỏ ý ủng hộ {label} trong cuộc tranh đoạt phượng ấn, đổi lại phải chia quyền kiểm soát Nội Khố.",
            "lua_chon": [
                (
                    "Chấp thuận liên minh",
                    {"merit": 40, "silver": 60, "scars": 1},
                    "Khế ước ngầm được ký kết trong đêm.",
                    "Sức mạnh tăng vọt nhưng mang tiếng ngoại thích.",
                    "Ngày khai phượng ấn đang đến gần."
                ),
                (
                    "Từ chối khéo léo",
                    {"prestige": 30, "reputation": 20},
                    "{label} giữ vững lập trường độc lập.",
                    "Được lòng phe thanh lưu trong triều.",
                    "Phải tự lực cánh sinh trước đêm định ngôi."
                ),
            ],
        },
    ],
}

SU_KIEN_HOANG_HAU = [
    {
        "ma": "hh_01",
        "tieu_de": "👑 Buổi Thiết Triều Hậu Cung",
        "mo_ta": "Với tư cách chủ trung cung, {label} phải xử lý tranh chấp phong bổng giữa các phi tần.",
        "lua_chon": [
            (
                "Phân xử công bằng",
                {"prestige": 25, "reputation": 15, "merit": 20},
                "Các cung đều tâm phục khẩu phục.",
                "Triều đại thêm phần ổn định.",
                "Uy danh Hoàng hậu lan xa."
            ),
            (
                "Cắt giảm để bổ sung ngân khố",
                {"silver": 100, "schemes": 15, "reputation": -10},
                "Ngân khố đầy lên nhưng lòng người xao động.",
                "Một số Quý phi bắt đầu bất mãn.",
                "Hãy dè chừng lệnh tranh ngôi."
            ),
        ],
    },
]
