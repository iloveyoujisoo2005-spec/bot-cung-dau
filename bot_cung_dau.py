import asyncio
import json
import os
import random
import time
from typing import Dict, Any, Optional

import discord
from discord import app_commands
from aiohttp import web, ClientSession

from kich_ban_cung_dau import SU_KIEN_NOI_NHIP, SU_KIEN_THEO_BAC

DATA_FILE = "cung_dau_data.json"
NEWS_CHANNEL_NAME = "tin-tuc-cung-dinh"

# Cooldown để thấp cho dễ chơi/test liên tục; mở server thật có thể tăng lại
EVENT_INTERVAL_MIN = 90        # 1.5 phút
EVENT_INTERVAL_MAX = 180       # 3 phút
CONTINUE_COOLDOWN = 0          # 0s = bấm lượt kế liên tục
RUMOR_COOLDOWN = 0             # 0s = /muu-hai liên tục
THINHAN_COOLDOWN = 15          # 15s (bản gốc 12 tiếng: 60 * 60 * 12)

BAC_DIEU_KIEN = {
    0: {"ten": "Cung nữ",     "cong": 0,   "danh_tieng": 0,  "toi_da_vet_nho": 99, "he_so": 1.00},
    1: {"ten": "Thường tại",  "cong": 60,  "danh_tieng": 25, "toi_da_vet_nho": 6,  "he_so": 1.20},
    2: {"ten": "Tài nhân",    "cong": 150, "danh_tieng": 35, "toi_da_vet_nho": 5,  "he_so": 1.45},
    3: {"ten": "Chiêu nghi",  "cong": 270, "danh_tieng": 45, "toi_da_vet_nho": 4,  "he_so": 1.75},
    4: {"ten": "Quý phi",     "cong": 420, "danh_tieng": 55, "toi_da_vet_nho": 3,  "he_so": 2.10},
}

RANKS = [(BAC_DIEU_KIEN[i]["ten"], BAC_DIEU_KIEN[i]["cong"]) for i in range(len(BAC_DIEU_KIEN))]

RULES_TEXT = (
    "📜 **CHIẾU CÁO HẬU CUNG — LUẬT CHƠI**\n"
    "1. **Khởi đầu:** Mọi người đều bắt đầu từ **Cung nữ**. Dùng `/nhap-cung` (đổi tên bằng `/doi-ten`).\n"
    "2. **Thăng bậc 3 cửa:** Cấp càng cao càng đòi hỏi Công trạng, Danh tiếng tối thiểu và trần Vết nhơ. Lên cấp sẽ chiếu cáo toàn server.\n"
    "3. **Tranh đấu:** `/muu-hai` (gài bẫy), `/hach-toi` (có người khác thì đấu trực tiếp, vắng người thì đấu NPC), `/tranh-ngoi` (giành ngôi Hoàng hậu).\n"
    "4. **Bảng & sổ:** `/bang-xep-hang`, `/trang-thai`, `/ho-so-hau-qua`, `/di-tiep`, `/thinhan`."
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

NPC_RIVALS = [
    ("Phe Dư Luận Chính Cung", 40, "Sổ đen đang chĩa mũi dùi về phía ngươi."),
    ("Quản Sự Sổ Đen", 25, "Từng dòng công trạng bị đem ra mổ xẻ trước mặt mọi người."),
    ("Cung Nữ Đứng Sau Rèm", 35, "Lời xì xầm lan nhanh hơn cả bước chân thị vệ."),
]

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
            "rank": "Cung nữ",
            "rank_index": 0,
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
            "seen_events": [],
        }
    else:
        p = data["players"][key]
        p.setdefault("name", default_name or "Vô danh tú nữ")
        p.setdefault("rank", "Cung nữ")
        p.setdefault("rank_index", 0)
        p.setdefault("last_ulti", 0)
        p.setdefault("last_online_event", 0)
        p.setdefault("chapter", 1)
        p.setdefault("route", "Chưa rõ")
        p.setdefault("flags", [])
        p.setdefault("scars", 0)
        p.setdefault("history", [])
        p.setdefault("seen_events", [])
    return data["players"][key]

def get_rank_index(merit: int) -> int:
    idx = 0
    for i, (_, req) in enumerate(RANKS):
        if merit >= req:
            idx = i
    return idx

