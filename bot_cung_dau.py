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
EVENT_INTERVAL_MIN = 60 * 90   # 1.5 tiếng (test nhanh sửa thành 120)
EVENT_INTERVAL_MAX = 60 * 180  # 3 tiếng (test nhanh sửa thành 300)

RANKS = [
    ("Cung nữ", 0),
    ("Thường tại", 50),
    ("Tài nhân", 120),
    ("Chiêu nghi", 220),
    ("Quý phi", 350),
]

RULES_TEXT = (
    "📜 **LUẬT GIẢ LẬP CUNG ĐẤU (PHIÊN BẢN TƯƠNG TÁC)**\n"
    "1. **Nhập cung & Đặt tên:** `/nhap-cung` kèm tên nhân vật trong game (đổi tên bằng `/doi-ten`).\n"
    "2. **Chơi liên tục khi đang online:** `/di-tiep` (mỗi 3 phút) hoặc chờ bot tự tag sự kiện theo cấp bậc.\n"
    "3. **Tương tác 2 người:** `/muu-hai` để gài bẫy/đổ oan người chơi khác — nạn nhân sẽ được tag và tự bấm nút phản đòn!\n"
    "4. **Thăng vị & Đảo chính:** `/thinhan`, `/trang-thai`, `/luat`."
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
        }
    else:
        p = data["players"][key]
        p.setdefault("name", default_name or "Vô danh tú nữ")
        p.setdefault("last_ulti", 0)
        p.setdefault("last_online_event", 0)
        p.setdefault("chapter", 1)
        p.setdefault("route", "Chưa rõ")
        p.setdefault("flags", [])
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

# ---------------- VIEW CỐT TRUYỆN ----------------
class Chapter1View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    async def _check_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn số phận của người khác!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="A. Nhận túi gấm & làm theo", style=discord.ButtonStyle.danger)
    async def opt_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["silver"] += 50
        p["schemes"] += 15
        p["reputation"] = max(0, p["reputation"] - 10)
        p["route"] = "Tâm cơ / Quyền thần"
        p["chapter"] = 2
        save_data(bot.data)

        for item in self.children:
            item.disabled = True
        embed = discord.Embed(
            title="🌑 Nhánh đã chọn: Tâm cơ / Quyền thần",
            description=(
                f"{player_label(self.user_id)} lén bỏ túi gấm vào hành lý tiểu thư nhà Thượng thư. Hôm sau nàng bị đuổi khỏi cung.\n"
                "**Thưởng:** +50 bạc, +15 Tâm kế | **Hại:** -10 Danh tiếng."
            ),
            color=discord.Color.dark_red(),
        )
        await interaction.response.edit_message(embed=embed, view=self)
        await post_news(interaction.guild, f"🌑 {player_label(self.user_id)} vừa ra tay hãm hại đối thủ ngay ngày đầu nhập cung!")

    @discord.ui.button(label="B. Cảnh báo tiểu thư kia", style=discord.ButtonStyle.success)
    async def opt_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["prestige"] += 20
        p["reputation"] = min(100, p["reputation"] + 15)
        p["route"] = "Nghĩa khí / Liên minh"
        p["chapter"] = 2
        save_data(bot.data)

        for item in self.children:
            item.disabled = True
        embed = discord.Embed(
            title="🪷 Nhánh đã chọn: Nghĩa khí / Liên minh",
            description=(
                f"{player_label(self.user_id)} được tiểu thư nhà Thượng thư cảm kích, hứa bảo gia tộc nâng đỡ.\n"
                "**Thưởng:** +20 Uy vọng, +15 Danh tiếng."
            ),
            color=discord.Color.green(),
        )
        await interaction.response.edit_message(embed=embed, view=self)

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
        p["chapter"] = 2
        save_data(bot.data)

        for item in self.children:
            item.disabled = True
        embed = discord.Embed(
            title="🗡️ Nhánh đã chọn: Kẻ săn mồi / Hắc hóa",
            description=(
                f"{player_label(self.user_id)} giấu kín túi gấm làm át chủ bài.\n"
                "**Thưởng:** +10 Tâm kế, +10 Uy vọng | **Vật phẩm ẩn:** `mat_chung_tui_gam`."
            ),
            color=discord.Color.blurple(),
        )
        await interaction.response.edit_message(embed=embed, view=self)

