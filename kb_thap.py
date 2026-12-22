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
    {
        "ma": "t_03",
        "tieu_de": "🧺 Áo triều phục bị vấy mực đen",
        "mo_ta": (
            "Ngay trước giờ thỉnh an, {label} phát hiện vạt áo của đồng liêu loang mực đen gần khu giặt giũ. "
            "Trưởng phòng nghiêng đầu nhìn {label}: *\"Ngươi là người cuối cùng rời sảnh mực.\"*"
        ),
        "lua_chon": [
            ("Nhận lỗi thay để lấy lòng", {"reputation": 12, "merit": 8, "silver": -15}, "{label} cúi đầu nhận phần trách nhiệm trước đám đông.", "Được tiếng bao dung nhưng hao ngân lượng.", "Danh tiếng nhích lên.", None, None),
            ("Trình mốc thời gian trực ca", {"schemes": 14, "merit": 12, "reputation": -6}, "{label} đối chiếu sổ trực, đẩy mũi dùi về kẻ khác.", "Hạ bệ đối thủ sớm nhưng để lại hận thù.", "Sổ đen bắt đầu mở.", "🧺 {label} vạch mặt kẻ tráo mực ngay trước giờ vấn an!", {"ty_le": 0.25, "bien_dong": {"reputation": -10, "scars": 1}, "loi": "Bẫy sổ giả: ca trực bị sửa tên khiến {label} mang tiếng vu khống!"}),
            ("Lờ đi, lo phần mình", {"schemes": 6, "silver": 10}, "{label} giữ im lặng rồi lùi về góc sân.", "An toàn tuyệt đối nhưng chậm nhịp thăng bậc.", "Giữ mình trong vùng an toàn.", None, None),
        ],
    },
    {
        "ma": "t_04",
        "tieu_de": "🪪 Thẻ bài hầu cận bị tráo tên",
        "mo_ta": (
            "Bảng phân công sáng nay đổi tên {label} sang ca quét tuyết lạnh lẽo nhất cổng Bắc. "
            "Tiểu thái giám nháy mắt: *\"Có người muốn ngươi biến mất khỏi tầm mắt bệ hạ.\"*"
        ),
        "lua_chon": [
            ("Nhận ca, lén thu thập tin mật", {"merit": 14, "schemes": 10}, "{label} đứng giữa gió lạnh nhưng tai mắt mở rộng.", "Biến đòn đày ải thành vốn liếng.", "Nắm thêm vài đầu mối.", None, None),
            ("Đưa bạc sửa lại sổ trực", {"silver": -25, "prestige": 8, "merit": 8}, "Một nén bạc nhỏ giúp tên {label} quay lại danh sách.", "Giữ nhịp thăng tiến nhưng tốn kém.", "Nợ ân tình nhỏ.", None, None),
            ("Khiếu nại thẳng lên chưởng sự", {"merit": 10, "reputation": -10, "scars": 1}, "{label} cãi lý đanh thép trước mặt đám đông.", "Không chịu khuất phục nhưng bị chê ngạo mạn.", "Vết nhơ tăng nhẹ.", None, None),
        ],
    },
    {
        "ma": "t_05",
        "tieu_de": "🥀 Luống hoa mẫu đơn bị giẫm nát",
        "mo_ta": (
            "Bình minh vừa lên, {label} thấy luống hoa dâng lễ bị xéo nát; dấu hài nhỏ hướng thẳng về điện của ngươi. "
            "Ma ma khoanh tay: *\"Ai dám cả gan phá đồ dâng lễ?\"*"
        ),
        "lua_chon": [
            ("Tự tay dọn dẹp, nhận sơ suất", {"merit": 12, "silver": -20, "reputation": 6}, "{label} quỳ xuống sửa sang lại từng gốc hoa.", "Giữ thể diện tối thiểu trước giờ lễ.", "Qua cơn sóng gió nhỏ.", None, None),
            ("Tố cáo kẻ dàn cảnh hãm hại", {"schemes": 16, "reputation": -8, "scars": 1}, "{label} chỉ ra sự bất thường của dấu hài.", "Tạo thế đối đầu sớm.", "Cuộc chơi căng thẳng hơn.", None, {"ty_le": 0.28, "bien_dong": {"reputation": -12, "scars": 1}, "loi": "Bẫy dấu hài: đôi hài dự phòng của {label} bị phát hiện dính bùn!"}),
            ("Dâng cành mai trắng thay thế", {"prestige": 12, "silver": -10, "reputation": 8}, "{label} xoay xở bằng nhánh mai nở muộn.", "Khéo léo thoát hiểm.", "Vẫn giữ nhịp bước.", None, None),
        ],
    },
    {
        "ma": "t_06",
        "tieu_de": "🕯️ Lọ dầu đèn cạn sạch trước giờ chép kinh",
        "mo_ta": (
            "Phòng chép kinh của {label} tối om vì thiếu dầu đèn, trong khi dãy bên cạnh vẫn sáng rực. "
            "Người giữ kho cười trừ: *\"Hết phần của ngươi rồi.\"*"
        ),
        "lua_chon": [
            ("Đổi bạc lấy hũ dầu dự trữ", {"silver": -20, "merit": 12, "reputation": 4}, "{label} hoàn thành bài chép đúng hạn.", "Giữ điểm kỷ cương nhưng hao bạc.", "Không để ai bắt thóp.", None, None),
            ("Mượn ánh nến từ hành lang", {"schemes": 14, "merit": 10, "scars": 1}, "{label} ngồi sát khe cửa, chép chữ nghiêng ngả.", "Vượt qua hạn chót nhưng để lại tiếng lôi thôi.", "Dễ bị soi mói.", None, None),
            ("Tố cáo kho phát thiếu định mức", {"prestige": 14, "reputation": -6, "silver": 15}, "{label} ghi biên bản gửi lên cấp trên.", "Ép kho phải nhả phần thiếu nhưng kết thù.", "Đừng mong yên thân ở kho.", None, None),
        ],
    },
    {
        "ma": "t_07",
        "tieu_de": "📜 Bản thảo thỉnh an bị vấy nước",
        "mo_ta": (
            "Tập giấy thỉnh an {label} chuẩn bị nộp bị ướt nhòe ngay mép bàn. "
            "Một cung nữ đứng gần đó che miệng: *\"Chắc tay ngươi run quá nên làm đổ.\"* "
        ),
        "lua_chon": [
            ("Viết lại xuyên đêm, nộp đủ", {"merit": 16, "reputation": 8, "schemes": 4}, "{label} thức trắng chép lại từng nét.", "Ghi điểm chăm chỉ nhưng kiệt sức.", "Được cấp trên để mắt.", None, None),
            ("Đổ lỗi cho ô cửa sổ hở", {"schemes": 12, "silver": 10, "reputation": -4}, "{label} giữ thế bình thản, không đôi co.", "Né đòn trực diện nhưng chưa hạ được kẻ thù.", "Tạm yên ổn.", None, None),
            ("Tráo sang bản nháp của đối thủ", {"schemes": 18, "reputation": -12, "scars": 1}, "{label} lặng lẽ đổi xấp giấy trong lúc hỗn loạn.", "Đòn bẩn hiệu quả nhưng cực kỳ dễ lộ.", "Vết nhơ bắt đầu bám.", "📜 Bản thảo triều đình bị tráo — {label} châm ngòi sóng gió!", {"ty_le": 0.35, "bien_dong": {"merit": -12, "scars": 1}, "loi": "Bẫy mực ký: bị bắt quả tang khi chưa kịp đổi xong!"}),
        ],
    },
    {
        "ma": "t_08",
        "tieu_de": "🗝️ Chìa khóa tủ thuốc thất lạc",
        "mo_ta": (
            "Chìa khóa tủ thuốc thảo dược biến mất ngay ca trực của {label}. "
            "Ma ma nhìn chằm chằm: *\"Trong tủ có vị thuốc nhạy cảm đấy.\"* "
        ),
        "lua_chon": [
            ("Báo mất ngay lập tức", {"merit": 10, "reputation": 8, "silver": -10}, "{label} khai báo trung thực để tránh quy kết.", "Giảm án nặng nhưng mất điểm năng lực.", "An toàn trước mắt.", None, None),
            ("Tự tìm trong đêm bằng mưu", {"schemes": 16, "merit": 12, "scars": 1}, "{label} lần theo dấu vết tới góc sân sau.", "Tự gỡ rối nhưng mang tiếng tự ý hành động.", "Nắm thêm bí mật.", None, {"ty_le": 0.25, "bien_dong": {"reputation": -10, "scars": 1}, "loi": "Bẫy ổ khóa: thị vệ bắt gặp {label} đang cạy tủ!"}),
            ("Đẩy nghi ngờ cho người gác cổng", {"silver": 25, "reputation": -10, "scars": 1}, "{label} khéo léo nhắc tới ca gác lỏng lẻo.", "Thoát thân và có bạc nhưng mất lòng tin.", "Kẻ gác cổng ghi hận.", None, None),
        ],
    },
    {
        "ma": "t_09",
        "tieu_de": "🍵 Khay điểm tâm thiếu một phần",
        "mo_ta": (
            "Trước khi dâng lên chính điện, {label} thấy đĩa bánh hạnh nhân thiếu mất một chiếc. "
            "Hương vị ngọt ngào bỗng hóa thành cái bẫy."
        ),
        "lua_chon": [
            ("Báo lại để đổi khay mới", {"merit": 12, "reputation": 10, "silver": -15}, "{label} không dám giấu giếm, chịu phạt nhẹ.", "Giữ được sự liêm khiết.", "Được tin tưởng hơn.", None, None),
            ("Bẻ đôi phần còn lại xếp khéo", {"schemes": 14, "silver": 15, "reputation": -6}, "{label} che mắt bằng cách sắp xếp tài tình.", "Qua mặt được tạm thời nhưng mang tiếng gian dối.", "Sống trên dây.", None, {"ty_le": 0.30, "bien_dong": {"merit": -10, "scars": 1}, "loi": "Bẫy kiểm đếm: thái giám đếm lại số lượng ngay trước cửa điện!"}),
            ("Đổ cho mèo hoang lẻn vào", {"prestige": 10, "reputation": -4, "schemes": 8}, "{label} chỉ vệt lông vương trên bệ cửa.", "Nửa thật nửa giả, khó ai bắt bẻ.", "Hậu cung cười thầm.", None, None),
        ],
    },
    {
        "ma": "t_10",
        "tieu_de": "🗣️ Lời đồn xuất thân lan khắp sân",
        "mo_ta": (
            "Nhóm cung nữ tụ tập sau rèm bàn tán về gia cảnh của {label} với giọng mỉa mai. "
            "Bước chân {label} dừng lại ngay ngưỡng cửa."
        ),
        "lua_chon": [
            ("Mỉm cười phản bác bằng lễ nghi", {"prestige": 16, "reputation": 10}, "{label} đáp lại chuẩn mực khiến đám đông im bặt.", "Nâng khí chất giữa đám đông.", "Không ai dám khinh thường nữa.", "🗣️ {label} dùng lễ nghi dập tắt lời đồn ngay giữa sân!", None),
            ("Tung tin ngược về kẻ cầm đầu", {"schemes": 18, "reputation": -8, "scars": 1}, "{label} nhắc khéo chuyện cũ của kẻ gièm pha.", "Hạ bệ đối thủ nhưng tự biến mình thành tâm điểm.", "Thù hận nhân đôi.", None, None),
            ("Phát kẹo mạch nha mua im lặng", {"silver": -20, "reputation": 8, "schemes": 6}, "{label} chia quà vặt cho mọi người.", "Dập tin đồn êm thấm.", "Tốn ít bạc giữ hòa khí.", None, None),
        ],
    },
    {
        "ma": "t_11",
        "tieu_de": "🪡 Kim chỉ đứt giữa buổi dâng y",
        "mo_ta": (
            "Đường chỉ vàng trên tay áo lễ phục bất ngờ đứt ngay trước giờ hội kiến. "
            "Kim châm vào tay {label}, rỉ một giọt máu đỏ."
        ),
        "lua_chon": [
            ("Khâu vá nhanh bằng tay nghề", {"merit": 16, "prestige": 10, "reputation": 6}, "{label} giấu mũi kim khéo léo trong tích tắc.", "Chứng minh bản lĩnh nghề nghiệp.", "Được khen ngợi kín.", None, None),
            ("Tố cáo chỉ bị cắt ngầm", {"schemes": 14, "reputation": -8, "scars": 1}, "{label} đưa vết cắt gọn cho chưởng sự xem.", "Lật được âm mưu nhỏ nhưng gây náo loạn.", "Kẻ phá hoại cảnh giác.", None, {"ty_le": 0.25, "bien_dong": {"reputation": -10, "scars": 1}, "loi": "Bẫy kim độc: mũi kim bị tẩm chất gây rát buốt!"}),
            ("Đổi sang áo dự phòng", {"silver": -30, "prestige": 12}, "{label} xử lý gọn gàng bằng đồ dự bị.", "Giữ trọn nghi thức nhưng tốn kém.", "Êm xuôi.", None, None),
        ],
    },
    {
        "ma": "t_12",
        "tieu_de": "🌙 Lời rủ rê gia nhập nhóm mật báo",
        "mo_ta": (
            "Một cung nữ thân cận của phi tần ghé tai {label}: "
            "*\"Theo phe ta từ bây giờ, sau này ngươi sẽ không phải quét sân nữa.\"*"
        ),
        "lua_chon": [
            ("Nhận lời, đổi lấy ngân lượng", {"silver": 35, "schemes": 12, "reputation": -8, "scars": 1}, "{label} gật đầu nhận phần lót tay đầu tiên.", "Có chỗ dựa và bạc nhưng mang tiếng phe phái.", "Bị chính cung ghi tên.", None, None),
            ("Từ chối khéo, giữ trung lập", {"merit": 12, "reputation": 10, "prestige": 6}, "{label} cảm ơn nhưng từ chối đứng về một phía.", "Giữ được thế cân bằng ban đầu.", "Chưa có phe bảo kê.", None, None),
            ("Báo lại cho Nội vụ phủ", {"merit": 18, "prestige": 12, "reputation": -6}, "{label} tố giác hành vi lôi kéo ngầm.", "Lập công lớn nhưng bị phe kia săn đuổi.", "Bước chân vào vòng xoáy.", "🌙 {label} tố giác nhóm mật báo ngầm ngay từ bậc thấp!", {"ty_le": 0.30, "bien_dong": {"reputation": -12, "scars": 1}, "loi": "Bẫy mật thám: kẻ rủ rê lại là người của chính cung cài thử lòng!"}),
        ],
    },
]
