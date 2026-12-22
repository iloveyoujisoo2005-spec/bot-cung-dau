import asyncio
import json
import os
import random
import time
from typing import Dict, Any, Optional

import discord
from discord import app_commands
from aiohttp import web, ClientSession

from kich_ban_cung_dau import SU_KIEN_NOI_NHIP, SU_KIEN_THEO_BAC, SU_KIEN_HOANG_HAU
from chuong_cung_dau import CHUONG_TRUYEN, DRAMA_50_CHUONG, DRAMA_THEO_CHUONG

DATA_FILE = "cung_dau_data.json"
NEWS_CHANNEL_NAME = "tin-tuc-cung-dinh"

EVENT_INTERVAL_MIN = 90
EVENT_INTERVAL_MAX = 180
CONTINUE_COOLDOWN = 0
RUMOR_COOLDOWN = 0
THINHAN_COOLDOWN = 15

BAC_DIEU_KIEN = {
    0: {"ten": "Cung nữ",     "cong": 0,   "danh_tieng": 0,  "toi_da_vet_nho": 99, "he_so": 1.00},
    1: {"ten": "Thường tại",  "cong": 60,  "danh_tieng": 25, "toi_da_vet_nho": 6,  "he_so": 1.20},
    2: {"ten": "Tài nhân",    "cong": 150, "danh_tieng": 35, "toi_da_vet_nho": 5,  "he_so": 1.45},
    3: {"ten": "Chiêu nghi",  "cong": 270, "danh_tieng": 45, "toi_da_vet_nho": 4,  "he_so": 1.75},
    4: {"ten": "Quý phi",     "cong": 420, "danh_tieng": 55, "toi_da_vet_nho": 3,  "he_so": 2.10},
    5: {"ten": "Hoàng hậu",   "cong": 600, "danh_tieng": 65, "toi_da_vet_nho": 2,  "he_so": 2.50},
}

RANKS = [(BAC_DIEU_KIEN[i]["ten"], BAC_DIEU_KIEN[i]["cong"]) for i in range(len(BAC_DIEU_KIEN))]

RULES_TEXT = (
    "📜 **CHIẾU CÁO HẬU CUNG — LUẬT CHƠI**\n"
    "1. **Khởi đầu:** Mọi người đều bắt đầu từ **Cung nữ**. Dùng `/nhap-cung` (đổi tên bằng `/doi-ten`).\n"
    "2. **3 chương & 50 drama:** Dùng `/chuong` để mở cốt truyện/drama theo chương hiện tại.\n"
    "3. **Thăng bậc 3 cửa:** Công trạng + Danh tiếng tối thiểu + trần Vết nhơ. Đỉnh cấp: **Hoàng hậu**.\n"
    "4. **Tranh đấu:** `/muu-hai`, `/hach-toi` (có người khác thì đấu trực tiếp, vắng người thì đấu NPC), `/tranh-ngoi`."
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
    "phuong_an_huyet": "Phượng ấn huyết thệ",
}

NPC_RIVALS = [
    ("Phe Dư Luận Chính Cung", 40, "Sổ đen đang chĩa mũi dùi về phía ngươi."),
    ("Quản Sự Sổ Đen", 25, "Từng dòng công trạng bị đem ra mổ xẻ trước mặt mọi người."),
    ("Cung Nữ Đứng Sau Rèm", 35, "Lời xì xầm lan nhanh hơn cả bước chân thị vệ."),
]

def default_data() -> Dict[str, Any]:
    return {"empress_id": None, "empress_shield": 100, "reign_count": 0, "players": {}, "rumors": []}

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
            "rank": "Cung nữ", "rank_index": 0,
            "silver": 100, "merit": 0, "reputation": 50, "schemes": 20, "prestige": 20,
            "last_thinhan": 0, "last_rumor": 0, "last_ulti": 0, "last_online_event": 0,
            "chapter": 1, "route": "Chưa rõ", "flags": [], "scars": 0, "history": [], "seen_events": [],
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
    return RANKS[idx + 1] if idx + 1 < len(RANKS) else None

def kiem_tra_dieu_kien_thang_bac(p: Dict[str, Any], target_idx: int) -> tuple[bool, str]:
    req = BAC_DIEU_KIEN.get(target_idx)
    if not req:
        return False, "Đã chạm đỉnh."
    cong, dt, vn = p.get("merit", 0), p.get("reputation", 0), p.get("scars", 0)
    ly_do = []
    if cong < req["cong"]:
        ly_do.append(f"thiếu {req['cong'] - cong} Công trạng")
    if dt < req["danh_tieng"]:
        ly_do.append(f"Danh tiếng cần ít nhất {req['danh_tieng']} (hiện {dt})")
    if vn > req["toi_da_vet_nho"]:
        ly_do.append(f"Vết nhơ quá nặng ({vn}/{req['toi_da_vet_nho']})")
    return (False, "Chưa thể thăng bậc: " + "; ".join(ly_do) + ".") if ly_do else (True, "Đủ điều kiện.")

