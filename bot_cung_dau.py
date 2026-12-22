import asyncio
import json
import os
import random
import time
from typing import Dict, Any, Optional

import discord
from discord import app_commands
from aiohttp import web, ClientSession

DATA_FILE = "cung_dau_data.json"
NEWS_CHANNEL_NAME = "tin-tuc-cung-dinh"

# Cooldown để thấp cho dễ chơi/test liên tục; mở server thật có thể tăng lại
EVENT_INTERVAL_MIN = 90        # 1.5 phút
EVENT_INTERVAL_MAX = 180       # 3 phút
CONTINUE_COOLDOWN = 0          # 0s = bấm lượt kế liên tục không cần chờ
RUMOR_COOLDOWN = 0             # 0s = /muu-hai liên tục
THINHAN_COOLDOWN = 15          # 15s (bản gốc 12 tiếng: 60 * 60 * 12)

RANKS = [
    ("Cung nữ", 0),
    ("Thường tại", 50),
    ("Tài nhân", 120),
    ("Chiêu nghi", 220),
    ("Quý phi", 350),
]

RULES_TEXT = (
    "📜 **CHIẾU CÁO HẬU CUNG — LUẬT CHƠI**\n"
    "1. **Nhập cung & Đặt tên:** `/nhap-cung` (đổi tên bằng `/doi-ten`). Mọi lựa chọn đều ghi **Hậu quả** vào sổ đen.\n"
    "2. **Chơi liên tục:** Xong cảnh có nút **Lượt kế** / **Vào Chương 2**, hoặc dùng `/di-tiep`.\n"
    "3. **Đâm sau lưng:** `/muu-hai` tag thẳng người chơi khác để họ tự chọn lật kèo, đút lót hay chịu nhục.\n"
    "4. **Xem hồ sơ & hậu quả:** `/trang-thai`, `/thinhan`, `/luat`."
)

STAT_LABELS = {
    "silver": "Ngân lượng",
    "merit": "Công trạng",
    "reputation": "Danh tiếng",
    "schemes": "Tâm kế",
    "prestige": "Uy vọng",
    "scars": "Vết nhơ",
}

FLAG_LABELS = {
    "mat_chung_boc_gam": "Mật chứng bọc gấm",
    "dong_minh_thuong_thu": "Đồng minh nhà Thượng thư",
    "the_mien_tu": "Thẻ miễn tử",
}

def default_data() -> Dict[str, Any]:
    return {
        "empress_id": None,
        "empress_shield": 100,
        "reign_count": 0,
        "players": {},
        "rumors": [],
    }

def load_data() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        return default_data()
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data: Dict[str, Any]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def ensure_player(data: Dict[str, Any], user_id: int, default_name: Optional[str] = None) -> Dict[str, Any]:
    key = str(user_id)
    if key not in data["players"]:
        data["players"][key] = {
            "name": default_name or "Vô danh tú nữ",
            "silver": 100,
            "merit": 0,
            "reputation": 50,
            "schemes": 20,
            "prestige": 20,
            "last_thinhan": 0,
            "last_rumor": 0,
            "last_ulti": 0,
            "last_online_event": 0,
            "chapter": 1,
            "route": "Chưa rõ",
            "flags": [],
            "scars": 0,
            "history": [],
        }
    else:
        p = data["players"][key]
        p.setdefault("name", default_name or "Vô danh tú nữ")
        p.setdefault("last_ulti", 0)
        p.setdefault("last_online_event", 0)
        p.setdefault("chapter", 1)
        p.setdefault("route", "Chưa rõ")
        p.setdefault("flags", [])
        p.setdefault("scars", 0)
        p.setdefault("history", [])
    return data["players"][key]

def format_flags(flags: list[str]) -> str:
    return ", ".join(FLAG_LABELS.get(f, f) for f in flags)

def record_consequence(p: Dict[str, Any], title: str, consequence: str) -> None:
    p.setdefault("history", [])
    p["history"].append(f"{title}: {consequence}")
    p["history"] = p["history"][-6:]

def apply_deltas(p: Dict[str, Any], deltas: Dict[str, int]) -> str:
    parts = []
    for k, v in deltas.items():
        if v == 0:
            continue
        p[k] = p.get(k, 0) + v
        if k == "reputation":
            p[k] = max(0, min(100, p[k]))
        else:
            p[k] = max(0, p[k])
        sign = "+" if v > 0 else ""
        parts.append(f"{sign}{v} {STAT_LABELS.get(k, k)}")
    return ", ".join(parts) if parts else "Không đổi"

def get_rank(merit: int) -> str:
    current = RANKS[0][0]
    for name, req in RANKS:
        if merit >= req:
            current = name
    return current

def next_rank_info(merit: int) -> Optional[tuple[str, int]]:
    for name, req in RANKS:
        if merit < req:
            return (name, req)
    return None

