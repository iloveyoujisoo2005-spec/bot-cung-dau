# chuong_cung_dau.py
# Hệ thống 3 chương cốt truyện + 50 kịch bản drama cung đấu (có bẫy ẩn)

CHUONG_TRUYEN = {
    1: {
        "ten": "Chương 1: Đêm Tuyển Tú",
        "mo_ta": "Khởi đầu từ Cung nữ — chọn hướng đi đầu tiên trước ánh mắt dò xét của chính cung.",
        "dieu_kien_cong_trinh": 0,
    },
    2: {
        "ten": "Chương 2: Chén Trà Độc tại Ngự Hoa Viên",
        "mo_ta": "Sóng gió dâng cao — phe phái bắt đầu cài bẫy, lật mặt và ép chọn phe.",
        "dieu_kien_cong_trinh": 30,
    },
    3: {
        "ten": "Chương 3: Đêm Phế Hậu & Tranh Phượng Ấn",
        "mo_ta": "Hồi kết khốc liệt — mật chiếu, binh biến ngầm và canh bạc định đoạt ngai vàng.",
        "dieu_kien_cong_trinh": 120,
    },
}

def _tao_drama(
    ma: str,
    chuong: int,
    tieu_de: str,
    mo_ta: str,
    d1: dict,
    d2: dict,
    d3: dict,
    bay_ty_le: float = 0.25,
    bay_bien_dong: dict | None = None,
    bay_loi: str | None = None,
    tin_tuc: str | None = None,
) -> dict:
    bay = (
        {"ty_le": bay_ty_le, "bien_dong": bay_bien_dong, "loi": bay_loi}
        if bay_bien_dong and bay_loi
        else None
    )
    return {
        "ma": ma,
        "chuong": chuong,
        "tieu_de": tieu_de,
        "mo_ta": mo_ta,
        "lua_chon": [
            (
                "Ra tay phủ đầu, ép đối thủ lùi bước",
                d1,
                f"{{label}} bước lên trước giữa tiếng xì xào của Chương {chuong}.",
                "Đòn phủ đầu tạo thế thượng phong nhưng để lại kẻ thù sâu.",
                "Hậu cung ghi nhớ sự quyết liệt của ngươi.",
                tin_tuc,
                bay,
            ),
            (
                "Dùng bạc & nhân tình ém nhẹm sóng gió",
                d2,
                f"{{label}} ra hiệu cho người thân tín xử lý kín kẽ.",
                "Dập tắt ồn ào trước mắt nhưng hao tổn ngân lượng hoặc nợ ân tình.",
                "Mặt hồ yên ả giả tạo.",
                None,
                None,
            ),
            (
                "Lùi một bước, ghi sổ chờ ngày lật bàn",
                d3,
                f"{{label}} cúi đầu nhẫn nhịn, ánh mắt lạnh lẽo sau rèm.",
                "Giữ được thế thủ an toàn nhưng chậm nhịp tranh đoạt.",
                "Sổ đen thêm một cái tên.",
                None,
                {"ty_le": 0.18, "bien_dong": {"reputation": -8, "scars": 1}, "loi": "Bẫy hiểu lầm: sự im lặng của ngươi bị phe địch diễn giải thành nhận tội!"},
            ),
        ],
    }

_MO_TA_MAU = [
    "Tại hành lang cung cấm, {label} bắt gặp {v} — cả dãy điện nín thở.",
    "Giữa buổi vấn an, {label} bị réo tên vì {v}, ánh mắt đổ dồn về phía ngươi.",
    "Đêm khuya thanh vắng, {label} phát hiện {v} ngay trước cửa tẩm điện.",
    "Trong yến tiệc, {label} nhận tin {v} đã lan tới tai chính cung.",
]