def ap_he_so_vay_ham(p: Dict[str, Any], deltas: Dict[str, int]) -> Dict[str, int]:
    idx = int(p.get("rank_index", 0))
    he_so = BAC_DIEU_KIEN.get(idx, BAC_DIEU_KIEN[0])["he_so"]
    ket_qua: Dict[str, int] = {}
    for k, v in deltas.items():
        ket_qua[k] = int(round(v * he_so)) if (v < 0 and k in ("silver", "merit", "reputation")) else v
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
    p["seen_events"] = p["seen_events"][-120:]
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
        p[k] = max(0, min(100, p[k])) if k == "reputation" else max(0, p[k])
        sign = "+" if v > 0 else ""
        parts.append(f"{sign}{v} {STAT_LABELS.get(k, k)}")
    return ", ".join(parts) if parts else "Không đổi"

def player_label(user_id: int) -> str:
    p = bot.data["players"].get(str(user_id), {})
    return f"**{p.get('name', 'Vô danh tú nữ')}** (<@{user_id}>)"

async def broadcast_server(guild: Optional[discord.Guild], fallback_channel: Optional[discord.abc.Messageable], text: str) -> None:
    msg = f"📣 {text}"
    if guild:
        news_ch = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
        if news_ch:
            await news_ch.send(msg)
            return
    if fallback_channel:
        await fallback_channel.send(msg)

async def check_and_announce_rank_up(user_id: int, guild: Optional[discord.Guild], fallback_channel: Optional[discord.abc.Messageable]) -> Optional[str]:
    p = ensure_player(bot.data, user_id)
    cur_idx = int(p.get("rank_index", 0))
    target_idx = get_rank_index(p.get("merit", 0))
    if target_idx <= cur_idx:
        return None
    announced = None
    while cur_idx < target_idx:
        ok, _ = kiem_tra_dieu_kien_thang_bac(p, cur_idx + 1)
        if not ok:
            break
        old_name = BAC_DIEU_KIEN[cur_idx]["ten"]
        cur_idx += 1
        new_name = BAC_DIEU_KIEN[cur_idx]["ten"]
        p["rank_index"], p["rank"] = cur_idx, new_name
        announced = new_name
        if cur_idx == 5 and not bot.data.get("empress_id"):
            bot.data["empress_id"] = str(user_id)
            bot.data["reign_count"] = bot.data.get("reign_count", 0) + 1
        record_consequence(p, "Thăng vị", f"Từ {old_name} lên {new_name}.")
        embed = discord.Embed(title="🏯 CHIẾU CÁO THĂNG VỊ TOÀN CUNG", description=f"{player_label(user_id)} thăng từ **{old_name}** lên **{new_name}**!", color=discord.Color.gold())
        news_ch = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME) if guild else None
        if news_ch:
            await news_ch.send(content=f"@everyone 🏮 **HỶ TÍN HẬU CUNG!** {player_label(user_id)} thăng **{new_name}**!", embed=embed)
        elif fallback_channel:
            await fallback_channel.send(content=f"🏮 **HỶ TÍN HẬU CUNG!** {player_label(user_id)} thăng **{new_name}**!", embed=embed)
    if announced:
        save_data(bot.data)
    return announced

def rank_badge(idx: int) -> str:
    return {0: "🥇", 1: "🥈", 2: "🥉"}.get(idx, "▫️")

def display_title_for_player(user_id_str: str, p: Dict[str, Any], is_top_qu_phi: bool = False) -> str:
    if str(bot.data.get("empress_id")) == user_id_str or int(p.get("rank_index", 0)) >= 5:
        return "Hoàng hậu"
    base_rank = p.get("rank") or get_rank(p.get("merit", 0))
    return "Đệ nhất Quý phi" if (base_rank == "Quý phi" and is_top_qu_phi) else base_rank

class CungDauBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        self.data = load_data()

    async def setup_hook(self):
        await self.tree.sync()

bot = CungDauBot()

def build_chapter2_embed(user_id: int) -> discord.Embed:
    p = ensure_player(bot.data, user_id)
    bonus = "\n*🗡️ Mật chứng bọc gấm nóng rực trong tay.*" if "mat_chung_boc_gam" in p.get("flags", []) else ""
    return discord.Embed(title="🍵 CHƯƠNG 2: CHÉN TRÀ ĐỘC TẠI NGỰ HOA VIÊN", description=f"{player_label(user_id)} thấy **Quý phi** sai người pha độc.{bonus}\n\n**Ngươi chọn hướng nào?**", color=discord.Color.dark_purple())