def get_rank(merit: int) -> str:
    return RANKS[get_rank_index(merit)][0]

def next_rank_info(merit: int) -> Optional[tuple[str, int]]:
    idx = get_rank_index(merit)
    if idx + 1 < len(RANKS):
        return RANKS[idx + 1]
    return None

def kiem_tra_dieu_kien_thang_bac(p: Dict[str, Any], target_idx: int) -> tuple[bool, str]:
    req = BAC_DIEU_KIEN.get(target_idx)
    if not req:
        return False, "Đã chạm đỉnh."
    cong = p.get("merit", 0)
    dt = p.get("reputation", 0)
    vn = p.get("scars", 0)
    ly_do = []
    if cong < req["cong"]:
        ly_do.append(f"thiếu {req['cong'] - cong} Công trạng")
    if dt < req["danh_tieng"]:
        ly_do.append(f"Danh tiếng cần ít nhất {req['danh_tieng']} (hiện {dt})")
    if vn > req["toi_da_vet_nho"]:
        ly_do.append(f"Vết nhơ quá nặng ({vn}/{req['toi_da_vet_nho']})")
    if ly_do:
        return False, "Chưa thể thăng bậc: " + "; ".join(ly_do) + "."
    return True, "Đủ điều kiện."

def ap_he_so_vay_ham(p: Dict[str, Any], deltas: Dict[str, int]) -> Dict[str, int]:
    idx = int(p.get("rank_index", 0))
    he_so = BAC_DIEU_KIEN.get(idx, BAC_DIEU_KIEN[0])["he_so"]
    ket_qua: Dict[str, int] = {}
    for k, v in deltas.items():
        if v < 0 and k in ("silver", "merit", "reputation"):
            ket_qua[k] = int(round(v * he_so))
        else:
            ket_qua[k] = v
    if idx >= 2 and p.get("scars", 0) >= 2 and any(x < 0 for x in deltas.values()):
        ket_qua["scars"] = ket_qua.get("scars", 0) + 1
    return ket_qua

def chon_su_kien_khong_lap(p: Dict[str, Any], pool: list[dict]) -> dict:
    da_gap = set(p.setdefault("seen_events", []))
    chua_gap = [ev for ev in pool if ev["ma"] not in da_gap]
    if not chua_gap:
        ma_pool = {ev["ma"] for ev in pool}
        p["seen_events"] = [m for m in p["seen_events"] if m not in ma_pool]
        chua_gap = pool
    ev = random.choice(chua_gap)
    p["seen_events"].append(ev["ma"])
    p["seen_events"] = p["seen_events"][-80:]
    return ev

def format_flags(flags: list[str]) -> str:
    return ", ".join(FLAG_LABELS.get(f, f) for f in flags)

def record_consequence(p: Dict[str, Any], title: str, consequence: str) -> None:
    p.setdefault("history", [])
    p["history"].append(f"{title}: {consequence}")
    p["history"] = p["history"][-12:]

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

def player_label(user_id: int) -> str:
    p = bot.data["players"].get(str(user_id), {})
    char_name = p.get("name", "Vô danh tú nữ")
    return f"**{char_name}** (<@{user_id}>)"

async def broadcast_server(guild: Optional[discord.Guild], fallback_channel: Optional[discord.abc.Messageable], text: str) -> None:
    msg = f"📣 {text}"
    if guild:
        news_ch = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
        if news_ch:
            await news_ch.send(msg)
            return
    if fallback_channel:
        await fallback_channel.send(msg)