# ---------------- SỰ KIỆN NGẪU NHIÊN & ONLINE ----------------
RANDOM_EVENTS_BY_TIER = {
    "low": [
        {
            "title": "🧹 Bị Ma ma bắt quả tang lười biếng",
            "desc": "Dung Ma Ma đi tuần qua hiên điện, trừng mắt chỉ thẳng vào {label}: *\"Con nha đầu này, dám đứng ngẩn người ra đó à?\"*",
            "choices": [
                ("Cúi đầu nhận lỗi & nịnh khéo", "silver", -15, "merit", 10, "reputation", 5, "Thoát phạt nhẹ nhàng, lại còn được Ma ma để mắt khen khéo ăn nói."),
                ("Cãi lại rằng mình bị người khác sai", "schemes", 10, "reputation", -8, "silver", 0, "Ma ma không tin lắm nhưng cũng bỏ qua. Tâm kế tăng nhẹ."),
                ("Đút lót 20 bạc cho êm chuyện", "silver", -20, "prestige", 8, "merit", 5, "Bạc mở đường, chuyện nhỏ hóa không."),
            ],
        },
        {
            "title": "💌 Nhặt được mật thư rơi ở Ngự hoa viên",
            "desc": "{label} tình cờ nhặt được một mảnh giấy thơm mùi mực tàu ghi giờ hẹn gặp bí mật.",
            "choices": [
                ("Nộp lên trên lập công", "merit", 20, "reputation", 10, "silver", 25, "Được khen thưởng công trạng và bạc lẻ."),
                ("Giữ lại tìm chủ nhân đòi tiền chuộc", "silver", 45, "schemes", 12, "reputation", -5, "Ăn đậm một khoản bạc trong bóng tối."),
                ("Đốt bỏ cho đỡ rước họa", "prestige", 10, "reputation", 5, "merit", 5, "Tránh xa thị phi, giữ được bình an."),
            ],
        },
    ],
    "mid": [
        {
            "title": "🌙 THÁNH CHỈ: TRIỆU THỊ TẨM!",
            "desc": "Thái giám kính cẩn cầm đèn lồng trước cửa cung của {label}: *\"Hoàng thượng đêm nay lật thẻ bài của nương nương!\"*",
            "choices": [
                ("Trang điểm diễm lệ, hầu hạ hết mình", "merit", 35, "silver", 60, "reputation", 10, "Hoàng thượng rất hài lòng, ban thưởng hậu hĩnh và thăng uy thế!"),
                ("Kể chuyện buồn, tỏ vẻ yếu đuối mong manh", "prestige", 20, "reputation", 15, "merit", 15, "Hoàng thượng thương xót, bảo người khác không được ức hiếp ngươi."),
                ("Cáo ốm xin hoãn để tránh mũi dùi", "schemes", 15, "reputation", -5, "silver", 10, "Tránh được sự ghen ghét của đám phi tần khác."),
            ],
        },
        {
            "title": "🍵 Bị kẻ khác đổ oan bỏ độc vào trà",
            "desc": "Giữa buổi yến tiệc, một cung nữ bất ngờ chỉ mặt {label} hét lớn: *\"Chính người này đã chạm vào ấm trà!\"*",
            "choices": [
                ("Bình tĩnh đối chất, dùng lý lẽ lật ngược", "reputation", 15, "prestige", 15, "silver", -10, "Khí chất áp đảo khiến kẻ vu khống luống cuống!"),
                ("Rơi lệ kêu oan trước mặt Hoàng thượng", "merit", 20, "reputation", 5, "silver", -20, "Được bênh vực nhưng hao tốn chút bạc an ủi cung nữ."),
                ("Ghi thù trong lòng, âm thầm rút lui", "schemes", 20, "reputation", -12, "silver", 0, "Chịu thiệt trước mắt để nuôi mưu sâu hơn."),
            ],
        },
    ],
    "high": [
        {
            "title": "👑 Sóng ngầm ngoại thích",
            "desc": "Có mật tấu gửi lên rằng gia tộc của {label} đang âm thầm kết giao với các đại thần trong triều.",
            "choices": [
                ("Chủ động giao quyền lục cung tỏ lòng trung", "reputation", 20, "prestige", 15, "silver", -40, "Hoàng thượng yên lòng, uy vọng tăng vọt."),
                ("Dùng bạc bịt miệng kẻ mật báo", "silver", -80, "schemes", 25, "merit", 15, "Sóng gió lắng xuống trước khi kịp bùng phát."),
                ("Cứng rắn phản tố ngược kẻ tấu sớ", "merit", 30, "schemes", 10, "reputation", -10, "Khiến cả triều đình phải dè chừng thế lực của ngươi."),
            ],
        },
    ],
}