def build_chapter3_embed(user_id: int) -> discord.Embed:
    return discord.Embed(title="👑 CHƯƠNG 3: ĐÊM PHẾ HẬU & TRANH PHƯỢNG ẤN", description=f"Hồi kết nổ ra: {player_label(user_id)} đứng trước mật chiếu ép giao phượng ấn.\n\n**Ngươi chọn canh bạc nào?**", color=discord.Color.red())

def build_consequence_embed(user_id: int, title: str, choice_label: str, scene: str, consequence: str, aftermath: str, deltas_str: str) -> discord.Embed:
    return discord.Embed(
        title=f"📌 Hậu quả — {title}",
        description=f"{player_label(user_id)} chọn: **{choice_label}**\n*{scene}*\n\n**⚠️ Hậu quả:** {consequence}\n**🕯️ Hệ lụy:** {aftermath}\n**📊 Biến động:** {deltas_str}",
        color=discord.Color.gold(),
    )

class NextTurnView(discord.ui.View):
    def __init__(self, user_id: int, next_chapter: Optional[int] = None):
        super().__init__(timeout=300)
        self.user_id = user_id
        if next_chapter == 2:
            btn = discord.ui.Button(label="📜 Vào Chương 2 ngay", style=discord.ButtonStyle.success)
            btn.callback = self.open_ch2
            self.add_item(btn)
        elif next_chapter == 3:
            btn = discord.ui.Button(label="👑 Vào Chương 3 ngay", style=discord.ButtonStyle.danger)
            btn.callback = self.open_ch3
            self.add_item(btn)

    async def _check_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lượt của người khác!", ephemeral=True)
            return False
        return True

    async def open_ch2(self, interaction: discord.Interaction):
        if await self._check_owner(interaction):
            await interaction.response.send_message(embed=build_chapter2_embed(self.user_id), view=Chapter2View(self.user_id))

    async def open_ch3(self, interaction: discord.Interaction):
        if await self._check_owner(interaction):
            await interaction.response.send_message(embed=build_chapter3_embed(self.user_id), view=Chapter3View(self.user_id))

    @discord.ui.button(label="⚡ Chơi tiếp lượt kế", style=discord.ButtonStyle.primary)
    async def play_next(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._check_owner(interaction):
            return
        p = ensure_player(bot.data, self.user_id)
        pool = DRAMA_THEO_CHUONG.get(p.get("chapter", 1), DRAMA_50_CHUONG)
        ev = chon_su_kien_khong_lap(p, pool)
        save_data(bot.data)
        embed = discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(self.user_id)), color=discord.Color.teal())
        await interaction.response.send_message(content=f"⚡ {interaction.user.mention}, drama chương {p.get('chapter', 1)}!", embed=embed, view=RandomEventView(self.user_id, ev))

class Chapter1View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    async def _resolve(self, interaction: discord.Interaction, label: str, route: str, deltas: Dict[str, int], scene: str, cons: str, after: str, flag: Optional[str], news: str):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["route"], p["chapter"] = route, 2
        if flag and flag not in p["flags"]:
            p["flags"].append(flag)
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 1", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, f"Chương 1 ({route})", label, scene, cons, after, deltas_str), view=None)
        await broadcast_server(interaction.guild, interaction.channel, news.format(label=player_label(self.user_id)))
        await check_and_announce_rank_up(self.user_id, interaction.guild, interaction.channel)
        nxt = 2 if p["merit"] >= CHUONG_TRUYEN[2]["dieu_kien_cong_trinh"] else None
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} đi tiếp:", view=NextTurnView(self.user_id, nxt))

    @discord.ui.button(label="A. Nhận túi gấm & gài bẫy", style=discord.ButtonStyle.danger)
    async def opt_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._resolve(interaction, "A. Nhận túi gấm & gài bẫy", "Tâm cơ / Quyền thần", {"silver": 50, "schemes": 15, "reputation": -10, "scars": 1}, "Ngươi gài túi gấm vào hành lý đối thủ.", "Có bạc và mưu kế nhưng mang vết nhơ.", "Phe địch ghi hận.", None, "🌑 {label} mở màn bằng đòn gài bẫy!")

    @discord.ui.button(label="B. Cảnh báo tiểu thư kia", style=discord.ButtonStyle.success)
    async def opt_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._resolve(interaction, "B. Cảnh báo tiểu thư kia", "Nghĩa khí / Liên minh", {"prestige": 20, "reputation": 15}, "Ngươi báo trước cho đối thủ thoát nạn.", "Tăng uy vọng nhưng bị chính cung soi mói.", "Có đồng minh danh giá.", "dong_minh_thuong_thu", "🪷 {label} chọn nghĩa khí!")

    @discord.ui.button(label="C. Giấu làm mật chứng riêng", style=discord.ButtonStyle.primary)
    async def opt_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._resolve(interaction, "C. Giấu làm mật chứng riêng", "Kẻ săn mồi / Hắc hóa", {"schemes": 10, "prestige": 10, "scars": 1}, "Ngươi cất kín túi gấm vào đáy hộp.", "Nắm át chủ bài nhưng không ai tin tưởng.", "Đứng giữa lằn ranh sinh tử.", "mat_chung_boc_gam", "🗡️ {label} giấu mật chứng riêng!")

