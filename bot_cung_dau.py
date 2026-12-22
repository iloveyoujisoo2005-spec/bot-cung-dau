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
EVENT_INTERVAL_MIN = 60 * 75   # 1.25 tiếng (test nhanh sửa thành 90)
EVENT_INTERVAL_MAX = 60 * 150  # 2.5 tiếng (test nhanh sửa thành 180)
CONTINUE_COOLDOWN = 45         # giãn cách giữa 2 lượt chơi liên tiếp

RANKS = [
    ("Cung nữ", 0),
    ("Thường tại", 50),
    ("Tài nhân", 120),
    ("Chiêu nghi", 220),
    ("Quý phi", 350),
]

RULES_TEXT = (
    "📜 **CHIẾU CÁO HẬU CUNG — LUẬT CHƠI**\n"
    "1. **Nhập cung & Đặt tên:** `/nhap-cung` (đổi tên bằng `/doi-ten`). Mỗi lựa chọn đều để lại vết mực trên sổ đen.\n"
    "2. **Tự đi tiếp:** Xong 1 cảnh sẽ có nút **Lượt kế** / **Vào Chương 2**, hoặc dùng `/di-tiep`.\n"
    "3. **Đâm sau lưng:** `/muu-hai` tag thẳng đối thủ kèm tên nhân vật để họ tự chọn lật kèo, đút lót hay chịu nhục.\n"
    "4. **Thăng vị & So kèo:** `/thinhan`, `/trang-thai`, `/luat`."
)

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
            "scars": 0,  # số vết nhơ / tai tiếng tích lũy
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
    return data["players"][key]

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

# ---------------- SỰ KIỆN NỐI NHỊP (ĐẬM DRAMA) ----------------
ONLINE_EVENTS = [
    {
        "title": "🍵 Trà ngự có mùi lạ",
        "desc": "Hoàng thượng vừa nhấp một ngụm rồi khựng lại, ánh mắt quét qua {label}: *\"Hương vị hôm nay… sao lại gắt đến thế?\"*",
        "choices": [
            ("Đổ vấy cho nô tỳ mới vào", "schemes", 14, "reputation", -8, "silver", 20, "Nô tỳ bị lôi đi, còn ngươi mỉm cười nhạt giữa cơn bão."),
            ("Quỳ xuống nhận lỗi thay người khác", "merit", 16, "reputation", 10, "silver", -15, "Được khen rộng lượng, nhưng kẻ thù lại càng thêm ngứa mắt."),
            ("Thản nhiên nếm thử trước mặt", "prestige", 14, "reputation", 6, "silver", 10, "Cả điện nín thở — khí chất này không phải dạng vừa."),
        ],
    },
    {
        "title": "🕯️ Tiếng cười sau bức bình phong",
        "desc": "{label} đi ngang hành lang thì nghe tiếng hai phi tần chế giễu xuất thân của mình không chút kiêng nể.",
        "choices": [
            ("Vén rèm bước ra châm chọc lại", "schemes", 12, "reputation", -6, "silver", 10, "Lời qua tiếng lại nảy lửa, cả cung bắt đầu chia phe."),
            ("Ghi nhớ mặt rồi tung tin đồn sau", "schemes", 18, "silver", 15, "reputation", -4, "Chưa vội ra tay, nhưng sổ đen đã thêm một dòng."),
            ("Giả điếc, lặng lẽ gom bạc lập thế", "merit", 10, "silver", 28, "reputation", 4, "Họ tưởng ngươi hèn, đến lúc ngã ngựa mới hoảng."),
        ],
    },
    {
        "title": "🌙 Đèn lồng tắt trước cửa Tàng Thư Các",
        "desc": "Đêm khuya, {label} thấy bóng một người quen đang giấu cuộn mật thư vào tay áo.",
        "choices": [
            ("Chụp lấy uy hiếp chia phần", "silver", 45, "schemes", 12, "reputation", -8, "Ăn đậm một vố, nhưng từ nay có kẻ thề không đội trời chung."),
            ("Hô hoán thị vệ tạo đại loạn", "merit", 22, "reputation", 12, "silver", 0, "Một màn kịch hoàn hảo — ngươi thành người lập công."),
            ("Lặng lẽ quay đi, giữ bí mật", "prestige", 12, "silver", 15, "reputation", 2, "Không ai biết ngươi đã thấy gì."),
        ],
    },
]