_TINH_HUONG_50 = [
    ("c1_01", 1, "Tú nữ bị tráo thẻ bài", "một chiếc thẻ bài bị tráo tên"),
    ("c1_02", 1, "Chậu lan ngự héo rũ", "chậu lan quý bị tưới nước muối"),
    ("c1_03", 1, "Mùi hương lạ trong hộp phấn", "hộp phấn dâng lên có mùi lạ"),
    ("c1_04", 1, "Cung nữ khóc lóc trước cổng", "cung nữ thân cận bị vu ăn cắp"),
    ("c1_05", 1, "Áo gấm rách đường chỉ", "y phục dự lễ bị cắt chỉ ngầm"),
    ("c1_06", 1, "Tiếng thì thầm sau rèm trúc", "lời gièm pha xuất thân trước đám đông"),
    ("c1_07", 1, "Hộp điểm tâm thiếu bánh", "khay điểm tâm bị bớt phần"),
    ("c1_08", 1, "Bút mực vấy lên chiếu chỉ nháp", "vệt mực đen vấy lên bản thảo"),
    ("c1_09", 1, "Chìa khóa kho nến mất dấu", "ổ khóa kho nến bị cạy nhẹ"),
    ("c1_10", 1, "Lời đồn nhận hối lộ đầu tay", "tin đồn nhận bạc của ngoại thích"),
    ("c1_11", 1, "Dây buộc tóc đứt giữa sân", "trâm cài rơi vỡ trước mặt ma ma"),
    ("c1_12", 1, "Sổ trực đêm bị tẩy xóa", "ca trực đêm bị sửa tên"),
    ("c1_13", 1, "Đèn dầu tắt đúng lúc thị vệ đi qua", "ngọn đèn tắt đột ngột giữa hành lang"),
    ("c1_14", 1, "Bức thư nặc danh dưới gối", "mảnh giấy cảnh cáo giấu dưới gối"),
    ("c1_15", 1, "Đôi hài bị bôi bùn non", "đôi hài triều phục bị vấy bùn"),
    ("c1_16", 1, "Tranh cãi vì chỗ ngồi cuối điện", "xô xát nhỏ khi xếp hàng thỉnh an"),
    ("c1_17", 1, "Lời mời vào nhóm mật báo", "lời rủ rê lập phe ngay từ ngày đầu"),

    ("c2_01", 2, "Bình trà sen bị đổi vị", "chén trà sen có vị đắng gắt"),
    ("c2_02", 2, "Ngọc bội rơi ở hồ sen", "ngọc bội tín vật thất lạc bên hồ"),
    ("c2_03", 2, "Thái y bị chặn đường khai báo", "lời khai của thái y bị bẻ lái"),
    ("c2_04", 2, "Hương trầm gây choáng váng", "lư trầm tỏa khói lạ trong điện"),
    ("c2_05", 2, "Sổ nợ gia tộc bị rò rỉ", "bản sao sổ nợ lưu hành trong cung"),
    ("c2_06", 2, "Phe Quý phi mở tiệc ép chỗ", "lời mời yến tiệc mang tính khiêu khích"),
    ("c2_07", 2, "Tỳ nữ phản cung trước mặt", "người hầu cũ quay sang tố cáo"),
    ("c2_08", 2, "Trâm phượng bị nghi hàng giả", "món trang sức bị soi dấu kiểm định"),
    ("c2_09", 2, "Mật thư gửi nhầm cung điện", "phong thư đóng dấu lạ rơi vào tay"),
    ("c2_10", 2, "Lời đồn tranh sủng vượt bậc", "tin đồn tự ý sửa lịch lật thẻ"),
    ("c2_11", 2, "Kho thuốc bổ thiếu nhân sâm", "hộp sâm thượng hạng bị tráo rễ"),
    ("c2_12", 2, "Đoạn ghi chép sau rèm hoa", "cuốn sổ tay ghi chép các cuộc gặp"),
    ("c2_13", 2, "Vụ ngã cầu đá lúc nửa đêm", "tai nạn nghi có người đẩy xuống nước"),
    ("c2_14", 2, "Đấu khẩu giữa ngự hoa viên", "màn đối đáp nảy lửa trước các phi tần"),
    ("c2_15", 2, "Phe đối lập mua chuộc thị vệ", "đội gác cổng đổi thái độ bất thường"),
    ("c2_16", 2, "Bản vẽ bố cục cung điện lộ", "sơ đồ lối đi bí mật bị sao chép"),
    ("c2_17", 2, "Án mạng nô tỳ giữ bí mật", "người biết chuyện đột ngột mất tích"),

    ("c3_01", 3, "Mật chiếu ép giao phượng ấn", "liên minh dâng sớ ép thoái vị"),
    ("c3_02", 3, "Ngọc tỷ bị tráo mực triện", "dấu ấn trên chiếu chỉ bị nghi giả"),
    ("c3_03", 3, "Binh biến ngầm quanh cổng thành", "đội cấm quân tụ tập sai quy định"),
    ("c3_04", 3, "Hộp độc gửi tới Phượng Nghi Cung", "chiếc hộp gấm kèm lời đe dọa diệt tộc"),
    ("c3_05", 3, "Tấu chương hạch tội ngoại thích", "đồng loạt quan lại dâng sớ đàn hạch"),
    ("c3_06", 3, "Cuộc đảo chính trên bàn yến", "chén rượu độc nhắm vào ngôi đầu"),
    ("c3_07", 3, "Sổ đen liên minh bị tung ra", "danh sách cấu kết bị đọc trước triều"),
    ("c3_08", 3, "Lệnh cấm cung diện rộng bị bẻ", "cửa các cung đồng loạt mở trái lệnh"),
    ("c3_09", 3, "Đêm Huyết Yến mất kiểm soát", "hỗn loạn nổ ra ngay giữa đại tiệc"),
    ("c3_10", 3, "Thái hậu gọi vào điện mật đàm", "cuộc chất vấn sinh tử sau rèm gấm"),
    ("c3_11", 3, "Vụ cháy kho lưu trữ sổ sách", "ngọn lửa thiêu rụi hồ sơ xét phong"),
    ("c3_12", 3, "Phe trung lập đổi phe phút chót", "lá phiếu quyết định bị đảo chiều"),
    ("c3_13", 3, "Ám sát giả danh thị vệ ngự", "kẻ đột nhập mang phù hiệu thân cận"),
    ("c3_14", 3, "Chiếu chỉ phế hậu lan truyền", "bản tin đồn phế truất dán khắp cung"),
    ("c3_15", 3, "Tranh ngôi trực diện trước bệ hạ", "hai phe đối đầu giành quyền chủ trì"),
    ("c3_16", 3, "Hồi chuông định đoạt ngai vàng", "thời khắc cuối cùng chốt ngôi Hoàng hậu"),
]