class Chapter2View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    @discord.ui.button(label="1. Lao ra cứu giá", style=discord.ButtonStyle.danger)
    async def ch2_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        deltas = {"merit": 40, "reputation": 15} if random.random() < 0.55 else ap_he_so_vay_ham(p, {"reputation": -15, "silver": -30, "scars": 1})
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 2", "Xử lý biến cố trà độc.")
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "1. Lao ra cứu giá", "Ngự hoa viên náo loạn.", "Kết cục đã định.", "Sóng gió dồn về Chương 3.", deltas_str), view=None)
        await check_and_announce_rank_up(self.user_id, interaction.guild, interaction.channel)
        nxt = 3 if p["merit"] >= CHUONG_TRUYEN[3]["dieu_kien_cong_trinh"] else None
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} đi tiếp:", view=NextTurnView(self.user_id, nxt))

    @discord.ui.button(label="2. Mật báo Thái hậu", style=discord.ButtonStyle.success)
    async def ch2_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if "the_mien_tu" not in p["flags"]:
            p["flags"].append("the_mien_tu")
        deltas_str = apply_deltas(p, {"silver": 80, "prestige": 10})
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "2. Mật báo Thái hậu", "Trình báo kín trong đêm.", "Nhận Thẻ miễn tử.", "Nợ ân tình Thái hậu.", deltas_str), view=None)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} đi tiếp:", view=NextTurnView(self.user_id))

    @discord.ui.button(label="3. Uy hiếp Quý phi", style=discord.ButtonStyle.primary)
    async def ch2_c(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        deltas = {"silver": 120, "schemes": 20, "scars": 1} if p["schemes"] >= 35 else ap_he_so_vay_ham(p, {"reputation": -20, "scars": 1})
        deltas_str = apply_deltas(p, deltas)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 2", "3. Uy hiếp Quý phi", "Đối mặt trực diện.", "Kết cục đẫm mùi thuốc súng.", "Hậu cung chia phe.", deltas_str), view=None)
        await interaction.followup.send(content=f"➡️ {interaction.user.mention} đi tiếp:", view=NextTurnView(self.user_id))

class Chapter3View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    @discord.ui.button(label="1. Giữ phượng ấn, lật phe đối địch", style=discord.ButtonStyle.danger)
    async def ch3_a(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        win = (p["merit"] + p["schemes"] + p["prestige"]) >= 500 or random.random() < 0.5
        if win:
            deltas = {"merit": 120, "prestige": 40, "scars": 1}
            if "phuong_an_huyet" not in p["flags"]:
                p["flags"].append("phuong_an_huyet")
            bot.data["empress_id"] = str(self.user_id)
            p["rank_index"], p["rank"] = 5, "Hoàng hậu"
            cons = "Giữ vững ngai vàng trước liên minh vây hãm!"
            news = f"@everyone 👑 **HỒI KẾT:** {player_label(self.user_id)} bẻ gãy vây hãm, chốt ngôi **Hoàng hậu**!"
        else:
            deltas = ap_he_so_vay_ham(p, {"merit": -80, "reputation": -25, "scars": 2})
            cons = "Sập bẫy phế hậu, bị đánh bật khỏi trung tâm quyền lực."
            news = f"⛓️ {player_label(self.user_id)} thất bại trong đêm tranh phượng ấn!"
        deltas_str = apply_deltas(p, deltas)
        record_consequence(p, "Chương 3", cons)
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 3", "1. Giữ phượng ấn", "Đại điện nín thở.", cons, "Ván cờ định đoạt.", deltas_str), view=None)
        await broadcast_server(interaction.guild, interaction.channel, news)
        await check_and_announce_rank_up(self.user_id, interaction.guild, interaction.channel)

    @discord.ui.button(label="2. Liên minh hoàng tộc, chia quyền", style=discord.ButtonStyle.success)
    async def ch3_b(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        deltas_str = apply_deltas(p, {"merit": 60, "reputation": 20, "silver": -60})
        record_consequence(p, "Chương 3", "Ký hòa ước giữ thế lực.")
        save_data(bot.data)
        await interaction.response.edit_message(embed=build_consequence_embed(self.user_id, "Chương 3", "2. Liên minh hoàng tộc", "Rèm gấm buông xuống.", "Giữ được mạng và bậc cao.", "Quyền lực chia sẻ.", deltas_str), view=None)
        await check_and_announce_rank_up(self.user_id, interaction.guild, interaction.channel)

class RandomEventView(discord.ui.View):
    def __init__(self, target_id: int, event_data: dict):
        super().__init__(timeout=600)
        self.target_id, self.event_data = target_id, event_data
        for idx, ch in enumerate(event_data["lua_chon"]):
            btn = discord.ui.Button(label=ch[0][:80], style=[discord.ButtonStyle.primary, discord.ButtonStyle.success, discord.ButtonStyle.danger][idx % 3], custom_id=f"sk_{target_id}_{idx}_{int(time.time()*1000)}")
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
                bay_str = apply_deltas(p, ap_he_so_vay_ham(p, bay["bien_dong"]))
                cons = f"{cons} | {bay['loi']} ({bay_str})"
                record_consequence(p, "Sập bẫy", bay["loi"])
            record_consequence(p, self.event_data["tieu_de"], cons)
            save_data(bot.data)
            await interaction.response.edit_message(embed=build_consequence_embed(self.target_id, self.event_data["tieu_de"], label_text, scene.format(label=player_label(self.target_id)), cons, after, deltas_str), view=None)
            if news:
                await broadcast_server(interaction.guild, interaction.channel, news.format(label=player_label(self.target_id)))
            await check_and_announce_rank_up(self.target_id, interaction.guild, interaction.channel)
            nxt = 2 if (p["chapter"] == 2 and p["merit"] >= 30) else (3 if (p["chapter"] == 3 and p["merit"] >= 120) else None)
            await interaction.followup.send(content=f"➡️ {interaction.user.mention} đi tiếp:", view=NextTurnView(self.target_id, nxt))
        return callback

class SabotageResponseView(discord.ui.View):
    def __init__(self, attacker_id: int, target_id: int, scheme_text: str):
        super().__init__(timeout=600)
        self.attacker_id, self.target_id, self.scheme_text = attacker_id, target_id, scheme_text

    @discord.ui.button(label="⚖️ Phản đòn lật kèo (40 ngân lượng)", style=discord.ButtonStyle.danger)
    async def counter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Chỉ nạn nhân được tag mới có thể chọn!", ephemeral=True)
            return
        atk, tgt = ensure_player(bot.data, self.attacker_id), ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 40:
            await interaction.response.send_message("Không đủ 40 ngân lượng!", ephemeral=True)
            return
        tgt["silver"] -= 40
        if random.random() < min(0.75, max(0.25, (tgt["schemes"] + tgt["prestige"]) / 160)):
            apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -15, "scars": 1}))
            msg = f"🔄 **LẬT KÈO!** {player_label(self.target_id)} vạch mặt {player_label(self.attacker_id)}!"
        else:
            apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"reputation": -10, "scars": 1}))
            msg = f"❌ **Phản đòn thất bại!** {player_label(self.target_id)} bị dồn ép."
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="⚔️ Hậu quả đối đầu", description=msg, color=discord.Color.red()), view=None)
        await broadcast_server(interaction.guild, interaction.channel, msg)

    @discord.ui.button(label="💰 Đút lót ém nhẹm (30 ngân lượng)", style=discord.ButtonStyle.primary)
    async def bribe(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Chỉ nạn nhân được tag mới có thể chọn!", ephemeral=True)
            return
        tgt = ensure_player(bot.data, self.target_id)
        if tgt["silver"] < 30:
            await interaction.response.send_message("Không đủ 30 ngân lượng!", ephemeral=True)
            return
        tgt["silver"] -= 30
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="🤫 Đút lót", description=f"{player_label(self.target_id)} tốn 30 ngân lượng ém nhẹm.", color=discord.Color.blurple()), view=None)

    @discord.ui.button(label="😢 Nhẫn nhịn chịu nhục", style=discord.ButtonStyle.secondary)
    async def endure(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Chỉ nạn nhân được tag mới có thể chọn!", ephemeral=True)
            return
        tgt, atk = ensure_player(bot.data, self.target_id), ensure_player(bot.data, self.attacker_id)
        apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"reputation": -12, "schemes": 8, "scars": 1}))
        apply_deltas(atk, {"merit": 10})
        save_data(bot.data)
        await interaction.response.edit_message(embed=discord.Embed(title="🌧️ Nhẫn nhịn", description=f"{player_label(self.target_id)} chịu nhục trước {player_label(self.attacker_id)}.", color=discord.Color.dark_grey()), view=None)