# ---------------- SỰ KIỆN TỰ TAG THEO CẤP BẬC ----------------
RANDOM_EVENTS_BY_TIER = {
    "low": [
        {
            "title": "🧹 Bị Ma ma lôi ra làm bia đỡ đạn",
            "desc": "Dung Ma Ma ném phịch chiếc khay vỡ trước mặt {label}: *\"Có kẻ làm hỏng đồ ngự, mà chẳng ai dám nhận — vậy lấy ngươi ra làm gương!\"*",
            "choices": [
                ("Cắn răng chịu phạt, giữ miệng kín", "merit", 12, "reputation", 6, "silver", -15, "Đau xác nhưng giữ được tiếng ngoan hiền."),
                ("Chỉ thẳng kẻ đứng sau giật dây", "schemes", 14, "reputation", -10, "silver", 10, "Chưa có bằng chứng vững, suýt bị phản pháo."),
                ("Nhét bạc vào tay thái giám dẫn đường", "silver", -25, "prestige", 10, "merit", 8, "Vụ việc được ém nhẹm trước khi kịp lan ra."),
            ],
        },
        {
            "title": "💌 Bức thư tình lạc vào tay Hoàng hậu",
            "desc": "Một mảnh giấy viết vội rơi đúng chỗ {label} vừa đi qua — chữ nét rất giống người trong cung.",
            "choices": [
                ("Đem dâng lên để đổi ân sủng", "merit", 24, "reputation", 8, "silver", 25, "Có người ngã ngựa, ngươi bước lên một bậc."),
                ("Tống tiền kẻ viết thư trong im lặng", "silver", 50, "schemes", 15, "reputation", -8, "Bạc về đầy túi, nhưng oán khí cũng dày thêm."),
                ("Thiêu rụi ngay tại chỗ", "prestige", 12, "reputation", 6, "silver", 0, "Giữ được sự thanh sạch bề ngoài."),
            ],
        },
    ],
    "mid": [
        {
            "title": "🌙 THÁNH CHỈ: LẬT THẺ THỊ TẨM — CẢ CUNG DẬY SÓNG!",
            "desc": "Đèn lồng đỏ rực trước điện {label}, nhưng từ xa đã vang tiếng chén ngọc vỡ tan của phe đối địch.",
            "choices": [
                ("Xuất cung rạng rỡ, dẫm lên dư luận", "merit", 38, "silver", 65, "reputation", 8, "Sủng ái nghiêng trời, kẻ ghen ghét nghiến răng."),
                ("Nhường cơ hội lấy lòng Thái hậu", "prestige", 24, "reputation", 16, "silver", 15, "Lùi một bước để mua cả một phe chống lưng."),
                ("Cáo bệnh để gài bẫy kẻ muốn tới gần", "schemes", 20, "reputation", -6, "silver", 20, "Cửa đóng then cài, nhưng mưu tính đã giăng."),
            ],
        },
        {
            "title": "🍵 Bị vu oan hạ độc giữa yến tiệc",
            "desc": "Tiếng thét chói tai vang lên: *\"Chính {label} đã bỏ thứ gì đó vào chén rượu!\"* Mọi ánh mắt đổ dồn về phía ngươi.",
            "choices": [
                ("Lật bàn vạch trần kẻ dàn dựng", "reputation", 16, "prestige", 16, "silver", -10, "Phản đòn đanh thép khiến cả yến tiệc chết lặng."),
                ("Khóc ngất kêu oan trước bệ hạ", "merit", 22, "reputation", 6, "silver", -20, "Tội được giảm nhẹ, nhưng danh dự sứt mẻ."),
                ("Nuốt cục tức, hẹn ngày tính sổ", "schemes", 24, "reputation", -12, "silver", 0, "Án treo lơ lửng, ngọn lửa hận thù bùng lên."),
            ],
        },
    ],
    "high": [
        {
            "title": "👑 Mật tấu chấn động triều đình",
            "desc": "Giấy triệu tập gấp gửi tới {label}: có kẻ tố cáo gia tộc ngươi đang thao túng ngầm các cửa quan.",
            "choices": [
                ("Nộp sổ sách, tự xin giảm bổng lộc", "reputation", 22, "prestige", 16, "silver", -45, "Bệ hạ nguôi giận, thế lực vẫn đứng vững."),
                ("Mua chuộc ngự sử đổi giọng", "silver", -85, "schemes", 28, "merit", 15, "Công lý bị bẻ cong trong một đêm."),
                ("Đối đầu trực diện, thách thức điều tra", "merit", 34, "schemes", 12, "reputation", -12, "Canh bạc sinh tử — ai yếu bóng vía sẽ sụp đổ."),
            ],
        },
    ],
}