async def check_and_announce_rank_up(
    user_id: int,
    guild: Optional[discord.Guild],
    fallback_channel: Optional[discord.abc.Messageable],
) -> Optional[str]:
    p = ensure_player(bot.data, user_id)
    cur_idx = int(p.get("rank_index", 0))
    target_idx = get_rank_index(p.get("merit", 0))
    if target_idx <= cur_idx:
        return None

    # Thăng từng bậc một nhưng kiểm tra đủ 3 cửa (Công trạng + Danh tiếng + trần Vết nhơ)
    announced = None
    while cur_idx < target_idx:
        ok, _ = kiem_tra_dieu_kien_thang_bac(p, cur_idx + 1)
        if not ok:
            break
        old_name = BAC_DIEU_KIEN[cur_idx]["ten"]
        cur_idx += 1
        new_name = BAC_DIEU_KIEN[cur_idx]["ten"]
        p["rank_index"] = cur_idx
        p["rank"] = new_name
        announced = new_name
        record_consequence(p, "Thăng vị", f"Từ {old_name} lên {new_name} — cả hậu cung bắt đầu dòm ngó.")

        embed = discord.Embed(
            title="🏯 CHIẾU CÁO THĂNG VỊ TOÀN CUNG",
            description=(
                f"{player_label(user_id)} chính thức thoát kiếp **{old_name}**, "
                f"bước lên ngôi vị **{new_name}**!\n\n"
                f"*Cấp càng cao, vây hãm càng nặng — kẻ dưới phải quỳ, kẻ trên đã có thêm một cái gai.*"
            ),
            color=discord.Color.gold(),
        )
        if guild:
            news_ch = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
            if news_ch:
                await news_ch.send(content=f"@everyone 🏮 **HỶ TÍN HẬU CUNG!** {player_label(user_id)} thăng **{new_name}**!", embed=embed)
                continue
        if fallback_channel:
            await fallback_channel.send(content=f"🏮 **HỶ TÍN HẬU CUNG!** {player_label(user_id)} thăng **{new_name}**!", embed=embed)

    if announced:
        save_data(bot.data)
    return announced

def rank_badge(idx: int) -> str:
    return {0: "🥇", 1: "🥈", 2: "🥉"}.get(idx, "▫️")

def display_title_for_player(user_id_str: str, p: Dict[str, Any], is_top_qu_phi: bool = False) -> str:
    if str(bot.data.get("empress_id")) == user_id_str:
        return "Hoàng hậu"
    base_rank = p.get("rank") or get_rank(p.get("merit", 0))
    if base_rank == "Quý phi" and is_top_qu_phi:
        return "Đệ nhất Quý phi"
    return base_rank

class CungDauBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.data = load_data()

    async def setup_hook(self):
        await self.tree.sync()