@bot.tree.command(name="luat", description="Xem luật chơi giả lập cung đấu")
async def luat_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(RULES_TEXT)

@bot.tree.command(name="chuong", description="Xem tiến độ 3 chương và rút 1 drama trong chương hiện tại")
async def chuong_cmd(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id, default_name=interaction.user.display_name)
    ch_idx = int(p.get("chapter", 1))
    info = CHUONG_TRUYEN.get(ch_idx, CHUONG_TRUYEN[1])
    ev = chon_su_kien_khong_lap(p, DRAMA_THEO_CHUONG.get(ch_idx, DRAMA_50_CHUONG))
    save_data(bot.data)
    embed = discord.Embed(title=f"{info['ten']} — {ev['tieu_de']}", description=f"*{info['mo_ta']}*\n\n" + ev["mo_ta"].format(label=player_label(interaction.user.id)), color=discord.Color.purple())
    await interaction.response.send_message(embed=embed, view=RandomEventView(interaction.user.id, ev))

@bot.tree.command(name="nhap-cung", description="Đăng ký nhân vật vào cung (bắt đầu từ Cung nữ)")
async def nhap_cung(interaction: discord.Interaction, ten_nhan_vat: Optional[str] = None):
    p = ensure_player(bot.data, interaction.user.id, default_name=ten_nhan_vat[:32] if ten_nhan_vat else interaction.user.display_name)
    if ten_nhan_vat:
        p["name"] = ten_nhan_vat[:32]
    save_data(bot.data)
    if p["chapter"] == 1:
        embed = discord.Embed(title="📜 CHƯƠNG 1: ĐÊM TUYỂN TÚ", description=f"Chào mừng **{p['name']}** ({interaction.user.mention}) khởi đầu từ **Cung nữ**!", color=discord.Color.gold())
        await interaction.response.send_message(embed=embed, view=Chapter1View(interaction.user.id))
    elif p["chapter"] == 2:
        await interaction.response.send_message(embed=build_chapter2_embed(interaction.user.id), view=Chapter2View(interaction.user.id))
    else:
        await interaction.response.send_message(embed=build_chapter3_embed(interaction.user.id), view=Chapter3View(interaction.user.id))