def player_label(user_id: int) -> str:
    p = bot.data["players"].get(str(user_id), {})
    char_name = p.get("name", "Vô danh tú nữ")
    return f"**{char_name}** (<@{user_id}>)"

async def post_news(guild: Optional[discord.Guild], text: str) -> None:
    if not guild:
        return
    channel = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
    if channel:
        await channel.send(f"📰 {text}")

class CungDauBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.data = load_data()

    async def setup_hook(self):
        await self.tree.sync()

bot = CungDauBot()

# ---------------- SỰ KIỆN CÓ HẬU QUẢ RÕ RÀNG ----------------
ONLINE_EVENTS = [
    {
        "title": "🍵 Trà ngự có mùi lạ",
        "desc": "Hoàng thượng nhấp một ngụm rồi khựng lại, ánh mắt quét qua {label}: *\"Hương vị hôm nay… sao lại gắt đến thế?\"*",
        "choices": [
            (
                "Đổ vấy cho nô tỳ mới",
                {"schemes": 14, "reputation": -8, "silver": 20, "scars": 1},
                "Nô tỳ bị lôi đi, còn ngươi mỉm cười nhạt giữa cơn bão.",
                "Tạo được phe cánh ngầm nhưng mang tiếng tàn nhẫn; các cung nữ khác bắt đầu dè chừng, dễ bị phản cung về sau.",
                "Cả điện xì xào — ngươi thắng ván này nhưng nợ một món máu.",
                "🍵 Sau chén trà lạ, {label} đẩy tội cho nô tỳ — hậu cung bắt đầu rỉ tai nhau.",
            ),
            (
                "Quỳ nhận lỗi thay người khác",
                {"merit": 16, "reputation": 10, "silver": -15},
                "Ngươi cúi đầu nhận phần trách nhiệm trước mặt mọi người.",
                "Được tiếng nhân hậu nhưng hao ngân lượng; kẻ thù nhìn thấy điểm yếu của ngươi và sẽ còn ép thêm.",
                "Tên tuổi sáng lên, song túi tiền vơi đi.",
                None,
            ),
            (
                "Nếm thử trước mặt bệ hạ",
                {"prestige": 14, "reputation": 6, "silver": 10, "scars": 1},
                "Ngươi nâng chén tự nếm trước sự nín thở của cả điện.",
                "Khí chất bùng nổ nhưng mạo hiểm tính mạng; nếu có kẻ muốn ám sát, ngươi vừa tự đứng ra làm bia.",
                "Sóng gió tạm lắng, nhưng tầm ngắm đã khóa chặt.",
                None,
            ),
        ],
    },
    {
        "title": "🕯️ Tiếng cười sau bình phong",
        "desc": "{label} đi ngang hành lang thì nghe tiếng hai phi tần chế giễu xuất thân của mình không chút kiêng nể.",
        "choices": [
            (
                "Vén rèm châm chọc lại",
                {"schemes": 12, "reputation": -6, "silver": 10, "scars": 1},
                "Lời qua tiếng lại nảy lửa ngay giữa hành lang.",
                "Mất bớt vẻ đoan trang nhưng lập chiến tuyến rõ ràng; từ nay đi đâu cũng có người chực soi mói.",
                "Danh dự xước nhẹ, thù hận kết chặt.",
                "🔥 {label} vén rèm đấu khẩu giữa hành lang — phe phái bắt đầu lộ mặt.",
            ),
            (
                "Ghi sổ đen, tung tin sau",
                {"schemes": 18, "silver": 15, "reputation": -4},
                "Ngươi mỉm cười lùi bước, ghi từng cái tên vào trí nhớ.",
                "Tích được vốn liếng mưu kế, nhưng nếu lộ tay sẽ bị quy tội đứng sau giật dây.",
                "Im lặng tích độc, chờ ngày phản đòn.",
                None,
            ),
            (
                "Giả điếc, gom ngân lượng lập thế",
                {"merit": 10, "silver": 28, "reputation": 4},
                "Ngươi coi như không nghe thấy, lặng lẽ thu xếp phần mình.",
                "Giữ được an toàn ngắn hạn, nhưng phe mạnh tưởng ngươi nhu nhược nên sẽ lấn tới.",
                "Túi dày thêm, uy thế chưa kịp bật.",
                None,
            ),
        ],
    },
]