bot = CungDauBot()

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
        ev = chon_su_kien_khong_lap(p, SU_KIEN_NOI_NHIP)
        save_data(bot.data)

        embed = discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(self.user_id)), color=discord.Color.teal())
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
        await broadcast_server(interaction.guild, interaction.channel, news.format(label=player_label(self.user_id)))
        await check_and_announce_rank_up(self.user_id, interaction.guild, interaction.channel)
        await interaction.followup.send(
            content=f"➡️ {interaction.user.mention} chọn hướng đi tiếp:",
            view=NextTurnView(self.user_id, next_chapter_ready=(p["merit"] >= 30)),
        )

    @discord.ui.button(label="A. Nhận túi gấm & gài bẫy", style=discord.ButtonStyle.danger)
    async def opt_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        await self._resolve(
            interaction, "A. Nhận túi gấm & gài bẫy", "Tâm cơ / Quyền thần",
            {"silver": 50, "schemes": 15, "reputation": -10, "scars": 1},
            "Ngươi lén bỏ túi gấm vào hành lý tiểu thư nhà Thượng thư; sáng hôm sau nàng bị giải đi.",
            "Có ngân lượng và mưu kế đầu tay, nhưng mang vết nhơ hãm hại; gia tộc Thượng thư sẽ coi ngươi là gai trong mắt.",
            "Hoàng hậu hài lòng tạm thời, nhưng hậu cung đã có thêm một kẻ thề trả thù.",
            None, "🌑 {label} mở màn nhập cung bằng đòn gài bẫy — tiếng oán hận vang khắp hậu cung!",
        )

    @discord.ui.button(label="B. Cảnh báo tiểu thư kia", style=discord.ButtonStyle.success)
    async def opt_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        await self._resolve(
            interaction, "B. Cảnh báo tiểu thư kia", "Nghĩa khí / Liên minh",
            {"prestige": 20, "reputation": 15},
            "Ngươi báo trước cho tiểu thư nhà Thượng thư thoát nạn.",
            "Giữ được danh tiếng và uy vọng, nhưng Hoàng hậu đã ghi tên ngươi vào sổ đen — các lần thỉnh an sau dễ bị soi mói.",
            "Có đồng minh danh giá, đổi lại là áp lực từ chính cung.",
            "dong_minh_thuong_thu", "🪷 {label} chọn đứng về phía chính nghĩa, vô tình chọc giận phe cầm quyền.",
        )

    @discord.ui.button(label="C. Giấu làm mật chứng riêng", style=discord.ButtonStyle.primary)
    async def opt_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        await self._resolve(
            interaction, "C. Giấu làm mật chứng riêng", "Kẻ săn mồi / Hắc hóa",
            {"schemes": 10, "prestige": 10, "scars": 1},
            "Ngươi giấu kín túi gấm vào đáy hộp gỗ.",
            "Nắm át chủ bài nhưng không có phe nào thật lòng tin tưởng; nếu để lộ vật này, cả hai phe đều muốn diệt khẩu ngươi.",
            "Đứng giữa lằn ranh sinh tử.",
            "mat_chung_boc_gam", "🗡️ Một mật chứng bí ẩn vừa lọt vào tay {label}.",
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
            scene, cons, after = "Thị vệ ập tới kịp lúc, âm mưu bị phanh phui.", "Lập đại công nhưng trở thành mục tiêu ám sát số 1 của phe Quý phi.", "Ánh hào quang đi kèm vô số lưỡi dao."
            news = f"👑 {player_label(self.user_id)} cứu giá thành công tại Ngự Hoa Viên!"
        else:
            deltas = ap_he_so_vay_ham(p, {"reputation": -15, "silver": -30, "scars": 1})
            scene, cons, after = "Quý phi đảo ngược tình thế, vu ngươi là kẻ đồng lõa.", "Mất ngân lượng, mất danh tiếng và mang vết nhơ.", "Suýt mất mạng vì lao ra thiếu tính toán."
            news = f"⛓️ {player_label(self.user_id)} bị vu oan ngược sau biến cố hồ sen!"
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 2", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "1. Lao ra cứu giá", scene, cons, after, deltas_str), view=None)
        await broadcast_server(interaction.guild, interaction.channel, news)
        await check_and_announce_rank_up(self.user_id, interaction.guild, interaction.channel)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="2. Mật báo Thái hậu", style=discord.ButtonStyle.success)
    async def ch2_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if "the_mien_tu" not in p["flags"]:
            p["flags"].append("the_mien_tu")
        cons = "Nhận Thẻ miễn tử và ngân lượng, nhưng mang nợ ân tình Thái hậu."
        deltas_str = apply_deltas(p, {"silver": 80})
        record_consequence(p, "Chương 2", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "2. Mật báo Thái hậu", "Ngươi trình báo kín trong đêm.", cons, "An toàn tạm thời, dây mơ rễ má ngày càng chặt.", deltas_str), view=None)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="3. Uy hiếp Quý phi", style=discord.ButtonStyle.primary)
    async def ch2_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if p["schemes"] >= 35:
            deltas = {"silver": 120, "schemes": 20, "scars": 1}
            scene, cons, after = "Quý phi cắn răng giao vàng để giữ thể diện.", "Ăn đậm ngân lượng và tâm kế, nhưng ký giao kèo máu.", "Tiền vào túi, oán khắc vào xương."
            news = "💰 Một thế lực ngầm vừa ép Quý phi phải nhả vàng bịt miệng!"
        else:
            deltas = ap_he_so_vay_ham(p, {"reputation": -20, "scars": 1})
            scene, cons, after = "Tâm kế chưa đủ sâu, ngươi bị Quý phi phản đòn ngay tại chỗ.", "Mất sạch uy tín trước mặt người hầu.", "Chơi dao đứt tay, hậu cung cười nhạo."
            news = None
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 2", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "3. Uy hiếp Quý phi", scene, cons, after, deltas_str), view=None)
        if news:
            await broadcast_server(interaction.guild, interaction.channel, news)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} chơi tiếp:", view=NextTurnView(self.user_id))