@bot.tree.command(name="doi-ten", description="Đổi tên nhân vật trong game")
async def doi_ten(interaction: discord.Interaction, ten_moi: str):
    p = ensure_player(bot.data, interaction.user.id)
    p["name"] = ten_moi[:32]
    save_data(bot.data)
    await interaction.response.send_message(f"🪪 Đã đổi tên thành **{p['name']}**.")

@bot.tree.command(name="di-tiep", description="Chơi tiếp drama theo chương hiện tại")
async def di_tiep(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id, default_name=interaction.user.display_name)
    pool = DRAMA_THEO_CHUONG.get(p.get("chapter", 1), DRAMA_50_CHUONG)
    ev = chon_su_kien_khong_lap(p, pool)
    save_data(bot.data)
    embed = discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(interaction.user.id)), color=discord.Color.teal())
    await interaction.response.send_message(content=f"⚡ {interaction.user.mention}!", embed=embed, view=RandomEventView(interaction.user.id, ev))

@bot.tree.command(name="muu-hai", description="Đổ oan / gài bẫy người chơi khác cùng server")
async def muu_hai(interaction: discord.Interaction, muc_tieu: discord.Member, noi_dung: str):
    if muc_tieu.id == interaction.user.id:
        await interaction.response.send_message("Không thể tự mưu hại chính mình!", ephemeral=True)
        return
    ensure_player(bot.data, interaction.user.id)
    ensure_player(bot.data, muc_tieu.id, default_name=muc_tieu.display_name)
    save_data(bot.data)
    embed = discord.Embed(title="🐍 BỊ ĐỔ OAN GIỮA HẬU CUNG", description=f"{player_label(interaction.user.id)} gài bẫy {player_label(muc_tieu.id)}:\n> *\"{noi_dung[:200]}\"*", color=discord.Color.dark_red())
    await interaction.response.send_message(content=f"🚨 {muc_tieu.mention}!", embed=embed, view=SabotageResponseView(interaction.user.id, muc_tieu.id, noi_dung))