ONLINE_EVENTS = [
    {
        "title": "🍵 Trà ngự bất ngờ",
        "desc": "{label} đang ngồi ở điện thì nghe báo Hoàng thượng ghé qua bất chợt. Ngươi ứng biến sao?",
        "choices": [
            ("Dâng trà & khéo léo nhắc công lao", "merit", 12, "silver", 20, "reputation", 5, "Được khen ngợi trước mặt mọi người."),
            ("Đưa chuyện phi tần khác ra làm quà", "schemes", 12, "reputation", -6, "silver", 15, "Gieo mầm hiềm khích, túi tiền dày thêm."),
            ("Tế nhị cáo lui giữ thanh cao", "prestige", 10, "reputation", 6, "silver", 0, "Giữ được phong thái điềm tĩnh."),
        ],
    },
    {
        "title": "🕯️ Tiếng thì thầm sau rèm",
        "desc": "Một tiểu thái giám lén báo cho {label} biết có kẻ đang dò xét sổ sách của ngươi.",
        "choices": [
            ("Tung tin đánh lạc hướng", "schemes", 10, "reputation", -4, "silver", 10, "Kẻ dò la bị dắt mũi."),
            ("Bỏ bạc mua chuộc người đưa tin", "silver", -25, "prestige", 12, "reputation", 5, "Nắm được đầu mối an toàn."),
            ("Mặc kệ, tiếp tục việc đang làm", "merit", 8, "reputation", 0, "silver", 15, "Không tốn sức, vẫn có thu hoạch."),
        ],
    },
]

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
                await interaction.response.send_message("Sự kiện này là dành cho người chơi khác!", ephemeral=True)
                return
            p = ensure_player(bot.data, self.target_id)
            label_text, k1, v1, k2, v2, k3, v3, outcome = choice
            for k, v in [(k1, v1), (k2, v2), (k3, v3)]:
                if v != 0:
                    p[k] = max(0, p[k] + v)
                    if k == "reputation":
                        p[k] = min(100, p[k])
            save_data(bot.data)

            for item in self.children:
                item.disabled = True

            stat_parts = []
            for k, v in [(k1, v1), (k2, v2), (k3, v3)]:
                if v != 0:
                    sign = "+" if v > 0 else ""
                    stat_parts.append(f"{sign}{v} {k}")

            embed = discord.Embed(
                title=f"✨ Kết quả: {self.event_data['title']}",
                description=(
                    f"{player_label(self.target_id)} đã chọn: **{label_text}**\n\n"
                    f"*{outcome}*\n\n"
                    f"**Biến động:** {', '.join(stat_parts)}"
                ),
                color=discord.Color.gold(),
            )
            await interaction.response.edit_message(embed=embed, view=self)
        return callback