def build_chapter2_embed(user_id: int) -> discord.Embed:
    p = ensure_player(bot.data, user_id)
    bonus_note = ""
    if "mat_chung_tui_gam" in p.get("flags", []):
        bonus_note = "\n*🗡️ Mật chứng túi gấm trong tay ngươi nóng rực — đủ sức châm ngòi cho cả hậu cung.*"
    return discord.Embed(
        title="🍵 CHƯƠNG 2: CHÉN TRÀ ĐỘC TẠI NGỰ HOA VIÊN",
        description=(
            f"{player_label(user_id)} nấp sau bụi trúc, thấy **Quý phi** khẽ cười sai người pha thuốc độc vào trà dâng Hoàng thượng. "
            f"Một cành khô gãy *\"rắc\"*…{bonus_note}\n\n**Ngươi châm ngòi thế nào?**"
        ),
        color=discord.Color.dark_purple(),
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
        await interaction.response.send_message(
            embed=build_chapter2_embed(self.user_id),
            view=Chapter2View(self.user_id),
        )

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
        embed = discord.Embed(
            title=ev["title"],
            description=ev["desc"].format(label=player_label(self.user_id)),
            color=discord.Color.teal(),
        )
        await interaction.response.send_message(
            content=f"⚡ {interaction.user.mention}, biến cố mới nối tiếp!",
            embed=embed,
            view=RandomEventView(self.user_id, ev),
        )

class Chapter1View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    async def _check_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return False
        return True

    async def _finish(self, interaction: discord.Interaction, embed: discord.Embed, news: Optional[str] = None):
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 2
        save_data(bot.data)
        await interaction.response.edit_message(embed=embed, view=None)
        if news:
            await post_news(interaction.guild, news)
        await interaction.followup.send(
            content=f"➡️ {interaction.user.mention} bước qua ngưỡng cửa đầu tiên — chọn kịch bản tiếp:",
            view=NextTurnView(self.user_id, next_chapter_ready=(p["merit"] >= 30)),
        )

    @discord.ui.button(label="A. Nhận túi gấm & gài bẫy", style=discord.ButtonStyle.danger)
    async def opt_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["silver"] += 50
        p["schemes"] += 15
        p["scars"] += 1
        p["reputation"] = max(0, p["reputation"] - 10)
        p["route"] = "Tâm cơ / Quyền thần"
        embed = discord.Embed(
            title="🌑 Nhánh đã chọn: Tâm cơ / Quyền thần",
            description=(
                f"{player_label(self.user_id)} mỉm cười bỏ túi gấm vào hành lý đối thủ. Tiếng khóc van xin vang lên sau cánh cửa.\n"
                "**Thưởng:** +50 bạc, +15 Tâm kế | **Vết nhơ:** +1 | **Hại:** -10 Danh tiếng."
            ),
            color=discord.Color.dark_red(),
        )
        await self._finish(interaction, embed, f"🌑 Một tú nữ vừa mở màn bằng máu và nước mắt — {player_label(self.user_id)} đã chọn phe!")

    @discord.ui.button(label="B. Cảnh báo tiểu thư kia", style=discord.ButtonStyle.success)
    async def opt_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["prestige"] += 20
        p["reputation"] = min(100, p["reputation"] + 15)
        p["route"] = "Nghĩa khí / Liên minh"
        embed = discord.Embed(
            title="🪷 Nhánh đã chọn: Nghĩa khí / Liên minh",
            description=(
                f"{player_label(self.user_id)} giữ được chữ tín giữa bầy sói — nhưng từ hôm nay, Hoàng hậu đã ghi tên ngươi vào sổ đen.\n"
                "**Thưởng:** +20 Uy vọng, +15 Danh tiếng."
            ),
            color=discord.Color.green(),
        )
        await self._finish(interaction, embed)

    @discord.ui.button(label="C. Giấu làm mật chứng riêng", style=discord.ButtonStyle.primary)
    async def opt_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["schemes"] += 10
        p["prestige"] += 10
        if "mat_chung_tui_gam" not in p["flags"]:
            p["flags"].append("mat_chung_tui_gam")
        p["route"] = "Kẻ săn mồi / Hắc hóa"
        embed = discord.Embed(
            title="🗡️ Nhánh đã chọn: Kẻ săn mồi / Hắc hóa",
            description=(
                f"{player_label(self.user_id)} giấu kín túi gấm. Không ai là bạn, cũng chẳng ai là đồng minh vĩnh viễn.\n"
                "**Thưởng:** +10 Tâm kế, +10 Uy vọng | **Vật phẩm ẩn:** `mat_chung_tui_gam`."
            ),
            color=discord.Color.blurple(),
        )
        await self._finish(interaction, embed)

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
            p["merit"] += 40
            p["reputation"] = min(100, p["reputation"] + 15)
            embed = discord.Embed(title="👑 Cứu giá thành công!", description="+40 Công trạng, +15 Danh tiếng.", color=discord.Color.gold())
            news = f"👑 {player_label(self.user_id)} lật mặt âm mưu tại Ngự Hoa Viên, được trọng thưởng!"
        else:
            p["reputation"] = max(0, p["reputation"] - 15)
            p["silver"] = max(0, p["silver"] - 30)
            p["scars"] += 1
            embed = discord.Embed(title="⛓️ Bị vu oan ngược!", description="-15 Danh tiếng, -30 Bạc, +1 Vết nhơ.", color=discord.Color.dark_grey())
            news = f"⛓️ {player_label(self.user_id)} suýt mất mạng vì bị vu oan ngược giữa đêm!"
        save_data(bot.data)
        await interaction.response.edit_message(embed=embed, view=None)
        await post_news(interaction.guild, news)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="2. Mật báo Thái hậu", style=discord.ButtonStyle.success)
    async def ch2_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        p["silver"] += 80
        if "the_mien_tu" not in p["flags"]:
            p["flags"].append("the_mien_tu")
        save_data(bot.data)
        embed = discord.Embed(title="🕊️ Nước đi an toàn", description="+80 Bạc, nhận `the_mien_tu`.", color=discord.Color.green())
        await interaction.response.edit_message(embed=embed, view=None)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="3. Uy hiếp Quý phi", style=discord.ButtonStyle.primary)
    async def ch2_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if p["schemes"] >= 35:
            p["silver"] += 120
            p["schemes"] += 20
            embed = discord.Embed(title="💰 Giao kèo trong bóng tối", description="+120 Bạc, +20 Tâm kế.", color=discord.Color.purple())
            news = f"💰 Một thế lực ngầm vừa ép Quý phi phải nhả vàng bịt miệng!"
        else:
            p["reputation"] = max(0, p["reputation"] - 20)
            p["scars"] += 1
            embed = discord.Embed(title="⚠️ Chơi dao đứt tay!", description="-20 Danh tiếng, +1 Vết nhơ.", color=discord.Color.dark_red())
            news = None
        save_data(bot.data)
        await interaction.response.edit_message(embed=embed, view=None)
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
                custom_id=f"re_{target_id}_{idx}_{int(time.time())}",
            )
            btn.callback = self._make_callback(ch)
            self.add_item(btn)

    def _make_callback(self, choice):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.target_id:
                await interaction.response.send_message("Sự kiện này dành cho người chơi khác!", ephemeral=True)
                return
            p = ensure_player(bot.data, self.target_id)
            label_text, k1, v1, k2, v2, k3, v3, outcome = choice
            for k, v in [(k1, v1), (k2, v2), (k3, v3)]:
                if v != 0:
                    p[k] = max(0, p[k] + v)
                    if k == "reputation":
                        p[k] = min(100, p[k])
            if v3 < 0 or k2 == "reputation" and v2 < 0:
                p["scars"] += 1
            save_data(bot.data)

            parts = [f"{'+' if v > 0 else ''}{v} {k}" for k, v in [(k1, v1), (k2, v2), (k3, v3)] if v != 0]
            embed = discord.Embed(
                title=f"✨ Kết quả: {self.event_data['title']}",
                description=f"{player_label(self.target_id)} chọn **{label_text}**.\n*{outcome}*\n**Biến động:** {', '.join(parts)}",
                color=discord.Color.gold(),
            )
            await interaction.response.edit_message(embed=embed, view=None)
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

    @discord.ui.button(label="⚖️ Phản đòn lật kèo (40 bạc)", style=discord.ButtonStyle.danger)
    async def counter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        atk = ensure_player(bot.data, self.attacker_id)
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 40:
            await interaction.response.send_message("Không đủ 40 bạc!", ephemeral=True)
            return
        tgt["silver"] -= 40
        chance = min(0.75, max(0.3, (tgt["schemes"] + tgt["prestige"]) / 140))
        if random.random() < chance:
            atk["reputation"] = max(0, atk["reputation"] - 15)
            atk["scars"] += 1
            tgt["reputation"] = min(100, tgt["reputation"] + 10)
            msg = f"🔄 **LẬT KÈO ĐAU ĐỚN!** {player_label(self.target_id)} bóc mẽ {player_label(self.attacker_id)} (-15 Danh tiếng, +1 Vết nhơ)!"
        else:
            tgt["reputation"] = max(0, tgt["reputation"] - 10)
            tgt["scars"] += 1
            msg = f"❌ **Phản đòn thất bại!** {player_label(self.target_id)} -10 Danh tiếng, +1 Vết nhơ."
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="⚔️ Kết thúc đối đầu", description=msg, color=discord.Color.red()), view=None)
        await post_news(interaction.guild, msg)

    @discord.ui.button(label="💰 Đút lót ém nhẹm (30 bạc)", style=discord.ButtonStyle.primary)
    async def bribe(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 30:
            await interaction.response.send_message("Không đủ 30 bạc!", ephemeral=True)
            return
        tgt["silver"] -= 30
        save_data(bot.data)
        await interaction.response.edit_message(
            embed=discord.Embed(title="🤫 Dẹp yên", description=f"{player_label(self.target_id)} tốn 30 bạc bịt miệng dư luận.", color=discord.Color.blurple()),
            view=None,
        )

    @discord.ui.button(label="😢 Nhẫn nhịn chịu nhục", style=discord.ButtonStyle.secondary)
    async def endure(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        tgt = ensure_player(bot.data, self.target_id)
        atk = ensure_player(bot.data, self.attacker_id)
        tgt["reputation"] = max(0, tgt["reputation"] - 12)
        tgt["schemes"] += 8
        tgt["scars"] += 1
        atk["merit"] += 10
        save_data(bot.data)
        msg = f"🌧️ {player_label(self.target_id)} chịu nhục trước {player_label(self.attacker_id)} (-12 Danh tiếng, +8 Tâm kế, +1 Vết nhơ)."
        await interaction.response.edit_message(
            embed=discord.Embed(title="🌧️ Chịu thiệt", description=msg, color=discord.Color.dark_grey()),
            view=None,
        )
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
                "*Một ma ma thân cận của Hoàng hậu lén dúi vào tay ngươi chiếc túi gấm, "
                "bảo hãy bỏ nó vào hành lý tiểu thư nhà Thượng thư.*\n\n**Ngươi chọn hướng nào?**"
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
    if now - atk["last_rumor"] < 60:
        await interaction.response.send_message("⏳ Chờ 60s.", ephemeral=True)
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

@bot.tree.command(name="trang-thai", description="Xem chỉ số nhân vật")
async def trang_thai(interaction: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    target = nguoi_choi or interaction.user
    p = ensure_player(bot.data, target.id, default_name=target.display_name)
    save_data(bot.data)
    nxt = next_rank_info(p["merit"])
    nxt_str = f"{nxt[0]} ({nxt[1]} công)" if nxt else "Đã chạm đỉnh"
    embed = discord.Embed(title=f"Hồ sơ: {p['name']} ({target.display_name})", color=discord.Color.purple())
    embed.add_field(name="Chức vị", value=get_rank(p["merit"]), inline=True)
    embed.add_field(name="Bậc kế tiếp", value=nxt_str, inline=True)
    embed.add_field(name="Bạc", value=str(p["silver"]), inline=True)
    embed.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    embed.add_field(name="Danh tiếng", value=str(p["reputation"]), inline=True)
    embed.add_field(name="Tâm kế / Uy vọng", value=f"{p['schemes']} / {p['prestige']}", inline=True)
    embed.add_field(name="Vết nhơ", value=str(p["scars"]), inline=True)
    embed.add_field(name="Cốt truyện", value=f"Chương {p['chapter']} — {p['route']}", inline=False)
    if p["flags"]:
        embed.add_field(name="Vật phẩm ẩn", value=", ".join(p["flags"]), inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="thinhan", description="Thỉnh an nhận bạc & công trạng")
async def thinhan(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id)
    now = time.time()
    cooldown = 60 * 60 * 12
    if now - p["last_thinhan"] < cooldown:
        remain = int(cooldown - (now - p["last_thinhan"]))
        await interaction.response.send_message(f"⏳ Thử lại sau **{remain}s**.", ephemeral=True)
        return
    p["last_thinhan"] = now
    silver_gain = random.randint(25, 50)
    merit_gain = random.randint(15, 30)
    p["silver"] += silver_gain
    p["merit"] += merit_gain
    p["schemes"] += random.randint(2, 6)
    p["prestige"] += random.randint(2, 6)
    save_data(bot.data)
    await interaction.response.send_message(
        f"🪷 {player_label(interaction.user.id)} thỉnh an: **+{silver_gain} bạc**, **+{merit_gain} công trạng**.",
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