@bot.tree.command(name="hach-toi", description="Dâng sớ hạch tội (có người khác thì đấu trực tiếp, vắng người thì đấu NPC)")
async def hach_toi(interaction: discord.Interaction, muc_tieu: Optional[discord.Member] = None, ly_do: str = "Tư thông bè phái"):
    atk_id = interaction.user.id
    atk = ensure_player(bot.data, atk_id, default_name=interaction.user.display_name)
    if muc_tieu and muc_tieu.id != atk_id:
        tgt = ensure_player(bot.data, muc_tieu.id, default_name=muc_tieu.display_name)
        win_chance = min(0.8, max(0.25, 0.5 + ((atk["merit"] + atk["prestige"] + atk["schemes"]) - (tgt["merit"] + tgt["prestige"] + tgt["schemes"])) / 400))
        if random.random() < win_chance:
            apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"merit": -15, "reputation": -10, "scars": 1}))
            apply_deltas(atk, {"merit": 12, "prestige": 6})
            msg = f"⚖️ {player_label(atk_id)} hạch tội {player_label(muc_tieu.id)} thành công: *\"{ly_do[:120]}\"*"
        else:
            apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -12, "scars": 1}))
            msg = f"💥 {player_label(atk_id)} hạch tội {player_label(muc_tieu.id)} thất bại!"
        save_data(bot.data)
        await broadcast_server(interaction.guild, interaction.channel, msg)
        await check_and_announce_rank_up(atk_id, interaction.guild, interaction.channel)
        await interaction.response.send_message(msg)
        return
    npc_name, penalty_silver, npc_note = random.choice(NPC_RIVALS)
    if atk["silver"] >= penalty_silver and random.random() < 0.65:
        apply_deltas(atk, {"silver": -penalty_silver, "merit": 10, "prestige": 5})
        msg = f"🕯️ **Đơn thân:** Trấn áp {npc_name} thành công (+10 Công trạng). {npc_note}"
    else:
        apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -8, "scars": 1}))
        msg = f"🌧️ **Đơn thân:** Bị {npc_name} ép ngược. {npc_note}"
    save_data(bot.data)
    await check_and_announce_rank_up(atk_id, interaction.guild, interaction.channel)
    await interaction.response.send_message(msg)

@bot.tree.command(name="tranh-ngoi", description="Khiêu chiến giành ngôi Hoàng hậu (cần từ Quý phi trở lên)")
async def tranh_ngoi(interaction: discord.Interaction):
    uid = interaction.user.id
    p = ensure_player(bot.data, uid, default_name=interaction.user.display_name)
    if p.get("rank_index", 0) < 4 and p.get("merit", 0) < 420:
        await interaction.response.send_message("Cần đạt **Quý phi** (420 Công trạng) mới được tranh ngôi.", ephemeral=True)
        return
    cur_emp_id = bot.data.get("empress_id")
    if not cur_emp_id or str(cur_emp_id) == str(uid):
        bot.data["empress_id"] = str(uid)
        p["rank_index"], p["rank"] = 5, "Hoàng hậu"
        save_data(bot.data)
        await broadcast_server(interaction.guild, interaction.channel, f"@everyone 👑 {player_label(uid)} đăng cơ **Hoàng hậu**!")
        await interaction.response.send_message("👑 Ngươi đã đăng cơ **Hoàng hậu**!")
        return
    emp = ensure_player(bot.data, int(cur_emp_id))
    if random.random() < 0.45:
        bot.data["empress_id"] = str(uid)
        p["rank_index"], p["rank"] = 5, "Hoàng hậu"
        emp["rank_index"], emp["rank"] = 4, "Quý phi"
        save_data(bot.data)
        await broadcast_server(interaction.guild, interaction.channel, f"@everyone 👑 {player_label(uid)} lật đổ {player_label(int(cur_emp_id))}, lên ngôi **Hoàng hậu**!")
        await interaction.response.send_message("👑 Lật ngôi thành công!")
    else:
        apply_deltas(p, ap_he_so_vay_ham(p, {"merit": -35, "reputation": -15, "scars": 2}))
        save_data(bot.data)
        await interaction.response.send_message("⚔️ Tranh ngôi thất bại!")