RANDOM_EVENTS_BY_TIER = {
    "low": [
        {
            "title": "🧹 Bị Ma ma lôi ra làm bia đỡ đạn",
            "desc": "Dung Ma Ma ném khay vỡ trước mặt {label}: *\"Có kẻ làm hỏng đồ ngự — lấy ngươi ra làm gương!\"*",
            "choices": [
                (
                    "Cắn răng chịu phạt, giữ miệng",
                    {"merit": 12, "reputation": 6, "silver": -15},
                    "Đòn roi giáng xuống nhưng ngươi không hé nửa lời.",
                    "Giữ được tiếng ngoan hiền, song mất ngân lượng thuốc thang và bị coi là dễ bắt nạt.",
                    "Đau xác, lòng dạ cứng thêm.",
                    None,
                ),
                (
                    "Chỉ thẳng kẻ giật dây",
                    {"schemes": 14, "reputation": -10, "silver": 10, "scars": 1},
                    "Ngươi tố cáo ngay giữa sân điện.",
                    "Chưa đủ chứng cứ nên dễ bị phản pháo; kẻ bị chỉ mặt sẽ ghi hận tới cùng.",
                    "Canh bạc lật mặt đầy rủi ro.",
                    "⚡ {label} dám chỉ mặt kẻ giật dây trước mặt Ma ma!",
                ),
                (
                    "Đút lót thái giám dẫn đường",
                    {"silver": -25, "prestige": 10, "merit": 8},
                    "Một nén bạc trượt gọn vào tay áo người dẫn chuyện.",
                    "Thoát án nhanh nhưng tạo thói quen mua chuộc; nếu sổ sách bị soi, ngươi là người đầu tiên rụng.",
                    "Êm chuyện trước mắt, nợ ân tình ngầm.",
                    None,
                ),
            ],
        },
    ],
    "mid": [
        {
            "title": "🌙 THÁNH CHỈ: LẬT THẺ THỊ TẨM!",
            "desc": "Đèn lồng đỏ rực trước điện {label}, xa xa vang tiếng chén ngọc vỡ tan của phe đối địch.",
            "choices": [
                (
                    "Xuất cung rạng rỡ, dẫm dư luận",
                    {"merit": 38, "silver": 65, "reputation": 8, "scars": 1},
                    "Ngươi bước ra giữa ánh đuốc trong sự ghen tị đỏ mắt.",
                    "Thăng tiến vượt bậc nhưng kéo theo làn sóng mưu hại và tin đồn dồn dập.",
                    "Đứng ở tâm bão sủng ái.",
                    "🌙 Đêm nay {label} được lật thẻ thị tẩm — cả hậu cung dậy sóng!",
                ),
                (
                    "Nhường cơ hội lấy lòng Thái hậu",
                    {"prestige": 24, "reputation": 16, "silver": 15},
                    "Ngươi khéo léo dâng lời chúc an khang thay vì tranh giành.",
                    "Có chỗ dựa lớn nhưng chậm bước thăng bậc so với kẻ dám liều.",
                    "Đổi sủng ái nhất thời lấy thế lực lâu dài.",
                    None,
                ),
                (
                    "Cáo bệnh gài bẫy kẻ dò la",
                    {"schemes": 20, "reputation": -6, "silver": 20, "scars": 1},
                    "Cửa cung khép hờ, ánh nến lay động sau rèm.",
                    "Nắm được mưu kế nhưng mang tiếng kiêu ngạo; Hoàng thượng có thể nguôi lạnh vì vắng mặt.",
                    "Tự giăng lưới, chờ con mồi.",
                    None,
                ),
            ],
        },
    ],
    "high": [
        {
            "title": "👑 Mật tấu chấn động triều đình",
            "desc": "Giấy triệu tập gấp gửi tới {label}: có kẻ tố cáo gia tộc ngươi đang thao túng ngầm các cửa quan.",
            "choices": [
                (
                    "Nộp sổ sách, xin giảm bổng",
                    {"reputation": 22, "prestige": 16, "silver": -45},
                    "Ngươi chủ động hạ thấp thế lực trước mặt bệ hạ.",
                    "Giữ được đầu nhưng mất bớt quyền kiểm soát; phe đối địch sẽ thừa cơ lấn sân.",
                    "Lùi để giữ ngai.",
                    "👑 {label} tự giảm bổng lộc để dập mật tấu — thế cục hậu cung đổi chiều.",
                ),
                (
                    "Mua chuộc ngự sử đổi giọng",
                    {"silver": -85, "schemes": 28, "merit": 15, "scars": 1},
                    "Bản tấu được sửa lại từng chữ trong đêm.",
                    "Thoát hiểm ngoạn mục nhưng để lại vết nhơ tham nhũng; chỉ cần một lần sơ sảy là sụp đổ.",
                    "Công lý bị bẻ cong, hậu họa nằm vùng.",
                    None,
                ),
                (
                    "Thách thức điều tra trực diện",
                    {"merit": 34, "schemes": 12, "reputation": -12, "scars": 1},
                    "Ngươi ngẩng cao đầu giữa triều thần.",
                    "Uy lực tăng mạnh nhưng đẩy toàn bộ phe phản đối vào thế tử chiến.",
                    "Không còn đường lui.",
                    None,
                ),
            ],
        },
    ],
}

