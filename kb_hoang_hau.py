# kb_cao.py — Kịch bản bậc cao (Quý phi)

SU_KIEN_CAO_GOC = [
    {
        "ma": "h_01",
        "tieu_de": "🕸️ Tứ bề thọ địch — Sổ đen bị lật trước đại điện",
        "mo_ta": (
            "Chưa kịp dứt lời thỉnh an, {label} đã thấy ba xấp mật tấu đặt chồng lên án kỷ. "
            "Phe đối địch mở cuộc vây hãm có tính toán từng bước."
        ),
        "lua_chon": [
            ("Đưa ngân lượng bịt miệng toàn bộ", {"silver": -90, "schemes": 12}, "{label} ném một chồng ngân phiếu ra giữa sảnh.", "Tạm ém được miệng quan lại nhưng để lộ điểm yếu có thể bị mua chuộc.", "Vây hãm lùi nửa bước, nợ chồng chất.", None, {"ty_le": 0.45, "bien_dong": {"scars": 2, "reputation": -15}, "loi": "Bẫy liên hoàn: kẻ nhận bạc quay sang tố cáo ngươi hối lộ ngay tại chỗ!"}),
            ("Lôi kẻ đứng sau ra chịu trận", {"schemes": 24, "reputation": -10, "scars": 1}, "{label} chỉ thẳng một cánh tay thân tín làm vật tế.", "Thoát án nhưng mất sạch lòng trung thành trong cung.", "Từ nay không ai dám đi cùng ngươi nữa.", "🕸️ {label} tế thân tín để thoát vây hãm — hậu cung rùng mình!", {"ty_le": 0.35, "bien_dong": {"merit": -25, "scars": 1}, "loi": "Bẫy phản cung: thân tín khai ngược lại, làm sụt Công trạng!"}),
            ("Bày trận phản tố ngược cả phe", {"schemes": 30, "scars": 2}, "{label} tung bản sao chép sổ sách của phe đối lập.", "Canh bạc sinh tử — thắng thì lật bàn, thua thì thân bại danh liệt.", "Cả triều đình nín thở chờ kết luận.", "⚔️ {label} mở phản vây giữa đại điện — máu nhuộm bậc thềm!", {"ty_le": 0.50, "bien_dong": {"merit": -35, "reputation": -20, "scars": 2}, "loi": "Bẫy ngụy tạo: chứng cứ bị đánh tráo, ngươi bị quy tội vu khống!"}),
        ],
    },
    {
        "ma": "h_02",
        "tieu_de": "🔥 Đêm Huyết Yến rục rịch",
        "mo_ta": (
            "Tin đồn lan khắp lục cung rằng ngai vị của {label} đang bị dòm ngó bởi nhiều thế lực. "
            "Mỗi tiếng gõ cửa đêm nay đều mang mùi thuốc súng."
        ),
        "lua_chon": [
            ("Mở yến mời phe trung lập", {"silver": -70, "prestige": 28, "reputation": 16}, "Ánh đèn rực sáng suốt đêm, tiếng đàn che lấp toan tính.", "Củng cố thế lực nhưng tốn kém lớn.", "Tạm khóa chặt cửa ngai vàng.", None, None),
            ("Ra tay phủ đầu dằn mặt", {"schemes": 30, "reputation": -14, "scars": 2}, "Nhiều cái tên bị gạch khỏi danh sách dự tiệc.", "Dập tắt mầm mống phản loạn nhưng khiến cả cung căm phẫn.", "Quyền lực đẫm mùi thuốc súng.", "🔥 {label} ra tay phủ đầu trước thềm Huyết Yến — không khí đặc quánh!", {"ty_le": 0.40, "bien_dong": {"merit": -30, "scars": 1}, "loi": "Bẫy binh biến ngầm: phe bị gạch tên liên kết dâng sớ tập thể!"}),
            ("Án binh bất động chờ sơ hở", {"merit": 24, "schemes": 16}, "{label} ngồi yên trên cao, để kẻ khác tự lộ mặt.", "Tiết kiệm tài nguyên nhưng có thể bị đánh bất ngờ.", "Đợi con mồi tự chui vào lưới.", None, None),
        ],
    },
    {
        "ma": "h_03",
        "tieu_de": "🗝️ Chìa khóa hầm lưu trữ bị sao chép",
        "mo_ta": (
            "Hồ sơ xét phong đêm qua có dấu hiệu bị lật mở; {label} nắm giữ chiếc chìa khóa duy nhất "
            "nhưng lại có kẻ mang bản sao đúng lúc."
        ),
        "lua_chon": [
            ("Niêm phong lại cùng thái giám giám sát", {"merit": 32, "reputation": 16}, "{label} chọn minh bạch tuyệt đối trước quần thần.", "Củng cố chính danh, khó bị đánh bật.", "Phe đối lập hụt đòn.", None, None),
            ("Tráo một trang hồ sơ then chốt", {"schemes": 32, "merit": 22, "scars": 2}, "{label} sửa vận mệnh đối thủ trong im lặng.", "Đòn chí mạng nhưng cực kỳ nguy hiểm.", "Chỉ cần sơ suất là thân bại danh liệt.", "🗝️ Hồ sơ xét phong biến động dữ dội quanh {label}!", {"ty_le": 0.45, "bien_dong": {"merit": -35, "reputation": -20, "scars": 2}, "loi": "Bẫy tang chứng: bị phát hiện tráo hồ sơ ngay trước mặt ngự sử!"}),
            ("Bán tin cho phe đối địch", {"silver": 120, "reputation": -16, "scars": 1}, "{label} trục lợi trên hỗn loạn.", "Ngân lượng dồi dào nhưng mất niềm tin.", "Bị cô lập trong hậu cung.", None, None),
        ],
    },
]

def _mo_rong_cao(base: list[dict]) -> list[dict]:
    bien_the = [
        ("ngoại_thích", "🏛️ Ngoại thích dâng sớ ép hôn phối", "Triều thần nhắc lại mối hôn sự cũ để thử lòng trung thành của {label}."),
        ("ngân_khố", "💰 Sổ chi tiêu lục cung bị kiểm toán", "Khoản bạc ban thưởng của cung {label} bỗng bị đem ra đối chất công khai."),
        ("ám_tiễn", "🏹 Mũi tên cảnh cáo găm trước cổng điện", "Bình minh lên, tấm lụa mang mật ngữ ghim chặt trên cột điện của {label}."),
        ("đổi_phe", "🎭 Cánh tay phải nhận thư mời sang phe khác", "Tin mật báo rằng tâm phúc của {label} đang dao động trước lời hứa phong tước."),
    ]
    out = list(base)
    for tag, title, desc in bien_the:
        src = base[len(out) % len(base)]
        out.append({
            "ma": f"h_var_{tag}",
            "tieu_de": title,
            "mo_ta": desc + " " + src["mo_ta"],
            "lua_chon": src["lua_chon"],
        })
    return out

SU_KIEN_CAO = _mo_rong_cao(SU_KIEN_CAO_GOC)