# ---------------- VIEW TƯƠNG TÁC 2 NGƯỜI (/muu-hai) ----------------
class SabotageResponseView(discord.ui.View):
    def __init__(self, attacker_id: int, target_id: int, scheme_text: str):
        super().__init__(timeout=600)
        self.attacker_id = attacker_id
        self.target_id = target_id
        self.scheme_text = scheme_text

    async def _check_target(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Chỉ nạn nhân được tag mới có thể chọn cách đối phó!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="⚖️ Phản đòn lật kèo (tốn 40 bạc)", style=discord.ButtonStyle.danger)
    async def counter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        atk = ensure_player(bot.data, self.attacker_id)
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 40:
            await interaction.response.send_message("Bạn không đủ 40 bạc để phản đòn!", ephemeral=True)
            return

        tgt["silver"] -= 40
        for item in self.children:
            item.disabled = True

        chance = min(0.75, max(0.3, (tgt["schemes"] + tgt["prestige"]) / 140))
        if random.random() < chance:
            atk["reputation"] = max(0, atk["reputation"] - 15)
            tgt["reputation"] = min(100, tgt["reputation"] + 10)
            msg = f"🔄 **LẬT KÈO THÀNH CÔNG!** {player_label(self.target_id)} tung bằng chứng vạch mặt {player_label(self.attacker_id)} (-15 Danh tiếng)!"
        else:
            tgt["reputation"] = max(0, tgt["reputation"] - 10)
            msg = f"❌ **Phản đòn thất bại!** {player_label(self.target_id)} vẫn bị vạ lây (-10 Danh tiếng)."
        save_data(bot.data)

        embed = discord.Embed(title="⚔️ Kết thúc màn đối đầu", description=msg, color=discord.Color.red())
        await interaction.response.edit_message(embed=embed, view=self)
        await post_news(interaction.guild, msg)

    @discord.ui.button(label="💰 Đút lót cho êm chuyện (tốn 30 bạc)", style=discord.ButtonStyle.primary)
    async def bribe(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 30:
            await interaction.response.send_message("Bạn không đủ 30 bạc để đút lót!", ephemeral=True)
            return

        tgt["silver"] -= 30
        save_data(bot.data)
        for item in self.children:
            item.disabled = True

        embed = discord.Embed(
            title="🤫 Chuyện nhỏ hóa không",
            description=f"{player_label(self.target_id)} bỏ ra 30 bạc dẹp yên lời đồn từ {player_label(self.attacker_id)}.",
            color=discord.Color.blurple(),
        )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="😢 Nhẫn nhịn chịu thiệt", style=discord.ButtonStyle.secondary)
    async def endure(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_target(interaction):
            return
        tgt = ensure_player(bot.data, self.target_id)
        atk = ensure_player(bot.data, self.attacker_id)
        tgt["reputation"] = max(0, tgt["reputation"] - 12)
        tgt["schemes"] += 8
        atk["merit"] += 10
        save_data(bot.data)
        for item in self.children:
            item.disabled = True

        embed = discord.Embed(
            title="🌧️ Im lặng chịu uất ức",
            description=(
                f"{player_label(self.target_id)} nén giận nhận thiệt (-12 Danh tiếng, nhưng +8 Tâm kế).\n"
                f"{player_label(self.attacker_id)} đắc ý nhận +10 Công trạng."
            ),
            color=discord.Color.dark_grey(),
        )
        await interaction.response.edit_message(embed=embed, view=self)

# ---------------- SLASH COMMANDS ----------------
@bot.tree.command(name="luat", description="Xem luật chơi giả lập cung đấu")
async def luat_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(RULES_TEXT)

@bot.tree.command(name="nhap-cung", description="Đăng ký nhân vật vào cung với tên riêng & bắt đầu cốt truyện")
async def nhap_cung(interaction: discord.Interaction, ten_nhan_vat: str):
    p = ensure_player(bot.data, interaction.user.id, default_name=ten_nhan_vat[:32])
    p["name"] = ten_nhan_vat[:32]
    save_data(bot.data)

    if p["chapter"] == 1:
        embed = discord.Embed(
            title="📜 CHƯƠNG 1: ĐÊM TUYỂN TÚ",
            description=(
                f"Chào mừng **{p['name']}** ({interaction.user.mention}) bước chân vào Tử Cấm Thành!\n\n"
                "*Trong buổi tuyển tú, một vị ma ma thân cận của Hoàng hậu lén dúi vào tay ngươi chiếc túi gấm, "
                "bảo hãy bỏ nó vào hành lý của tiểu thư nhà Thượng thư đứng bên cạnh.*\n\n"
                "**Ngươi chọn hướng nào?**"
            ),
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed, view=Chapter1View(interaction.user.id))
    else:
        await interaction.response.send_message(
            f"✨ Đã cập nhật tên nhân vật của {interaction.user.mention} thành **{p['name']}**!"
        )

@bot.tree.command(name="doi-ten", description="Đổi tên nhân vật trong game")
async def doi_ten(interaction: discord.Interaction, ten_moi: str):
    p = ensure_player(bot.data, interaction.user.id)
    p["name"] = ten_moi[:32]
    save_data(bot.data)
    await interaction.response.send_message(f"🪪 Đã đổi tên nhân vật của {interaction.user.mention} thành **{p['name']}**.")

@bot.tree.command(name="di-tiep", description="Chơi tiếp ngay khi đang online (cooldown ngắn 3 phút)")
async def di_tiep(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id, default_name=interaction.user.display_name)
    now = time.time()
    last_play = p.get("last_online_event", 0)
    cooldown = 180  # 3 phút; test có thể đổi thành 10
    if now - last_play < cooldown:
        remain = int(cooldown - (now - last_play))
        await interaction.response.send_message(f"⏳ Nghỉ tay chút, thử lại sau **{remain}s**.", ephemeral=True)
        return

    p["last_online_event"] = now
    save_data(bot.data)

    ev = random.choice(ONLINE_EVENTS)
    label = player_label(interaction.user.id)
    embed = discord.Embed(
        title=ev["title"],
        description=ev["desc"].format(label=label) + "\n\n*Đang online? Xong lượt này có thể gọi `/muu-hai` để kéo thêm người vào cuộc.*",
        color=discord.Color.teal(),
    )
    await interaction.response.send_message(
        content=f"⚡ {interaction.user.mention}, lượt chơi tiếp theo đã tới!",
        embed=embed,
        view=RandomEventView(interaction.user.id, ev),
    )

@bot.tree.command(name="muu-hai", description="Đổ oan / gài bẫy một người chơi khác cùng server (họ sẽ được tag để chọn đối phó)")
async def muu_hai(interaction: discord.Interaction, muc_tieu: discord.Member, noi_dung: str):
    if muc_tieu.id == interaction.user.id:
        await interaction.response.send_message("Không thể tự mưu hại chính mình!", ephemeral=True)
        return
    atk = ensure_player(bot.data, interaction.user.id)
    tgt = ensure_player(bot.data, muc_tieu.id, default_name=muc_tieu.display_name)
    now = time.time()
    if now - atk["last_rumor"] < 60:
        await interaction.response.send_message("⏳ Chờ 60s để lên kế hoạch tiếp.", ephemeral=True)
        return
    atk["last_rumor"] = now
    save_data(bot.data)

    embed = discord.Embed(
        title="🐍 CÓ BIẾN! BỊ ĐỔ OAN GIỮA HẬU CUNG",
        description=(
            f"{player_label(interaction.user.id)} vừa tung chiêu gài bẫy {player_label(muc_tieu.id)}:\n"
            f"> *\"{noi_dung[:200]}\"*\n\n"
            f"{muc_tieu.mention}, ngươi chọn cách nào để đối phó?"
        ),
        color=discord.Color.dark_red(),
    )
    await interaction.response.send_message(
        content=f"🚨 {muc_tieu.mention}!",
        embed=embed,
        view=SabotageResponseView(interaction.user.id, muc_tieu.id, noi_dung),
    )

@bot.tree.command(name="trang-thai", description="Xem chỉ số nhân vật và Hoàng hậu hiện tại")
async def trang_thai(interaction: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    target = nguoi_choi or interaction.user
    p = ensure_player(bot.data, target.id, default_name=target.display_name)
    save_data(bot.data)

    empress_id = bot.data.get("empress_id")
    is_empress = (empress_id == str(target.id))
    title_badge = "👑 HOÀNG HẬU" if is_empress else get_rank(p["merit"])
    nxt = next_rank_info(p["merit"])
    nxt_str = f"{nxt[0]} ({nxt[1]} công)" if nxt else "Đã chạm đỉnh bậc phi tần"

    embed = discord.Embed(title=f"Hồ sơ: {p['name']} ({target.display_name})", color=discord.Color.purple())
    embed.add_field(name="Chức vị", value=title_badge, inline=True)
    embed.add_field(name="Bậc kế tiếp", value=nxt_str, inline=True)
    embed.add_field(name="Bạc", value=str(p["silver"]), inline=True)
    embed.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    embed.add_field(name="Danh tiếng", value=str(p["reputation"]), inline=True)
    embed.add_field(name="Tâm kế / Uy vọng", value=f"{p['schemes']} / {p['prestige']}", inline=True)
    embed.add_field(name="Cốt truyện", value=f"Chương {p['chapter']} — {p['route']}", inline=False)
    if p["flags"]:
        embed.add_field(name="Vật phẩm ẩn", value=", ".join(p["flags"]), inline=False)
    if is_empress:
        embed.add_field(name="Khiên ngai vàng", value=str(bot.data["empress_shield"]), inline=False)

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="thinhan", description="Thỉnh an hằng ngày nhận bổng lộc & công trạng")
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
        f"🪷 {player_label(interaction.user.id)} thỉnh an: **+{silver_gain} bạc**, **+{merit_gain} công trạng**."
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

        if bot.data.get("empress_id") == target_id_str or merit >= 220:
            tier = "high"
        elif merit >= 80:
            tier = "mid"
        else:
            tier = "low"

        event_data = random.choice(RANDOM_EVENTS_BY_TIER[tier])
        for guild in bot.guilds:
            channel = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
            if channel:
                label = player_label(target_id)
                embed = discord.Embed(
                    title=event_data["title"],
                    description=event_data["desc"].format(label=label),
                    color=discord.Color.gold(),
                )
                await channel.send(
                    content=f"🔔 <@{target_id}>, có biến xảy ra với **{p.get('name', 'Vô danh')}**!",
                    embed=embed,
                    view=RandomEventView(target_id, event_data),
                )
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