def build_chapter2_embed(user_id: int) -> discord.Embed:
    p = ensure_player(bot.data, user_id)
    bonus = "\n*🗡️ Mật chứng bọc gấm nóng rực trong tay — đủ sức lật bàn.*" if "mat_chung_boc_gam" in p.get("flags", []) else ""
    return discord.Embed(
        title="🍵 CHƯƠNG 2: CHÉN TRÀ ĐỘC TẠI NGỰ HOA VIÊN",
        description=(
            f"{player_label(user_id)} nấp sau bụi trúc, thấy **Quý phi** sai người pha độc vào trà dâng Hoàng thượng. "
            f"Một cành khô gãy *\"rắc\"*…{bonus}\n\n**Ngươi chọn hướng nào?**"
        ),
        color=discord.Color.dark_purple(),
    )

def build_consequence_embed(user_id: int, title: str, choice_label: str, scene: str, consequence: str, aftermath: str, deltas_str: str) -> discord.Embed:
    return discord.Embed(
        title=f"📌 Hậu quả — {title}",
        description=(
            f"{player_label(user_id)} chọn: **{choice_label}**\n"
            f"*{scene}*\n\n"
            f"**⚠️ Hậu quả:** {consequence}\n"
            f"**🕯️ Hệ lụy:** {aftermath}\n"
            f"**📊 Biến động:** {deltas_str}"
        ),
        color=discord.Color.gold(),
    )