class RandomEventView(discord.ui.View):
    def __init__(self, target_id: int, event_data: dict):
        super().__init__(timeout=600)
        self.target_id = target_id
        self.event_data = event_data

        for idx, ch in enumerate(event_data["lua_chon"]):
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
            label_text, deltas, scene, cons, after, news = choice[:6]
            bay = choice[6] if len(choice) > 6 else None

            p = ensure_player(bot.data, self.target_id)
            deltas_str = apply_deltas(p, deltas)

            if bay and random.random() < bay["ty_le"]:
                bay_deltas = ap_he_so_vay_ham(p, bay["bien_dong"])
                bay_str = apply_deltas(p, bay_deltas)
                cons = f"{cons} | {bay['loi']} ({bay_str})"
                record_consequence(p, "Sập bẫy vây hãm", bay["loi"])

            record_consequence(p, self.event_data["tieu_de"], cons)
            save_data(bot.data)

            embed = build_consequence_embed(self.target_id, self.event_data["tieu_de"], label_text, scene, cons, after, deltas_str)
            await interaction.response.edit_message(embed=embed, view=None)
            if news:
                await broadcast_server(interaction.guild, interaction.channel, news.format(label=player_label(self.target_id)))
            if p["scars"] >= 3:
                await broadcast_server(interaction.guild, interaction.channel, f"🔥 {player_label(self.target_id)} đã tích đủ **3 vết nhơ** — cả hậu cung đang chờ ngày ngã ngựa!")
            await check_and_announce_rank_up(self.target_id, interaction.guild, interaction.channel)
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
        chance = min(0.75, max(0.25, (tgt["schemes"] + tgt["prestige"]) / 160))
        if random.random() < chance:
            apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -15, "scars": 1}))
            apply_deltas(tgt, {"reputation": 10})
            cons = f"Lật kèo thành công; {player_label(self.attacker_id)} mất danh tiếng và mang vết nhơ."
            msg = f"🔄 **LẬT KÈO!** {player_label(self.target_id)} vạch mặt {player_label(self.attacker_id)}!"
        else:
            apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"reputation": -10, "scars": 1}))
            cons = f"Phản đòn thất bại; {player_label(self.attacker_id)} càng đắc ý."
            msg = f"❌ **Phản đòn thất bại!** {player_label(self.target_id)} bị dồn ép."
        record_consequence(tgt, "Đối đầu mưu hại", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="⚔️ Hậu quả đối đầu", description=f"{msg}\n**⚠️ Hậu quả:** {cons}", color=discord.Color.red()), view=None)
        await broadcast_server(interaction.guild, interaction.channel, msg)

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
        apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"reputation": -12, "schemes": 8, "scars": 1}))
        apply_deltas(atk, {"merit": 10})
        cons = "Chịu thiệt trước mắt, tăng tâm kế để chờ ngày trả đũa."
        record_consequence(tgt, "Đối đầu mưu hại", cons)
        save_data(bot.data)
        msg = f"🌧️ {player_label(self.target_id)} chịu nhục trước {player_label(self.attacker_id)}."
        await interaction.response.edit_message(embed=discord.Embed(title="🌧️ Hậu quả nhẫn nhịn", description=f"{msg}\n**⚠️ Hậu quả:** {cons}", color=discord.Color.dark_grey()), view=None)
        await broadcast_server(interaction.guild, interaction.channel, msg)
        await check_and_announce_rank_up(self.attacker_id, interaction.guild, interaction.channel)

# ---------------- SLASH COMMANDS ----------------
@bot.tree.command(name="luat", description="Xem luật chơi giả lập cung đấu")
async def luat_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(RULES_TEXT)