DRAMA_50_CHUONG: list[dict] = []
for i, (ma, chuong, tieu_de, v) in enumerate(_TINH_HUONG_50):
    scale = 1 if chuong == 1 else (2 if chuong == 2 else 3)
    mo_ta = _MO_TA_MAU[i % len(_MO_TA_MAU)].format(label="{label}", v=v)
    d1 = {"schemes": 10 * scale, "merit": 8 * scale, "reputation": -6 * scale, "scars": 1}
    d2 = {"silver": -20 * scale, "reputation": 6 * scale, "prestige": 6 * scale}
    d3 = {"schemes": 8 * scale, "prestige": 5 * scale}
    bay_bd = {"merit": -12 * scale, "reputation": -10 * scale, "scars": 1}
    DRAMA_50_CHUONG.append(
        _tao_drama(
            ma=ma,
            chuong=chuong,
            tieu_de=f"🎭 {tieu_de}",
            mo_ta=mo_ta,
            d1=d1,
            d2=d2,
            d3=d3,
            bay_ty_le=min(0.55, 0.22 + 0.08 * (scale - 1)),
            bay_bien_dong=bay_bd,
            bay_loi=f"Bẫy phản đòn ({ma}): đối thủ tung chứng cứ ngược khiến ngươi chao đảo!",
            tin_tuc=f"🔥 [Chương {chuong}] {{label}} châm ngòi drama: **{tieu_de}**!" if i % 3 == 0 else None,
        )
    )

DRAMA_THEO_CHUONG: dict[int, list[dict]] = {
    1: [x for x in DRAMA_50_CHUONG if x["chuong"] == 1],
    2: [x for x in DRAMA_50_CHUONG if x["chuong"] == 2],
    3: [x for x in DRAMA_50_CHUONG if x["chuong"] == 3],
}