class NextTurnView(discord.ui.View):
    def __init__(self, user_id: int, next_chapter_ready: bool = False):
        super().__init__(timeout=300)
        self.user_id = user_id
        if next_chapter_ready:
            btn = discord.ui.Button(label="📜 Vào Chương 2 ngay", style=discord.ButtonStyle.success)
            btn.callback = self.open_ch2
            self.add_item(btn)

    async def _check_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lượt của người khác!", ephemeral=True)
            return False
        return True

    async def open_ch2(self, interaction: discord.Interaction):
        if not await self._check_owner(interaction):
            return
        await interaction.response.send_message(embed=build_chapter2_embed(self.user_id), view=Chapter2View(self.user_id))

    @discord.ui.button(label="⚡ Chơi tiếp lượt kế", style=discord.ButtonStyle.primary)
    async def play_next(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        now = time.time()
        remain = int(CONTINUE_COOLDOWN - (now - p.get("last_online_event", 0)))
        if remain > 0:
            await interaction.response.send_message(f"⏳ Đợi **{remain}s** rồi bấm tiếp nhé.", ephemeral=True)
            return
        p["last_online_event"] = now
        save_data(bot.data)

        ev = random.choice(ONLINE_EVENTS)
        embed = discord.Embed(title=ev["title"], description=ev["desc"].format(label=player_label(self.user_id)), color=discord.Color.teal())
        await interaction.response.send_message(content=f"⚡ {interaction.user.mention}, biến cố mới nối tiếp!", embed=embed, view=RandomEventView(self.user_id, ev))

class Chapter1View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    async def _check_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return False
        return True

    async def _resolve(self, interaction: discord.Interaction, label: str, route: str, deltas: Dict[str, int], scene: str, consequence: str, aftermath: str, flag: Optional[str], news: str):
        p = ensure_player(bot.data, self.user_id)
        p["route"] = route
        p["chapter"] = 2
        if flag and flag not in p["flags"]:
            p["flags"].append(flag)
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 1", consequence)
        save_data(bot.data)

        embed = build_consequence_embed(self.user_id, f"Chương 1 ({route})", label, scene, consequence, aftermath, deltas_str)
        await interaction.response.edit_message(embed=embed, view=None)
        await post_news(interaction.guild, news.format(label=player_label(self.user_id)))
        await interaction.followup.send(
            content=f"➡️ {interaction.user.mention} chọn hướng đi tiếp:",
            view=NextTurnView(self.user_id, next_chapter_ready=(p["merit"] >= 30)),
        )

    @discord.ui.button(label="A. Nhận túi gấm & gài bẫy", style=discord.ButtonStyle.danger)
    async def opt_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        await self._resolve(
            interaction,
            "A. Nhận túi gấm & gài bẫy",
            "Tâm cơ / Quyền thần",
            {"silver": 50, "schemes": 15, "reputation": -10, "scars": 1},
            "Ngươi lén bỏ túi gấm vào hành lý tiểu thư nhà Thượng thư; sáng hôm sau nàng bị giải đi.",
            "Có ngân lượng và mưu kế đầu tay, nhưng mang vết nhơ hãm hại; gia tộc Thượng thư sẽ coi ngươi là gai trong mắt.",
            "Hoàng hậu hài lòng tạm thời, nhưng hậu cung đã có thêm một kẻ thề trả thù.",
            None,
            "🌑 {label} mở màn nhập cung bằng đòn gài bẫy — tiếng oán hận vang khắp hậu cung!",
        )

    @discord.ui.button(label="B. Cảnh báo tiểu thư kia", style=discord.ButtonStyle.success)
    async def opt_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        await self._resolve(
            interaction,
            "B. Cảnh báo tiểu thư kia",
            "Nghĩa khí / Liên minh",
            {"prestige": 20, "reputation": 15},
            "Ngươi báo trước cho tiểu thư nhà Thượng thư thoát nạn.",
            "Giữ được danh tiếng và uy vọng, nhưng Hoàng hậu đã ghi tên ngươi vào sổ đen — các lần thỉnh an sau dễ bị soi mói.",
            "Có đồng minh danh giá, đổi lại là áp lực từ chính cung.",
            "dong_minh_thuong_thu",
            "🪷 {label} chọn đứng về phía chính nghĩa, vô tình chọc giận phe cầm quyền.",
        )

    @discord.ui.button(label="C. Giấu làm mật chứng riêng", style=discord.ButtonStyle.primary)
    async def opt_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        await self._resolve(
            interaction,
            "C. Giấu làm mật chứng riêng",
            "Kẻ săn mồi / Hắc hóa",
            {"schemes": 10, "prestige": 10, "scars": 1},
            "Ngươi giấu kín túi gấm vào đáy hộp gỗ.",
            "Nắm át chủ bài nhưng không có phe nào thật lòng tin tưởng; nếu để lộ vật này, cả hai phe đều muốn diệt khẩu ngươi.",
            "Đứng giữa lằn ranh sinh tử.",
            "mat_chung_boc_gam",
            "🗡️ Một mật chứng bí ẩn vừa lọt vào tay {label}.",
        )

class Chapter2View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    async def _check_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="1. Lao ra cứu giá", style=discord.ButtonStyle.danger)
    async def ch2_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if random.random() < 0.55:
            deltas = {"merit": 40, "reputation": 15}
            scene = "Thị vệ ập tới kịp lúc, âm mưu bị phanh phui."
            cons = "Lập đại công nhưng trở thành mục tiêu ám sát số 1 của phe Quý phi."
            after = "Ánh hào quang đi kèm vô số lưỡi dao trong bóng tối."
            news = f"👑 {player_label(self.user_id)} cứu giá thành công tại Ngự Hoa Viên!"
        else:
            deltas = {"reputation": -15, "silver": -30, "scars": 1}
            scene = "Quý phi đảo ngược tình thế, vu ngươi là kẻ đồng lõa."
            cons = "Mất ngân lượng, mất danh tiếng và mang vết nhơ; từ nay lời bào chữa của ngươi kém trọng lượng."
            after = "Suýt mất mạng vì một bước lao ra thiếu tính toán."
            news = f"⛓️ {player_label(self.user_id)} bị vu oan ngược sau biến cố hồ sen!"
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 2", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "1. Lao ra cứu giá", scene, cons, after, deltas_str), view=None)
        await post_news(interaction.guild, news)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="2. Mật báo Thái hậu", style=discord.ButtonStyle.success)
    async def ch2_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if "the_mien_tu" not in p["flags"]:
            p["flags"].append("the_mien_tu")
        deltas = {"silver": 80}
        cons = "Nhận Thẻ miễn tử và ngân lượng, nhưng mang nợ ân tình Thái hậu — về sau khó tự quyết định số phận."
        after = "An toàn tạm thời, dây mơ rễ má ngày càng chặt."
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 2", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "2. Mật báo Thái hậu", "Ngươi trình báo kín trong đêm.", cons, after, deltas_str), view=None)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="3. Uy hiếp Quý phi", style=discord.ButtonStyle.primary)
    async def ch2_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if p["schemes"] >= 35:
            deltas = {"silver": 120, "schemes": 20, "scars": 1}
            scene = "Quý phi cắn răng giao vàng để giữ thể diện."
            cons = "Ăn đậm ngân lượng và tâm kế, nhưng ký giao kèo máu — nếu sơ hở sẽ bị thanh trừng không báo trước."
            after = "Tiền vào túi, oán khắc vào xương."
            news = "💰 Một thế lực ngầm vừa ép Quý phi phải nhả vàng bịt miệng!"
        else:
            deltas = {"reputation": -20, "scars": 1}
            scene = "Tâm kế chưa đủ sâu, ngươi bị Quý phi phản đòn ngay tại chỗ."
            cons = "Mất sạch uy tín trước mặt người hầu và bị tung tin xấu khắp cung."
            after = "Chơi dao đứt tay, hậu cung cười nhạo."
            news = None
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 2", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "3. Uy hiếp Quý phi", scene, cons, after, deltas_str), view=None)
        if news:
            await post_news(interaction.guild, news)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