@bot.tree.command(name="nhap-cung", description="Đăng ký nhân vật vào cung (bắt đầu từ Cung nữ)")
async def nhap_cung(interaction: discord.Interaction, ten_nhan_vat: Optional[str] = None):
    p = ensure_player(bot.data, interaction.user.id, default_name=ten_nhan_vat[:32] if ten_nhan_vat else interaction.user.display_name)
    if ten_nhan_vat:
        p["name"] = ten_nhan_vat[:32]
    save_data(bot.data)

    if p["chapter"] == 1:
        embed = discord.Embed(
            title="📜 CHƯƠNG 1: ĐÊM TUYỂN TÚ",
            description=(
                f"Chào mừng **{p['name']}** ({interaction.user.mention}) khởi đầu từ **Cung nữ**!\n\n"
                "*Một ma ma thân cận của Hoàng hậu lén dúi vào tay ngươi chiếc túi gấm, bảo hãy bỏ vào hành lý tiểu thư nhà Thượng thư.*\n\n**Ngươi chọn hướng nào?**"
            ),
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed, view=Chapter1View(interaction.user.id))
    elif p["chapter"] == 2 and p["merit"] >= 30:
        await interaction.response.send_message(embed=build_chapter2_embed(interaction.user.id), view=Chapter2View(interaction.user.id))
    else:
        await interaction.response.send_message(
            f"✨ **{p['name']}** ({interaction.user.mention}) — Bậc: **{p['rank']}** | Chương {p['chapter']} | Vết nhơ: **{p['scars']}**.",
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

    if p["chapter"] == 2 and p["merit"] >= 30:
        save_data(bot.data)
        await interaction.response.send_message(embed=build_chapter2_embed(interaction.user.id), view=Chapter2View(interaction.user.id))
        return

    ev = chon_su_kien_khong_lap(p, SU_KIEN_NOI_NHIP)
    save_data(bot.data)
    embed = discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(interaction.user.id)), color=discord.Color.teal())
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
    await broadcast_server(interaction.guild, interaction.channel, f"🐍 Sóng gió nổi lên: {player_label(interaction.user.id)} vừa chĩa mũi dùi vào {player_label(muc_tieu.id)}!")

@bot.tree.command(name="hach-toi", description="Dâng sớ hạch tội (có người khác thì đấu trực tiếp, vắng người thì đấu NPC)")
async def hach_toi(interaction: discord.Interaction, muc_tieu: Optional[discord.Member] = None, ly_do: str = "Tư thông bè phái, làm loạn hậu cung"):
    atk_id = interaction.user.id
    atk = ensure_player(bot.data, atk_id, default_name=interaction.user.display_name)
    others = [uid for uid in bot.data["players"].keys() if uid != str(atk_id)]

    if muc_tieu and muc_tieu.id != atk_id:
        tgt = ensure_player(bot.data, muc_tieu.id, default_name=muc_tieu.display_name)
        atk_power = atk["merit"] + atk["prestige"] + atk["schemes"]
        tgt_power = tgt["merit"] + tgt["prestige"] + tgt["schemes"]
        win_chance = min(0.8, max(0.25, 0.5 + (atk_power - tgt_power) / 400))

        if random.random() < win_chance:
            apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"merit": -15, "reputation": -10, "scars": 1}))
            apply_deltas(atk, {"merit": 12, "prestige": 6})
            cons = f"Hạch tội {player_label(muc_tieu.id)} thành công."
            record_consequence(atk, "Hạch tội", cons)
            record_consequence(tgt, "Bị hạch tội", f"Bị {player_label(atk_id)} đánh trúng.")
            save_data(bot.data)
            await broadcast_server(interaction.guild, interaction.channel, f"⚖️ {player_label(atk_id)} hạch tội {player_label(muc_tieu.id)} thành công: *\"{ly_do[:120]}\"*")
            await check_and_announce_rank_up(atk_id, interaction.guild, interaction.channel)
            await interaction.response.send_message(f"⚖️ {cons}")
        else:
            apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -12, "scars": 1}))
            apply_deltas(tgt, {"prestige": 8})
            cons = f"Hạch tội {player_label(muc_tieu.id)} bất thành, bị phản pháo ngược."
            record_consequence(atk, "Hạch tội thất bại", cons)
            save_data(bot.data)
            await broadcast_server(interaction.guild, interaction.channel, f"💥 {player_label(atk_id)} hạch tội {player_label(muc_tieu.id)} thất bại!")
            await interaction.response.send_message(f"💥 {cons}")
        return

    # Chế độ đơn thân (không chọn mục tiêu hoặc chưa có người chơi khác)
    npc_name, penalty_silver, npc_note = random.choice(NPC_RIVALS)
    if atk["silver"] >= penalty_silver and random.random() < 0.65:
        apply_deltas(atk, {"silver": -penalty_silver, "merit": 10, "prestige": 5})
        cons = f"Trấn áp {npc_name} thành công (-{penalty_silver} Ngân lượng, +10 Công trạng). {npc_note}"
        record_consequence(atk, "Đấu NPC", cons)
        save_data(bot.data)
        await check_and_announce_rank_up(atk_id, interaction.guild, interaction.channel)
        await interaction.response.send_message(f"🕯️ **Đơn thân ({len(others)} đối thủ):** {cons}")
    else:
        apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -8, "scars": 1}))
        cons = f"Bị {npc_name} ép ngược. {npc_note}"
        record_consequence(atk, "Đấu NPC", cons)
        save_data(bot.data)
        await interaction.response.send_message(f"🌧️ **Đơn thân:** {cons}")