@bot.tree.command(name="bang-xep-hang", description="Xem bảng xếp hạng hậu cung")
async def bang_xep_hang(interaction: discord.Interaction):
    players = bot.data.get("players", {})
    if not players:
        await interaction.response.send_message("Hậu cung chưa có ai nhập cung.", ephemeral=True)
        return
    ranked = sorted(players.items(), key=lambda item: (item[1].get("merit", 0), item[1].get("prestige", 0)), reverse=True)
    empress_id = bot.data.get("empress_id")
    lines, qp_seen = [], False
    for idx, (uid_str, p) in enumerate(ranked[:10]):
        is_qp = False
        if get_rank(p.get("merit", 0)) == "Quý phi" and not qp_seen and uid_str != str(empress_id):
            qp_seen = is_qp = True
        lines.append(f"{rank_badge(idx)} **{p.get('name', 'Vô danh')}** (<@{uid_str}>) — **{display_title_for_player(uid_str, p, is_qp)}** | Công: `{p.get('merit', 0)}` | Vết nhơ: `{p.get('scars', 0)}`")
    await interaction.response.send_message(embed=discord.Embed(title="🏯 BẢNG PHONG VỊ HẬU CUNG", description="\n".join(lines), color=discord.Color.gold()))

@bot.tree.command(name="trang-thai", description="Xem chỉ số nhân vật")
async def trang_thai(interaction: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    target = nguoi_choi or interaction.user
    p = ensure_player(bot.data, target.id, default_name=target.display_name)
    nxt = next_rank_info(p["merit"])
    nxt_str = f"{nxt[0]} ({nxt[1]} công)" if nxt else "Đã chạm đỉnh"
    embed = discord.Embed(title=f"Hồ sơ: {p['name']}", color=discord.Color.purple())
    embed.add_field(name="Chức vị", value=display_title_for_player(str(target.id), p), inline=True)
    embed.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    embed.add_field(name="Vết nhơ", value=str(p["scars"]), inline=True)
    embed.add_field(name="Ngân lượng", value=str(p["silver"]), inline=True)
    embed.add_field(name="Danh tiếng", value=str(p["reputation"]), inline=True)
    embed.add_field(name="Chương / Bậc kế", value=f"Chương {p['chapter']} • {nxt_str}", inline=False)
    if p["flags"]:
        embed.add_field(name="Vật phẩm ẩn", value=format_flags(p["flags"]), inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ho-so-hau-qua", description="Xem toàn bộ sổ hậu quả đã ghi")
async def ho_so_hau_qua(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id, default_name=interaction.user.display_name)
    hist = p.get("history", [])
    await interaction.response.send_message("\n".join(f"• {h}" for h in hist)[-1800:] if hist else "Chưa có hậu quả nào.", ephemeral=True)

@bot.tree.command(name="thinhan", description="Thỉnh an nhận ngân lượng & công trạng")
async def thinhan(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id)
    now = time.time()
    if now - p["last_thinhan"] < THINHAN_COOLDOWN:
        await interaction.response.send_message(f"⏳ Thử lại sau **{int(THINHAN_COOLDOWN - (now - p['last_thinhan']))}s**.", ephemeral=True)
        return
    p["last_thinhan"] = now
    silver_gain, merit_gain = random.randint(25, 50), random.randint(15, 30)
    apply_deltas(p, {"silver": silver_gain, "merit": merit_gain, "schemes": 4, "prestige": 4})
    save_data(bot.data)
    await check_and_announce_rank_up(interaction.user.id, interaction.guild, interaction.channel)
    await interaction.response.send_message(f"🪷 {player_label(interaction.user.id)} thỉnh an: **+{silver_gain} ngân lượng**, **+{merit_gain} công trạng**.")

async def random_event_loop():
    await bot.wait_until_ready()
    while not bot.is_closed():
        await asyncio.sleep(random.randint(EVENT_INTERVAL_MIN, EVENT_INTERVAL_MAX))
        if not bot.data["players"]:
            continue
        uid_str = random.choice(list(bot.data["players"].keys()))
        uid = int(uid_str)
        p = ensure_player(bot.data, uid)
        idx = int(p.get("rank_index", 0))
        if bot.data.get("empress_id") == uid_str or idx >= 5:
            ev = chon_su_kien_khong_lap(p, SU_KIEN_HOANG_HAU)
        else:
            bac = "cao" if idx >= 3 else ("trung" if idx >= 1 else "thap")
            ev = chon_su_kien_khong_lap(p, SU_KIEN_THEO_BAC[bac])
        save_data(bot.data)
        for guild in bot.guilds:
            ch = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
            if ch:
                await ch.send(content=f"🔔 <@{uid}>!", embed=discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(uid)), color=discord.Color.gold()), view=RandomEventView(uid, ev))
                break

async def start_health_server():
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "10000"))).start()

async def self_ping():
    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        return
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(url.rstrip("/") + "/", timeout=15):
                    pass
            except Exception:
                pass
            await asyncio.sleep(600)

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