class RandomEventView(discord.ui.View):
    def __init__(self, target_id: int, event_data: dict):
        super().__init__(timeout=600)
        self.target_id = target_id
        self.event_data = event_data

        for idx, ch in enumerate(event_data["choices"]):
            btn = discord.ui.Button(
                label=ch[0][:80],
                style=[discord.ButtonStyle.primary, discord.ButtonStyle.success, discord.ButtonStyle.danger][idx % 3],
                custom_id=f"sk_{target_id}_{idx}_{int(time.time() * 1000)}",
            )
            btn.callback = self._make_callback(ch)
            self.add_item(btn)

    def _make_callback(self, choice):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.target_id:
                await interaction.response.send_message("Sự kiện này dành cho người chơi khác!", ephemeral=True)
                return
            label_text, deltas, scene, cons, after, news = choice
            p = ensure_player(bot.data, self.target_id)
            deltas_str = apply_deltas(p, deltas)
            record_consequence(p, self.event_data["title"], cons)
            save_data(bot.data)

            embed = build_consequence_embed(self.target_id, self.event_data["title"], label_text, scene, cons, after, deltas_str)
            await interaction.response.edit_message(embed=embed, view=None)
            if news:
                await post_news(interaction.guild, news.format(label=player_label(self.target_id)))
            if p["scars"] >= 3:
                await post_news(interaction.guild, f"🔥 {player_label(self.target_id)} đã tích đủ **3 vết nhơ** — cả hậu cung đang chờ ngày ngã ngựa!")
            await interaction.followup.send(
                content=f"➡️ {interaction.user.mention} muốn đi tiếp không?",
                view=NextTurnView(self.target_id, next_chapter_ready=(p["chapter"] == 2 and p["merit"] >= 30)),
            )
        return callback