@bot.tree.command(name="tranh-ngoi", description="Khiêu chiến giành ngôi Hoàng hậu (cần từ Quý phi hoặc dẫn đầu)")
async def tranh_ngoi(interaction: discord.Interaction):
    uid = interaction.user.id
    p = ensure_player(bot.data, uid, default_name=interaction.user.display_name)
    if p.get("rank_index", 0) < 4 and p.get("merit", 0) < 420:
        await interaction.response.send_message("Chưa đủ tư cách tranh ngôi (cần đạt **Quý phi** — 420 Công trạng).", ephemeral=True)
        return

    cur_emp_id = bot.data.get("empress_id")
    if not cur_emp_id or str(cur_emp_id) == str(uid):
        bot.data["empress_id"] = str(uid)
        bot.data["reign_count"] = bot.data.get("reign_count", 0) + 1
        save_data(bot.data)
        await broadcast_server(interaction.guild, interaction.channel, f"@everyone 👑 **{player_label(uid)}** chính thức đăng cơ ngôi **Hoàng hậu**!")
        await interaction.response.send_message("👑 Ngươi đã đăng cơ ngôi **Hoàng hậu**!")
        return

    emp = ensure_player(bot.data, int(cur_emp_id))
    atk_score = p["merit"] + p["schemes"] * 1.5 + p["prestige"]
    def_score = emp["merit"] + emp["schemes"] * 1.5 + emp["prestige"]
    chance = min(0.7, max(0.2, 0.45 + (atk_score - def_score) / 600))
    if random.random() < chance:
        bot.data["empress_id"] = str(uid)
        bot.data["reign_count"] = bot.data.get("reign_count", 0) + 1
        apply_deltas(emp, {"reputation": -20, "scars": 2})
        record_consequence(p, "Đăng cơ", f"Lật đổ {player_label(int(cur_emp_id))} giành ngôi Hoàng hậu.")
        save_data(bot.data)
        await broadcast_server(interaction.guild, interaction.channel, f"@everyone 👑 **BINH BIẾN HẬU CUNG!** {player_label(uid)} lật đổ {player_label(int(cur_emp_id))}, lên ngôi **Hoàng hậu**!")
        await interaction.response.send_message("👑 Lật ngôi thành công! Ngươi là **Hoàng hậu** mới.")
    else:
        apply_deltas(p, ap_he_so_vay_ham(p, {"merit": -35, "reputation": -15, "scars": 2}))
        save_data(bot.data)
        await broadcast_server(interaction.guild, interaction.channel, f"⚔️ {player_label(uid)} tranh ngôi thất bại trước {player_label(int(cur_emp_id))}!")
        await interaction.response.send_message("⚔️ Tranh ngôi thất bại, bị dội ngược hậu quả nặng!")