class SabotageResponseView(discord.ui.View):
    def __init__(self, attacker_id: int, target_id: int, scheme_text: str):
        super().__init__(timeout=600)
        self.attacker_id = attacker_id
        self.target_id = target_id
        self.scheme_text = scheme_text

    async def _check_target(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Chỉ nạn nhân được tag mới có thể chọn!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="⚖️ Phản đòn lật kèo (40 ngân lượng)", style=discord.ButtonStyle.danger)
    async def counter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        atk = ensure_player(bot.data, self.attacker_id)
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 40:
            await interaction.response.send_message("Không đủ 40 ngân lượng!", ephemeral=True)
            return
        tgt["silver"] -= 40
        chance = min(0.75, max(0.3, (tgt["schemes"] + tgt["prestige"]) / 140))
        if random.random() < chance:
            apply_deltas(atk, {"reputation": -15, "scars": 1})
            apply_deltas(tgt, {"reputation": 10})
            cons = f"Lật kèo thành công; {player_label(self.attacker_id)} mất danh tiếng và mang vết nhơ (thù hận bùng phát)."
            msg = f"🔄 **LẬT KÈO!** {player_label(self.target_id)} vạch mặt {player_label(self.attacker_id)} (-15 Danh tiếng, +1 Vết nhơ)!"
        else:
            apply_deltas(tgt, {"reputation": -10, "scars": 1})
            cons = f"Phản đòn thất bại; {player_label(self.attacker_id)} càng đắc ý và dồn ép thêm."
            msg = f"❌ **Phản đòn thất bại!** {player_label(self.target_id)} -10 Danh tiếng, +1 Vết nhơ."
        record_consequence(tgt, "Đối đầu mưu hại", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="⚔️ Hậu quả đối đầu", description=f"{msg}\n**⚠️ Hậu quả:** {cons}", color=discord.Color.red()), view=None)
        await post_news(interaction.guild, msg)

    @discord.ui.button(label="💰 Đút lót ém nhẹm (30 ngân lượng)", style=discord.ButtonStyle.primary)
    async def bribe(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 30:
            await interaction.response.send_message("Không đủ 30 ngân lượng!", ephemeral=True)
            return
        tgt["silver"] -= 30
        cons = "Mất ngân lượng bịt miệng; chưa giải quyết gốc rễ nên dễ bị tống tiền lần sau."
        record_consequence(tgt, "Đối đầu mưu hại", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="🤫 Hậu quả đút lót", description=f"{player_label(self.target_id)} tốn 30 ngân lượng.\n**⚠️ Hậu quả:** {cons}", color=discord.Color.blurple()), view=None)

    @discord.ui.button(label="😢 Nhẫn nhịn chịu nhục", style=discord.ButtonStyle.secondary)
    async def endure(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        tgt = ensure_player(bot.data, self.target_id)
        atk = ensure_player(bot.data, self.attacker_id)
        apply_deltas(tgt, {"reputation": -12, "schemes": 8, "scars": 1})
        apply_deltas(atk, {"merit": 10})
        cons = "Chịu thiệt trước mắt, tăng tâm kế để chờ ngày trả đũa; phe đối thủ được đà lấn tới."
        record_consequence(tgt, "Đối đầu mưu hại", cons)
        save_data(bot.data)
        msg = f"🌧️ {player_label(self.target_id)} chịu nhục trước {player_label(self.attacker_id)} (-12 Danh tiếng, +8 Tâm kế, +1 Vết nhơ)."
        await interaction.response.edit_message(embed=discord.Embed(title="🌧️ Hậu quả nhẫn nhịn", description=f"{msg}\n**⚠️ Hậu quả:** {cons}", color=discord.Color.dark_grey()), view=None)
        await post_news(interaction.guild, msg)

# ---------------- SLASH COMMANDS ----------------
@bot.tree.command(name="luat", description="Xem luật chơi giả lập cung đấu")
async def luat_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(RULES_TEXT)

@bot.tree.command(name="nhap-cung", description="Đăng ký nhân vật vào cung & bắt đầu/tiếp tục cốt truyện")
async def nhap_cung(interaction: discord.Interaction, ten_nhan_vat: Optional[str] = None):
    p = ensure_player(bot.data, interaction.user.id, default_name=ten_nhan_vat[:32] if ten_nhan_vat else interaction.user.display_name)
    if ten_nhan_vat:
        p["name"] = ten_nhan_vat[:32]
    save_data(bot.data)

    if p["chapter"] == 1:
        embed = discord.Embed(
            title="📜 CHƯƠNG 1: ĐÊM TUYỂN TÚ",
            description=(
                f"Chào mừng **{p['name']}** ({interaction.user.mention}) bước chân vào Tử Cấm Thành!\n\n"
                "*Một ma ma thân cận của Hoàng hậu lén dúi vào tay ngươi chiếc túi gấm, bảo hãy bỏ vào hành lý tiểu thư nhà Thượng thư.*\n\n**Ngươi chọn hướng nào?**"
            ),
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed, view=Chapter1View(interaction.user.id))
    elif p["chapter"] == 2 and p["merit"] >= 30:
        await interaction.response.send_message(embed=build_chapter2_embed(interaction.user.id), view=Chapter2View(interaction.user.id))
    else:
        await interaction.response.send_message(
            f"✨ **{p['name']}** ({interaction.user.mention}) đang ở Chương {p['chapter']} | Nhánh: **{p['route']}** | Vết nhơ: **{p['scars']}**.",
            view=NextTurnView(interaction.user.id, next_chapter_ready=(p["chapter"] == 2 and p["merit"] >= 30)),
        )

@bot.tree.command(name="doi-ten", description="Đổi tên nhân vật trong game")
async def doi_ten(interaction: discord.Interaction, ten_moi: str):
    p = ensure_player(bot.data, interaction.user.id)
    p["name"] = ten_moi[:32]
    save_data(bot.data)
    await interaction.response.send_message(f"🪪 Đã đổi tên nhân vật của {interaction.user.mention} thành **{p['name']}**.")

@bot.tree.command(name="di-tiep", description="Chơi tiếp ngay khi đang online")
async def di_tiep(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id, default_name=interaction.user.display_name)
    now = time.time()
    remain = int(CONTINUE_COOLDOWN - (now - p.get("last_online_event", 0)))
    if remain > 0:
        await interaction.response.send_message(f"⏳ Đợi **{remain}s** rồi thử lại.", ephemeral=True)
        return
    p["last_online_event"] = now
    save_data(bot.data)

    if p["chapter"] == 2 and p["merit"] >= 30:
        await interaction.response.send_message(embed=build_chapter2_embed(interaction.user.id), view=Chapter2View(interaction.user.id))
        return

    ev = random.choice(ONLINE_EVENTS)
    embed = discord.Embed(title=ev["title"], description=ev["desc"].format(label=player_label(interaction.user.id)), color=discord.Color.teal())
    await interaction.response.send_message(content=f"⚡ {interaction.user.mention}, biến cố mới!", embed=embed, view=RandomEventView(interaction.user.id, ev))

@bot.tree.command(name="muu-hai", description="Đổ oan / gài bẫy người chơi khác cùng server")
async def muu_hai(interaction: discord.Interaction, muc_tieu: discord.Member, noi_dung: str):
    if muc_tieu.id == interaction.user.id:
        await interaction.response.send_message("Không thể tự mưu hại chính mình!", ephemeral=True)
        return
    atk = ensure_player(bot.data, interaction.user.id)
    ensure_player(bot.data, muc_tieu.id, default_name=muc_tieu.display_name)
    now = time.time()
    if now - atk["last_rumor"] < RUMOR_COOLDOWN:
        await interaction.response.send_message(f"⏳ Chờ {int(RUMOR_COOLDOWN - (now - atk['last_rumor']))}s.", ephemeral=True)
        return
    atk["last_rumor"] = now
    save_data(bot.data)

    embed = discord.Embed(
        title="🐍 CÓ BIẾN! BỊ ĐỔ OAN GIỮA HẬU CUNG",
        description=f"{player_label(interaction.user.id)} gài bẫy {player_label(muc_tieu.id)}:\n> *\"{noi_dung[:200]}\"*\n\n{muc_tieu.mention}, chọn cách đối phó:",
        color=discord.Color.dark_red(),
    )
    await interaction.response.send_message(content=f"🚨 {muc_tieu.mention}!", embed=embed, view=SabotageResponseView(interaction.user.id, muc_tieu.id, noi_dung))
    await post_news(interaction.guild, f"🐍 Sóng gió nổi lên: {player_label(interaction.user.id)} vừa chĩa mũi dùi vào {player_label(muc_tieu.id)}!")

@bot.tree.command(name="trang-thai", description="Xem chỉ số nhân vật và hậu quả đã ghi")
async def trang_thai(interaction: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    target = nguoi_choi or interaction.user
    p = ensure_player(bot.data, target.id, default_name=target.display_name)
    save_data(bot.data)
    nxt = next_rank_info(p["merit"])
    nxt_str = f"{nxt[0]} ({nxt[1]} công)" if nxt else "Đã chạm đỉnh"
    embed = discord.Embed(title=f"Hồ sơ: {p['name']} ({target.display_name})", color=discord.Color.purple())
    embed.add_field(name="Chức vị", value=get_rank(p["merit"]), inline=True)
    embed.add_field(name="Bậc kế tiếp", value=nxt_str, inline=True)
    embed.add_field(name="Ngân lượng", value=str(p["silver"]), inline=True)
    embed.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    embed.add_field(name="Danh tiếng", value=str(p["reputation"]), inline=True)
    embed.add_field(name="Tâm kế / Uy vọng", value=f"{p['schemes']} / {p['prestige']}", inline=True)
    embed.add_field(name="Vết nhơ", value=str(p["scars"]), inline=True)
    embed.add_field(name="Cốt truyện", value=f"Chương {p['chapter']} — {p['route']}", inline=False)
    if p["flags"]:
        embed.add_field(name="Vật phẩm ẩn", value=format_flags(p["flags"]), inline=False)
    if p["history"]:
        embed.add_field(name="Sổ hậu quả gần đây", value="\n".join(f"• {h}" for h in p["history"][-3:])[:1000], inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="thinhan", description="Thỉnh an nhận ngân lượng & công trạng")
async def thinhan(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id)
    now = time.time()
    if now - p["last_thinhan"] < THINHAN_COOLDOWN:
        remain = int(THINHAN_COOLDOWN - (now - p["last_thinhan"]))
        await interaction.response.send_message(f"⏳ Thử lại sau **{remain}s**.", ephemeral=True)
        return
    p["last_thinhan"] = now
    silver_gain = random.randint(25, 50)
    merit_gain = random.randint(15, 30)
    apply_deltas(p, {"silver": silver_gain, "merit": merit_gain, "schemes": random.randint(2, 6), "prestige": random.randint(2, 6)})
    save_data(bot.data)
    await interaction.response.send_message(
        f"🪷 {player_label(interaction.user.id)} thỉnh an: **+{silver_gain} ngân lượng**, **+{merit_gain} công trạng**.",
        view=NextTurnView(interaction.user.id, next_chapter_ready=(p["chapter"] == 2 and p["merit"] >= 30)),
    )

# ---------------- VÒNG LẶP SỰ KIỆN NGẪU NHIÊN ----------------
async def random_event_loop():
    await bot.wait_until_ready()
    while not bot.is_closed():
        await asyncio.sleep(random.randint(EVENT_INTERVAL_MIN, EVENT_INTERVAL_MAX))
        if not bot.data["players"]:
            continue
        target_id_str = random.choice(list(bot.data["players"].keys()))
        target_id = int(target_id_str)
        p = bot.data["players"][target_id_str]
        merit = p.get("merit", 0)
        tier = "high" if (bot.data.get("empress_id") == target_id_str or merit >= 220) else ("mid" if merit >= 80 else "low")
        event_data = random.choice(RANDOM_EVENTS_BY_TIER[tier])
        for guild in bot.guilds:
            channel = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
            if channel:
                embed = discord.Embed(title=event_data["title"], description=event_data["desc"].format(label=player_label(target_id)), color=discord.Color.gold())
                await channel.send(content=f"🔔 <@{target_id}>, sóng gió vừa ập tới **{p.get('name', 'Vô danh')}**!", embed=embed, view=RandomEventView(target_id, event_data))
                break

# ---------------- HEALTH CHECK & START ----------------
async def start_health_server():
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="OK"))
    port = int(os.getenv("PORT", "10000"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def self_ping():
    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        return
    ping_url = url.rstrip("/") + "/"
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(ping_url, timeout=15) as resp:
                    _ = resp.status
            except Exception:
                pass
            await asyncio.sleep(60 * 10)

async def main():
    await start_health_server()
    asyncio.create_task(self_ping())
    asyncio.create_task(random_event_loop())
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("Thiếu biến môi trường DISCORD_TOKEN")
    async with bot:
        await bot.start(token)

asyncio.run(main())