@bot.tree.command(name="bang-xep-hang", description="Xem bảng xếp hạng hậu cung (Hoàng hậu, Quý phi, các bậc)")
async def bang_xep_hang(interaction: discord.Interaction):
    players = bot.data.get("players", {})
    if not players:
        await interaction.response.send_message("Hậu cung hiện chưa có ai nhập cung.", ephemeral=True)
        return

    ranked = sorted(
        players.items(),
        key=lambda item: (item[1].get("merit", 0), item[1].get("prestige", 0), item[1].get("schemes", 0)),
        reverse=True,
    )
    empress_id = bot.data.get("empress_id")
    if empress_id and str(empress_id) in players:
        emp = players[str(empress_id)]
        empress_line = f"👑 **Hoàng hậu:** {emp.get('name', 'Vô danh')} (<@{empress_id}>) — *{emp.get('merit', 0)} Công trạng*"
    else:
        top_uid, top_p = ranked[0]
        empress_line = f"👑 **Ngôi vị đang bỏ trống** — Dẫn đầu: **{top_p.get('name', 'Vô danh')}** (<@{top_uid}>)"

    lines = []
    qu_phi_seen = False
    for idx, (uid_str, p) in enumerate(ranked[:10]):
        merit = p.get("merit", 0)
        scars = p.get("scars", 0)
        is_first_qp = False
        if get_rank(merit) == "Quý phi" and not qu_phi_seen and uid_str != str(empress_id):
            qu_phi_seen = True
            is_first_qp = True
        title = display_title_for_player(uid_str, p, is_top_qu_phi=is_first_qp)
        lines.append(
            f"{rank_badge(idx)} **{p.get('name', 'Vô danh')}** (<@{uid_str}>) — **{title}**\n"
            f"   Công: `{merit}` | Uy vọng: `{p.get('prestige', 0)}` | Tâm kế: `{p.get('schemes', 0)}` | Vết nhơ: `{scars}`"
        )

    embed = discord.Embed(title="🏯 BẢNG PHONG VỊ HẬU CUNG", description=f"{empress_line}\n\n" + "\n".join(lines), color=discord.Color.gold())
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="trang-thai", description="Xem chỉ số nhân vật và điều kiện thăng bậc")
async def trang_thai(interaction: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    target = nguoi_choi or interaction.user
    p = ensure_player(bot.data, target.id, default_name=target.display_name)
    save_data(bot.data)
    nxt = next_rank_info(p["merit"])
    if nxt:
        ok, note = kiem_tra_dieu_kien_thang_bac(p, int(p.get("rank_index", 0)) + 1)
        nxt_str = f"{nxt[0]} ({nxt[1]} công) — {'Đủ cửa' if ok else note}"
    else:
        nxt_str = "Đã chạm đỉnh"

    embed = discord.Embed(title=f"Hồ sơ: {p['name']} ({target.display_name})", color=discord.Color.purple())
    embed.add_field(name="Chức vị", value=display_title_for_player(str(target.id), p), inline=True)
    embed.add_field(name="Ngân lượng", value=str(p["silver"]), inline=True)
    embed.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    embed.add_field(name="Danh tiếng", value=str(p["reputation"]), inline=True)
    embed.add_field(name="Tâm kế / Uy vọng", value=f"{p['schemes']} / {p['prestige']}", inline=True)
    embed.add_field(name="Vết nhơ", value=str(p["scars"]), inline=True)
    embed.add_field(name="Bậc kế tiếp", value=nxt_str, inline=False)
    embed.add_field(name="Cốt truyện", value=f"Chương {p['chapter']} — {p['route']}", inline=False)
    if p["flags"]:
        embed.add_field(name="Vật phẩm ẩn", value=format_flags(p["flags"]), inline=False)
    if p["history"]:
        embed.add_field(name="Sổ hậu quả gần đây", value="\n".join(f"• {h}" for h in p["history"][-3:])[:1000], inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ho-so-hau-qua", description="Xem toàn bộ sổ hậu quả đã ghi")
async def ho_so_hau_qua(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id, default_name=interaction.user.display_name)
    hist = p.get("history", [])
    if not hist:
        await interaction.response.send_message("Chưa có hậu quả nào được ghi.", ephemeral=True)
        return
    text = "\n".join(f"• {h}" for h in hist)[-1800:]
    await interaction.response.send_message(f"📓 **Sổ hậu quả của {p['name']}:**\n{text}", ephemeral=True)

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
    await check_and_announce_rank_up(interaction.user.id, interaction.guild, interaction.channel)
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
        p = ensure_player(bot.data, target_id)
        idx = int(p.get("rank_index", 0))
        bac = "cao" if (bot.data.get("empress_id") == target_id_str or idx >= 3) else ("trung" if idx >= 1 else "thap")
        ev = chon_su_kien_khong_lap(p, SU_KIEN_THEO_BAC[bac])
        save_data(bot.data)
        for guild in bot.guilds:
            channel = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
            if channel:
                embed = discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(target_id)), color=discord.Color.gold())
                await channel.send(content=f"🔔 <@{target_id}>, sóng gió vừa ập tới **{p.get('name', 'Vô danh')}**!", embed=embed, view=RandomEventView(target_id, ev))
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
