import asyncio
import json
import os
import random
import time
from typing import Dict, Any, Optional

import discord
from discord import app_commands
from aiohttp import web, ClientSession

from kich_ban_cung_dau import (
    SU_KIEN_NOI_NHIP,
    SU_KIEN_THEO_BAC,
    SU_KIEN_THEO_CAP,
    SU_KIEN_HOANG_HAU,
)

DATA_FILE = "cung_dau_data.json"
NEWS_CHANNEL_NAME = "tin-tuc-cung-dinh"
EVENT_CHANNEL_NAME = "su-kien-hau-cung"

EVENT_INTERVAL_MIN = 90
EVENT_INTERVAL_MAX = 180
THINHAN_COOLDOWN = 15
RUMOR_COOLDOWN = 0

BAC_DIEU_KIEN = {
    0:  {"ten": "Cung nữ",       "cong": 0,    "danh_tieng": 0,  "toi_da_vet_nho": 99, "he_so": 1.00},
    1:  {"ten": "Thường tại",    "cong": 40,   "danh_tieng": 15, "toi_da_vet_nho": 10, "he_so": 1.10},
    2:  {"ten": "Đáp ứng",       "cong": 90,   "danh_tieng": 20, "toi_da_vet_nho": 9,  "he_so": 1.20},
    3:  {"ten": "Tài nhân",      "cong": 150,  "danh_tieng": 25, "toi_da_vet_nho": 8,  "he_so": 1.35},
    4:  {"ten": "Mỹ nhân",       "cong": 220,  "danh_tieng": 30, "toi_da_vet_nho": 7,  "he_so": 1.50},
    5:  {"ten": "Tiệp dư",       "cong": 300,  "danh_tieng": 35, "toi_da_vet_nho": 6,  "he_so": 1.65},
    6:  {"ten": "Dung hoa",      "cong": 390,  "danh_tieng": 40, "toi_da_vet_nho": 5,  "he_so": 1.80},
    7:  {"ten": "Chiêu nghi",    "cong": 490,  "danh_tieng": 45, "toi_da_vet_nho": 4,  "he_so": 1.95},
    8:  {"ten": "Đức phi",       "cong": 600,  "danh_tieng": 50, "toi_da_vet_nho": 3,  "he_so": 2.15},
    9:  {"ten": "Quý phi",       "cong": 720,  "danh_tieng": 55, "toi_da_vet_nho": 3,  "he_so": 2.35},
    10: {"ten": "Hoàng hậu",     "cong": 860,  "danh_tieng": 65, "toi_da_vet_nho": 2,  "he_so": 2.60},
}
EMPRESS_RANK_INDEX = 10
RANKS = [(BAC_DIEU_KIEN[i]["ten"], BAC_DIEU_KIEN[i]["cong"]) for i in range(len(BAC_DIEU_KIEN))]

STAT_LABELS = {
    "silver": "Ngân lượng",
    "merit": "Công trạng",
    "reputation": "Danh tiếng",
    "schemes": "Tâm kế",
    "prestige": "Uy vọng",
    "scars": "Vết nhơ",
}

FLAG_LABELS = {
    "ngoc_bai_vang_chu": "Ngọc bài vắng chủ",
    "phe_ta_tuong": "Khế ước phe Tả Tướng",
    "mat_chieu_lap_tu": "Mật chiếu lập tự",
    "phuong_an_huyet": "Phượng ấn huyết thệ",
}

NPC_RIVALS = [
    ("Ngự Sử Đài Thanh Lưu", 40, "Tấu sớ đàn hặc đặt thẳng lên án thư."),
    ("Nội Thị Giám Sổ Đen", 25, "Từng mốc ra vào cung cấm bị đối chiếu."),
    ("Nhóm Phi Tần Liên Minh", 35, "Ánh mắt sau bình phong chờ sơ hở."),
]

SAVE_LOCK = asyncio.Lock()

def default_data() -> Dict[str, Any]:
    return {"empress_id": None, "reign_count": 0, "players": {}}

def load_data() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        return default_data()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return default_data()
        data.setdefault("empress_id", None)
        data.setdefault("reign_count", 0)
        data.setdefault("players", {})
        return data
    except Exception:
        return default_data()

async def save_data_async(data: Dict[str, Any]) -> None:
    async with SAVE_LOCK:
        tmp_file = f"{DATA_FILE}.tmp"
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_file, DATA_FILE)

def ensure_player(data: Dict[str, Any], user_id: int, default_name: Optional[str] = None) -> Dict[str, Any]:
    k = str(user_id)
    if k not in data["players"]:
        data["players"][k] = {
            "name": default_name or "Vô danh tú nữ",
            "rank": "Cung nữ",
            "rank_index": 0,
            "silver": 100,
            "merit": 0,
            "reputation": 50,
            "schemes": 20,
            "prestige": 20,
            "last_thinhan": 0.0,
            "last_rumor": 0.0,
            "chapter": 1,
            "route": "Chưa rõ",
            "flags": [],
            "scars": 0,
            "history": [],
            "seen_events": [],
        }
    p = data["players"][k]
    p.setdefault("name", default_name or "Vô danh tú nữ")
    p.setdefault("rank", "Cung nữ")
    p.setdefault("rank_index", 0)
    p.setdefault("silver", 100)
    p.setdefault("merit", 0)
    p.setdefault("reputation", 50)
    p.setdefault("schemes", 20)
    p.setdefault("prestige", 20)
    p.setdefault("last_thinhan", 0.0)
    p.setdefault("last_rumor", 0.0)
    p.setdefault("chapter", 1)
    p.setdefault("route", "Chưa rõ")
    p.setdefault("scars", 0)
    p.setdefault("flags", [])
    p.setdefault("history", [])
    p.setdefault("seen_events", [])
    if default_name and p.get("name") == "Vô danh tú nữ":
        p["name"] = default_name
    return p

def get_rank_index(merit: int) -> int:
    idx = 0
    for i, (_, req) in enumerate(RANKS):
        if merit >= req:
            idx = i
    return idx

def get_rank(merit: int) -> str:
    return RANKS[get_rank_index(merit)][0]

def kiem_tra_dieu_kien_thang_bac(p: Dict[str, Any], target_idx: int) -> tuple[bool, str]:
    req = BAC_DIEU_KIEN.get(target_idx)
    if not req:
        return False, "Đã chạm đỉnh."
    ly_do = []
    if p.get("merit", 0) < req["cong"]:
        ly_do.append(f"thiếu {req['cong'] - p.get('merit', 0)} Công trạng")
    if p.get("reputation", 0) < req["danh_tieng"]:
        ly_do.append(f"Danh tiếng cần >= {req['danh_tieng']}")
    if p.get("scars", 0) > req["toi_da_vet_nho"]:
        ly_do.append(f"Vết nhơ quá nặng ({p.get('scars', 0)}/{req['toi_da_vet_nho']})")
    return (False, "; ".join(ly_do)) if ly_do else (True, "Đủ cửa")

def ap_he_so_vay_ham(p: Dict[str, Any], deltas: Dict[str, int]) -> Dict[str, int]:
    rank_idx = max(0, min(len(BAC_DIEU_KIEN) - 1, int(p.get("rank_index", 0))))
    he_so = BAC_DIEU_KIEN[rank_idx]["he_so"]
    out = {
        k: (int(round(v * he_so)) if v < 0 and k in ("silver", "merit", "reputation") else v)
        for k, v in deltas.items()
    }
    if rank_idx >= 3 and p.get("scars", 0) >= 2 and any(x < 0 for x in deltas.values()):
        out["scars"] = out.get("scars", 0) + 1
    return out

def chon_su_kien_khong_lap(p: Dict[str, Any], pool: list[dict]) -> dict:
    if not pool:
        pool = SU_KIEN_NOI_NHIP
    seen = set(p.setdefault("seen_events", []))
    avail = [ev for ev in pool if ev.get("ma") not in seen]
    if not avail:
        ids = {ev.get("ma") for ev in pool}
        p["seen_events"] = [m for m in p["seen_events"] if m not in ids]
        avail = pool
    ev = random.choice(avail)
    if "ma" in ev:
        p["seen_events"].append(ev["ma"])
        p["seen_events"] = p["seen_events"][-250:]
    return ev

def apply_deltas(p: Dict[str, Any], deltas: Dict[str, int]) -> str:
    parts = []
    for k, v in deltas.items():
        if not v:
            continue
        cur = p.get(k, 0)
        if k == "reputation":
            p[k] = max(0, min(100, cur + v))
        else:
            p[k] = max(0, cur + v)
        parts.append(f"{'+' if v > 0 else ''}{v} {STAT_LABELS.get(k, k)}")
    return ", ".join(parts) if parts else "Không đổi"

def record_consequence(p: Dict[str, Any], title: str, text: str) -> None:
    p.setdefault("history", []).append(f"{title}: {text}")
    p["history"] = p["history"][-15:]

def player_label(user_id: int) -> str:
    name = bot.data["players"].get(str(user_id), {}).get("name", "Vô danh tú nữ")
    return f"**{name}** (<@{user_id}>)"

async def announce_empress_coronation(
    guild: Optional[discord.Guild],
    fallback: Optional[discord.abc.Messageable],
    user_id: int,
    headline: str,
    prev_empress_id: Optional[str] = None,
) -> None:
    """Chỉ thông báo ra #tin-tuc-cung-dinh khi có người đăng cơ / lên ngôi Hoàng hậu."""
    bot.data["reign_count"] = int(bot.data.get("reign_count", 0)) + 1
    reign_no = bot.data["reign_count"]
    desc = f"{headline}\n\nTriều đại thứ **{reign_no}** tại Thiên Khuyết Cung chính thức mở màn."
    if prev_empress_id and str(prev_empress_id) != str(user_id):
        desc += f"\nCựu chủ trung cung: {player_label(int(prev_empress_id))} lui về vị Quý phi."
    embed = discord.Embed(
        title="👑 CHIẾU ĐĂNG CƠ HOÀNG HẬU",
        description=desc,
        color=discord.Color.gold(),
    )
    allowed = discord.AllowedMentions(everyone=False, users=True, roles=False)
    channel = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME) if guild else None
    target = channel or fallback
    if not target:
        return
    try:
        await target.send(content=f"👑 {player_label(user_id)} đã lên ngôi **Hoàng hậu**!", embed=embed, allowed_mentions=allowed)
    except Exception:
        pass

async def set_empress(
    user_id: int,
    guild: Optional[discord.Guild],
    fallback: Optional[discord.abc.Messageable],
    headline: str,
) -> None:
    prev_emp = bot.data.get("empress_id")
    already_emp = str(prev_emp) == str(user_id)
    bot.data["empress_id"] = str(user_id)
    p = ensure_player(bot.data, user_id)
    p["rank_index"], p["rank"] = EMPRESS_RANK_INDEX, "Hoàng hậu"
    if prev_emp and str(prev_emp) != str(user_id):
        old_p = ensure_player(bot.data, int(prev_emp))
        if int(old_p.get("rank_index", 0)) >= EMPRESS_RANK_INDEX:
            old_p["rank_index"], old_p["rank"] = 9, "Quý phi"
    record_consequence(p, "Đăng cơ", "Chính thức mang phượng ấn Hoàng hậu.")
    await save_data_async(bot.data)
    if not already_emp:
        await announce_empress_coronation(guild, fallback, user_id, headline, prev_emp)

async def check_and_sync_rank(
    user_id: int,
    guild: Optional[discord.Guild],
    fallback: Optional[discord.abc.Messageable],
) -> Optional[str]:
    """Cập nhật bậc nội bộ; chỉ phát chiếu cáo ra #tin-tuc-cung-dinh nếu chạm ngôi Hoàng hậu."""
    p = ensure_player(bot.data, user_id)
    cur = int(p.get("rank_index", 0))
    target = get_rank_index(p.get("merit", 0))
    changed = False
    crowned_headline: Optional[str] = None
    while cur < target:
        ok, _ = kiem_tra_dieu_kien_thang_bac(p, cur + 1)
        if not ok:
            break
        old_name = BAC_DIEU_KIEN[cur]["ten"]
        cur += 1
        new_name = BAC_DIEU_KIEN[cur]["ten"]
        p["rank_index"], p["rank"] = cur, new_name
        changed = True
        record_consequence(p, "Thăng vị", f"{old_name} -> {new_name}")
        if cur == EMPRESS_RANK_INDEX and not bot.data.get("empress_id"):
            crowned_headline = f"{player_label(user_id)} hội đủ công danh, bước qua ngưỡng cửa **{new_name}**."
    if changed:
        await save_data_async(bot.data)
    if crowned_headline:
        await set_empress(user_id, guild, fallback, crowned_headline)
        return "Hoàng hậu"
    return p["rank"] if changed else None

def display_title(uid_str: str, p: Dict[str, Any], top_qp: bool = False) -> str:
    if str(bot.data.get("empress_id")) == uid_str or int(p.get("rank_index", 0)) >= EMPRESS_RANK_INDEX:
        return "Hoàng hậu"
    r = p.get("rank") or get_rank(p.get("merit", 0))
    return "Đệ nhất Quý phi" if (r == "Quý phi" and top_qp) else r

def pick_pool_for_player(p: Dict[str, Any], uid_str: str) -> list[dict]:
    idx = max(0, min(EMPRESS_RANK_INDEX, int(p.get("rank_index", 0))))
    if str(bot.data.get("empress_id")) == uid_str or idx >= EMPRESS_RANK_INDEX:
        return SU_KIEN_THEO_CAP.get(EMPRESS_RANK_INDEX) or SU_KIEN_HOANG_HAU or SU_KIEN_NOI_NHIP
    if isinstance(SU_KIEN_THEO_CAP, dict) and SU_KIEN_THEO_CAP.get(idx):
        return SU_KIEN_THEO_CAP[idx]
    if idx >= 7:
        return SU_KIEN_THEO_BAC.get("cao", SU_KIEN_NOI_NHIP)
    if idx >= 3:
        return SU_KIEN_THEO_BAC.get("trung", SU_KIEN_NOI_NHIP)
    return (SU_KIEN_THEO_BAC.get("thap", []) + SU_KIEN_NOI_NHIP) or SU_KIEN_NOI_NHIP

class CungDauBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.data = load_data()

    async def setup_hook(self):
        await self.tree.sync()

bot = CungDauBot()

def chapter_embed(user_id: int, ch: int) -> discord.Embed:
    p = ensure_player(bot.data, user_id)
    if ch == 1:
        return discord.Embed(
            title="📜 HỒI 1: BIÊN NIÊN THIÊN KHUYẾT",
            description=(
                f"{player_label(user_id)} bước vào hậu cung thời **Lệ Chiếu** — nơi ngai phượng bỏ trống "
                "sau biến cố triều thần. Trong tay có một mảnh **Ngọc bài vắng chủ**."
            ),
            color=discord.Color.gold(),
        )
    if ch == 2:
        bonus = "\n*🗝️ Đang giữ Mật chiếu lập tự — đủ sức xoay trục phe phái.*" if "mat_chieu_lap_tu" in p.get("flags", []) else ""
        return discord.Embed(
            title="🕯️ HỒI 2: MẬT CHIẾU TRƯỚC ĐIỆN THANH TÂM",
            description=(
                f"{player_label(user_id)} đứng giữa hai luồng tấu sớ: Tả Tướng muốn lập nhiếp chính, "
                f"còn Trung Cung cũ đang dò xét ngọc ấn.{bonus}"
            ),
            color=discord.Color.dark_purple(),
        )
    return discord.Embed(
        title="👑 HỒI 3: ĐÊM KHAI PHƯỢNG ẤN",
        description=(
            f"Chuông Tam Canh điểm vang. {player_label(user_id)} phải chọn một nước cờ cuối "
            "để định đoạt ngôi **Hoàng hậu** hay lùi về giữ toàn cục."
        ),
        color=discord.Color.red(),
    )

def cons_embed(user_id: int, title: str, opt: str, scene: str, cons: str, after: str, deltas_str: str) -> discord.Embed:
    return discord.Embed(
        title=f"📌 {title}",
        description=f"{player_label(user_id)} chọn **{opt}**\n*{scene}*\n\n**Hậu quả:** {cons}\n**Hệ lụy:** {after}\n**Biến động:** {deltas_str}",
        color=discord.Color.gold(),
    )

class NextTurnView(discord.ui.View):
    def __init__(self, user_id: int, unlock_ch: Optional[int] = None):
        super().__init__(timeout=900)
        self.user_id = user_id
        if unlock_ch in (2, 3):
            btn = discord.ui.Button(label=f"📜 Vào Hồi {unlock_ch}", style=discord.ButtonStyle.success)
            btn.callback = self._open_ch(unlock_ch)
            self.add_item(btn)

    def _open_ch(self, ch: int):
        async def cb(interaction: discord.Interaction):
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("Đây là lượt của người khác!", ephemeral=True)
                return
            view = Chapter2View(self.user_id) if ch == 2 else Chapter3View(self.user_id)
            await interaction.response.send_message(embed=chapter_embed(self.user_id, ch), view=view)
        return cb

    @discord.ui.button(label="⚡ Đi tiếp nước cờ", style=discord.ButtonStyle.primary)
    async def next_ev(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lượt của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        ev = chon_su_kien_khong_lap(p, pick_pool_for_player(p, str(self.user_id)))
        await save_data_async(bot.data)
        await interaction.response.send_message(
            embed=discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(self.user_id)), color=discord.Color.teal()),
            view=RandomEventView(self.user_id, ev),
        )

class Chapter1View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=900)
        self.user_id = user_id

    async def _done(self, interaction: discord.Interaction, label: str, route: str, deltas: Dict[str, int], cons: str, flag: Optional[str]):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["route"], p["chapter"] = route, 2
        if flag and flag not in p["flags"]:
            p["flags"].append(flag)
        d_str = apply_deltas(p, deltas)
        record_consequence(p, "Hồi 1", cons)
        await save_data_async(bot.data)
        await interaction.response.edit_message(
            embed=cons_embed(self.user_id, f"Hồi 1 ({route})", label, "Sổ bộ ghi lại tên ngươi.", cons, "Các phe bắt đầu dò xét.", d_str),
            view=None,
        )
        await check_and_sync_rank(self.user_id, interaction.guild, interaction.channel)
        await interaction.followup.send(view=NextTurnView(self.user_id, 2 if p["merit"] >= 30 else None))

    @discord.ui.button(label="A. Nộp ngọc bài cho Tả Tướng", style=discord.ButtonStyle.danger)
    async def a(self, i: discord.Interaction, b: discord.ui.Button):
        await self._done(i, "A. Nộp ngọc bài", "Ngoại thích", {"silver": 50, "schemes": 15, "reputation": -10, "scars": 1}, "Có tiền bạc và thế lực nhưng mang tiếng phe phái.", "phe_ta_tuong")

    @discord.ui.button(label="B. Giữ lập trường thanh lưu", style=discord.ButtonStyle.success)
    async def b(self, i: discord.Interaction, b: discord.ui.Button):
        await self._done(i, "B. Giữ thanh lưu", "Chính danh", {"prestige": 20, "reputation": 15}, "Tăng uy vọng nhưng thiếu chỗ dựa khi biến động.", "ngoc_bai_vang_chu")

    @discord.ui.button(label="C. Đổi ngọc lấy mật chiếu", style=discord.ButtonStyle.primary)
    async def c(self, i: discord.Interaction, b: discord.ui.Button):
        await self._done(i, "C. Đổi mật chiếu", "Ẩn nhẫn", {"schemes": 10, "prestige": 10, "scars": 1}, "Nắm quân bài tẩy nhưng không ai hoàn toàn tin.", "mat_chieu_lap_tu")

class Chapter2View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=900)
        self.user_id = user_id

    @discord.ui.button(label="1. Mở sảnh đối chất", style=discord.ButtonStyle.danger)
    async def a(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.user_id:
            await i.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        deltas = {"merit": 40, "reputation": 15} if random.random() < 0.55 else ap_he_so_vay_ham(p, {"reputation": -15, "silver": -30, "scars": 1})
        d_str = apply_deltas(p, deltas)
        record_consequence(p, "Hồi 2", "Cuộc đối chất khép lại trước điện Thanh Tâm.")
        await save_data_async(bot.data)
        await i.response.edit_message(embed=cons_embed(self.user_id, "Hồi 2", "1. Mở sảnh đối chất", "Triều thần nín lặng.", "Thế cục nghiêng hẳn.", "Hướng về Hồi 3.", d_str), view=None)
        await check_and_sync_rank(self.user_id, i.guild, i.channel)
        await i.followup.send(view=NextTurnView(self.user_id, 3 if p["merit"] >= 120 else None))

    @discord.ui.button(label="2. Dâng mật chiếu cho Thái hậu", style=discord.ButtonStyle.success)
    async def b(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.user_id:
            await i.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        p["chapter"] = 3
        if "mat_chieu_lap_tu" not in p["flags"]:
            p["flags"].append("mat_chieu_lap_tu")
        d_str = apply_deltas(p, {"silver": 80, "prestige": 15})
        record_consequence(p, "Hồi 2", "Nắm giữ ân điển Thái hậu.")
        await save_data_async(bot.data)
        await i.response.edit_message(embed=cons_embed(self.user_id, "Hồi 2", "2. Dâng mật chiếu", "Mật thư được niêm lại.", "Tích lũy tư bản chính trị.", "Nợ ân tình hậu cung.", d_str), view=None)
        await check_and_sync_rank(self.user_id, i.guild, i.channel)
        await i.followup.send(view=NextTurnView(self.user_id, 3 if p["merit"] >= 120 else None))

class Chapter3View(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=900)
        self.user_id = user_id

    @discord.ui.button(label="1. Khai ấn giành ngôi Hậu", style=discord.ButtonStyle.danger)
    async def a(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.user_id:
            await i.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        if (p["merit"] + p["schemes"] + p["prestige"]) >= 900 or random.random() < 0.5:
            deltas = {"merit": 120, "prestige": 40, "scars": 1}
            if "phuong_an_huyet" not in p["flags"]:
                p["flags"].append("phuong_an_huyet")
            d_str = apply_deltas(p, deltas)
            await i.response.edit_message(embed=cons_embed(self.user_id, "Hồi 3", "1. Khai ấn giành ngôi Hậu", "Phượng ấn hạ xuống.", "Đăng cơ thành công.", "Chiếu cáo gửi về tin tức cung đình.", d_str), view=None)
            await set_empress(self.user_id, i.guild, i.channel, f"{player_label(self.user_id)} khai ấn đêm Tam Canh, định ngôi **Hoàng hậu**.")
        else:
            deltas = ap_he_so_vay_ham(p, {"merit": -80, "reputation": -25, "scars": 2})
            d_str = apply_deltas(p, deltas)
            record_consequence(p, "Hồi 3", "Bị phe đối lập chặn cửa khai ấn.")
            await save_data_async(bot.data)
            await i.response.edit_message(embed=cons_embed(self.user_id, "Hồi 3", "1. Khai ấn giành ngôi Hậu", "Cửa điện khép chặt.", "Sập bẫy đêm định ngôi.", "Chưa thể đăng cơ.", d_str), view=None)

    @discord.ui.button(label="2. Lùi bước giữ nhiếp cục", style=discord.ButtonStyle.secondary)
    async def b(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.user_id:
            await i.response.send_message("Đây là lựa chọn của người khác!", ephemeral=True)
            return
        p = ensure_player(bot.data, self.user_id)
        d_str = apply_deltas(p, {"merit": 60, "reputation": 20, "silver": -60})
        record_consequence(p, "Hồi 3", "Bảo toàn thực lực chờ thời.")
        await save_data_async(bot.data)
        await i.response.edit_message(embed=cons_embed(self.user_id, "Hồi 3", "2. Lùi bước giữ nhiếp cục", "Rèm gấm buông xuống.", "Giữ vị thế cao.", "Chưa phát chiếu đăng cơ.", d_str), view=None)

class RandomEventView(discord.ui.View):
    def __init__(self, target_id: int, ev: dict):
        super().__init__(timeout=900)
        self.target_id, self.ev = target_id, ev
        for idx, ch in enumerate(ev["lua_chon"]):
            btn = discord.ui.Button(
                label=ch[0][:80],
                style=[discord.ButtonStyle.primary, discord.ButtonStyle.success, discord.ButtonStyle.danger][idx % 3],
            )
            btn.callback = self._cb(ch)
            self.add_item(btn)

    def _cb(self, ch):
        async def callback(i: discord.Interaction):
            if i.user.id != self.target_id:
                await i.response.send_message("Sự kiện này của người khác!", ephemeral=True)
                return
            label, deltas, scene, cons, after = ch[:5]
            bay = ch[6] if len(ch) > 6 else None
            p = ensure_player(bot.data, self.target_id)
            d_str = apply_deltas(p, deltas)
            if bay and random.random() < bay["ty_le"]:
                b_str = apply_deltas(p, ap_he_so_vay_ham(p, bay["bien_dong"]))
                cons = f"{cons} | {bay['loi']} ({b_str})"
                record_consequence(p, "Sập bẫy", bay["loi"])
            record_consequence(p, self.ev["tieu_de"], cons)
            await save_data_async(bot.data)
            await i.response.edit_message(
                embed=cons_embed(self.target_id, self.ev["tieu_de"], label, scene.format(label=player_label(self.target_id)), cons, after, d_str),
                view=None,
            )
            await check_and_sync_rank(self.target_id, i.guild, i.channel)
            unlock = 2 if (p["chapter"] == 2 and p["merit"] >= 30) else (3 if (p["chapter"] == 3 and p["merit"] >= 120) else None)
            await i.followup.send(view=NextTurnView(self.target_id, unlock))
        return callback

class SabotageResponseView(discord.ui.View):
    def __init__(self, atk_id: int, tgt_id: int):
        super().__init__(timeout=900)
        self.atk_id, self.tgt_id = atk_id, tgt_id

    @discord.ui.button(label="⚖️ Phản đòn (40 bạc)", style=discord.ButtonStyle.danger)
    async def counter(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.tgt_id:
            await i.response.send_message("Chỉ nạn nhân mới bấm được!", ephemeral=True)
            return
        atk, tgt = ensure_player(bot.data, self.atk_id), ensure_player(bot.data, self.tgt_id)
        if tgt["silver"] < 40:
            await i.response.send_message("Không đủ 40 ngân lượng!", ephemeral=True)
            return
        tgt["silver"] -= 40
        if random.random() < min(0.75, max(0.25, (tgt["schemes"] + tgt["prestige"]) / 160)):
            apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -15, "scars": 1}))
            msg = f"🔄 {player_label(self.tgt_id)} lật kèo {player_label(self.atk_id)}!"
        else:
            apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"reputation": -10, "scars": 1}))
            msg = f"❌ {player_label(self.tgt_id)} phản đòn thất bại."
        await save_data_async(bot.data)
        await i.response.edit_message(embed=discord.Embed(title="⚔️ Đối đầu", description=msg, color=discord.Color.red()), view=None)

    @discord.ui.button(label="💰 Đút lót (30 bạc)", style=discord.ButtonStyle.primary)
    async def bribe(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.tgt_id:
            await i.response.send_message("Chỉ nạn nhân mới bấm được!", ephemeral=True)
            return
        tgt = ensure_player(bot.data, self.tgt_id)
        if tgt["silver"] < 30:
            await i.response.send_message("Không đủ 30 ngân lượng!", ephemeral=True)
            return
        tgt["silver"] -= 30
        await save_data_async(bot.data)
        await i.response.edit_message(embed=discord.Embed(title="🤫 Ém nhẹm", description=f"{player_label(self.tgt_id)} tốn 30 bạc.", color=discord.Color.blurple()), view=None)

class ConfirmResetView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=60)
        self.user_id = user_id

    @discord.ui.button(label="✅ Xác nhận chơi lại", style=discord.ButtonStyle.danger)
    async def confirm(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.user_id:
            await i.response.send_message("Đây là xác nhận của người khác!", ephemeral=True)
            return
        uid_str = str(self.user_id)
        old_name = bot.data["players"].get(uid_str, {}).get("name") or i.user.display_name
        if str(bot.data.get("empress_id")) == uid_str:
            bot.data["empress_id"] = None
        bot.data["players"].pop(uid_str, None)
        ensure_player(bot.data, self.user_id, old_name)
        await save_data_async(bot.data)
        await i.response.edit_message(embed=chapter_embed(self.user_id, 1), view=Chapter1View(self.user_id))

    @discord.ui.button(label="Hủy", style=discord.ButtonStyle.secondary)
    async def cancel(self, i: discord.Interaction, b: discord.ui.Button):
        if i.user.id != self.user_id:
            await i.response.send_message("Đây là xác nhận của người khác!", ephemeral=True)
            return
        await i.response.edit_message(content="❎ Đã hủy chơi lại. Dữ liệu hiện tại được giữ nguyên.", embed=None, view=None)

@bot.tree.command(name="nhap-cung", description="Nhập cung từ Cung nữ & mở hồi cốt truyện")
async def nhap_cung(i: discord.Interaction, ten_nhan_vat: Optional[str] = None):
    p = ensure_player(bot.data, i.user.id, ten_nhan_vat[:32] if ten_nhan_vat else i.user.display_name)
    if ten_nhan_vat:
        p["name"] = ten_nhan_vat[:32]
    await save_data_async(bot.data)
    ch = int(p.get("chapter", 1))
    view = Chapter1View(i.user.id) if ch == 1 else (Chapter2View(i.user.id) if ch == 2 else Chapter3View(i.user.id))
    await i.response.send_message(embed=chapter_embed(i.user.id, ch), view=view)

@bot.tree.command(name="choi-lai", description="Nhập cung chơi lại từ đầu (xóa toàn bộ tiến trình cũ)")
async def choi_lai(i: discord.Interaction):
    embed = discord.Embed(
        title="⚠️ XÁC NHẬN NHẬP CUNG LẠI",
        description=(
            "Toàn bộ **Công trạng, Ngân lượng, Danh tiếng, Vết nhơ, Vật phẩm và Lịch sử** "
            "của bạn sẽ bị đặt lại về **Cung nữ (Hồi 1)**.\n"
            "Nếu bạn đang là **Hoàng hậu**, ngai phượng sẽ bỏ trống.\n\n"
            "Bạn chắc chắn muốn chơi lại chứ?"
        ),
        color=discord.Color.orange(),
    )
    await i.response.send_message(embed=embed, view=ConfirmResetView(i.user.id), ephemeral=True)

@bot.tree.command(name="doi-ten", description="Đổi tên nhân vật")
async def doi_ten(i: discord.Interaction, ten_moi: str):
    p = ensure_player(bot.data, i.user.id)
    p["name"] = ten_moi[:32]
    await save_data_async(bot.data)
    await i.response.send_message(f"🪪 Đã đổi tên thành **{p['name']}**.")

@bot.tree.command(name="di-tiep", description="Chơi tiếp sự kiện theo bậc hiện tại")
async def di_tiep(i: discord.Interaction):
    p = ensure_player(bot.data, i.user.id, i.user.display_name)
    ev = chon_su_kien_khong_lap(p, pick_pool_for_player(p, str(i.user.id)))
    await save_data_async(bot.data)
    await i.response.send_message(
        embed=discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(i.user.id)), color=discord.Color.teal()),
        view=RandomEventView(i.user.id, ev),
    )

@bot.tree.command(name="muu-hai", description="Đổ oan người chơi khác")
async def muu_hai(i: discord.Interaction, muc_tieu: discord.Member, noi_dung: str):
    if muc_tieu.id == i.user.id:
        await i.response.send_message("Không thể tự mưu hại mình!", ephemeral=True)
        return
    atk = ensure_player(bot.data, i.user.id, i.user.display_name)
    ensure_player(bot.data, muc_tieu.id, muc_tieu.display_name)
    now = time.time()
    if now - atk.get("last_rumor", 0) < RUMOR_COOLDOWN:
        await i.response.send_message("⏳ Đang hồi chiêu.", ephemeral=True)
        return
    atk["last_rumor"] = now
    await save_data_async(bot.data)
    await i.response.send_message(
        content=f"🚨 {muc_tieu.mention}!",
        embed=discord.Embed(title="🐍 BỊ ĐỔ OAN", description=f"{player_label(i.user.id)} gài {player_label(muc_tieu.id)}: *\"{noi_dung[:200]}\"*", color=discord.Color.dark_red()),
        view=SabotageResponseView(i.user.id, muc_tieu.id),
    )

@bot.tree.command(name="hach-toi", description="Hạch tội (có người khác đấu trực tiếp, vắng người đấu NPC)")
async def hach_toi(i: discord.Interaction, muc_tieu: Optional[discord.Member] = None, ly_do: str = "Làm loạn hậu cung"):
    atk = ensure_player(bot.data, i.user.id, i.user.display_name)
    if muc_tieu and muc_tieu.id != i.user.id:
        tgt = ensure_player(bot.data, muc_tieu.id, muc_tieu.display_name)
        win = random.random() < min(0.8, max(0.25, 0.5 + ((atk["merit"] + atk["prestige"] + atk["schemes"]) - (tgt["merit"] + tgt["prestige"] + tgt["schemes"])) / 400))
        if win:
            apply_deltas(tgt, ap_he_so_vay_ham(tgt, {"merit": -15, "reputation": -10, "scars": 1}))
            apply_deltas(atk, {"merit": 12, "prestige": 6})
            msg = f"⚖️ {player_label(i.user.id)} hạch tội {player_label(muc_tieu.id)} trúng: *\"{ly_do[:120]}\"*"
        else:
            apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -12, "scars": 1}))
            msg = f"💥 {player_label(i.user.id)} hạch tội {player_label(muc_tieu.id)} thất bại!"
        await save_data_async(bot.data)
        await check_and_sync_rank(i.user.id, i.guild, i.channel)
        await i.response.send_message(msg)
        return
    npc, cost, note = random.choice(NPC_RIVALS)
    if atk["silver"] >= cost and random.random() < 0.65:
        apply_deltas(atk, {"silver": -cost, "merit": 10, "prestige": 5})
        msg = f"🕯️ **Solo NPC:** Trấn áp {npc} (+10 Công). {note}"
    else:
        apply_deltas(atk, ap_he_so_vay_ham(atk, {"reputation": -8, "scars": 1}))
        msg = f"🌧️ **Solo NPC:** Bị {npc} ép ngược. {note}"
    await save_data_async(bot.data)
    await check_and_sync_rank(i.user.id, i.guild, i.channel)
    await i.response.send_message(msg)

@bot.tree.command(name="tranh-ngoi", description="Khiêu chiến giành ngôi Hoàng hậu (cần Quý phi)")
async def tranh_ngoi(i: discord.Interaction):
    p = ensure_player(bot.data, i.user.id, i.user.display_name)
    if int(p.get("rank_index", 0)) < 9 and p.get("merit", 0) < 720:
        await i.response.send_message("Cần đạt **Quý phi** (720 Công trạng).", ephemeral=True)
        return
    cur_emp = bot.data.get("empress_id")
    if not cur_emp or str(cur_emp) == str(i.user.id):
        await set_empress(i.user.id, i.guild, i.channel, f"{player_label(i.user.id)} chính thức đăng cơ **Hoàng hậu**.")
        await i.response.send_message("👑 Đã đăng cơ **Hoàng hậu**!")
        return
    if random.random() < 0.45:
        await set_empress(i.user.id, i.guild, i.channel, f"{player_label(i.user.id)} lật thế cờ, đoạt ngôi **Hoàng hậu**.")
        await i.response.send_message("👑 Lật ngôi thành công!")
    else:
        apply_deltas(p, ap_he_so_vay_ham(p, {"merit": -35, "reputation": -15, "scars": 2}))
        await save_data_async(bot.data)
        await i.response.send_message("⚔️ Tranh ngôi thất bại!")

@bot.tree.command(name="bang-xep-hang", description="Xem bảng phong vị hậu cung")
async def bang_xep_hang(i: discord.Interaction):
    players = bot.data.get("players", {})
    if not players:
        await i.response.send_message("Chưa có ai nhập cung.", ephemeral=True)
        return
    ranked = sorted(players.items(), key=lambda item: (item[1].get("merit", 0), item[1].get("prestige", 0)), reverse=True)
    emp_id = str(bot.data.get("empress_id") or "")
    lines, qp_seen = [], False
    for idx, (uid, p) in enumerate(ranked[:10]):
        is_qp = False
        if get_rank(p.get("merit", 0)) == "Quý phi" and not qp_seen and uid != emp_id:
            qp_seen = is_qp = True
        lines.append(f"{idx+1}. **{p.get('name')}** (<@{uid}>) — **{display_title(uid, p, is_qp)}** | Công `{p.get('merit', 0)}` | Vết nhơ `{p.get('scars', 0)}`")
    await i.response.send_message(embed=discord.Embed(title="🏯 BẢNG PHONG VỊ", description="\n".join(lines), color=discord.Color.gold()))

@bot.tree.command(name="trang-thai", description="Xem hồ sơ & điều kiện thăng bậc")
async def trang_thai(i: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    t = nguoi_choi or i.user
    p = ensure_player(bot.data, t.id, t.display_name)
    nxt_idx = int(p.get("rank_index", 0)) + 1
    nxt_txt = f"{BAC_DIEU_KIEN[nxt_idx]['ten']} ({kiem_tra_dieu_kien_thang_bac(p, nxt_idx)[1]})" if nxt_idx in BAC_DIEU_KIEN else "Đã chạm đỉnh"
    emb = discord.Embed(title=f"Hồ sơ: {p['name']}", color=discord.Color.purple())
    emb.add_field(name="Chức vị", value=display_title(str(t.id), p), inline=True)
    emb.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    emb.add_field(name="Vết nhơ", value=str(p["scars"]), inline=True)
    emb.add_field(name="Bậc kế", value=nxt_txt, inline=False)
    if p.get("flags"):
        emb.add_field(name="Vật phẩm", value=", ".join(FLAG_LABELS.get(f, f) for f in p["flags"]), inline=False)
    await i.response.send_message(embed=emb)

@bot.tree.command(name="ho-so-hau-qua", description="Xem toàn bộ sổ hậu quả đã ghi")
async def ho_so_hau_qua(i: discord.Interaction):
    p = ensure_player(bot.data, i.user.id, i.user.display_name)
    hist = p.get("history", [])
    await i.response.send_message("\n".join(f"• {h}" for h in hist)[-1800:] if hist else "Chưa có hậu quả nào.", ephemeral=True)

@bot.tree.command(name="thinhan", description="Thỉnh an nhận ngân lượng & công trạng")
async def thinhan(i: discord.Interaction):
    p = ensure_player(bot.data, i.user.id, i.user.display_name)
    now = time.time()
    if now - p["last_thinhan"] < THINHAN_COOLDOWN:
        await i.response.send_message(f"⏳ Đợi {int(THINHAN_COOLDOWN - (now - p['last_thinhan']))}s.", ephemeral=True)
        return
    p["last_thinhan"] = now
    s, m = random.randint(25, 50), random.randint(15, 30)
    apply_deltas(p, {"silver": s, "merit": m, "schemes": 4, "prestige": 4})
    await save_data_async(bot.data)
    await check_and_sync_rank(i.user.id, i.guild, i.channel)
    await i.response.send_message(f"🪷 {player_label(i.user.id)} thỉnh an: **+{s} bạc**, **+{m} công**.")

async def random_event_loop():
    await bot.wait_until_ready()
    while not bot.is_closed():
        await asyncio.sleep(random.randint(EVENT_INTERVAL_MIN, EVENT_INTERVAL_MAX))
        try:
            players = bot.data.get("players", {})
            if not players:
                continue
            uid_str = random.choice(list(players.keys()))
            p = ensure_player(bot.data, int(uid_str))
            ev = chon_su_kien_khong_lap(p, pick_pool_for_player(p, uid_str))
            await save_data_async(bot.data)
            for g in bot.guilds:
                ch = discord.utils.get(g.text_channels, name=EVENT_CHANNEL_NAME)
                if ch:
                    await ch.send(
                        content=f"🔔 <@{uid_str}>!",
                        embed=discord.Embed(title=ev["tieu_de"], description=ev["mo_ta"].format(label=player_label(int(uid_str))), color=discord.Color.gold()),
                        view=RandomEventView(int(uid_str), ev),
                    )
                    break
        except Exception as e:
            print(f"[random_event_loop] {e}")

async def start_health_server():
    app = web.Application()
    app.router.add_get("/", lambda req: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "10000"))).start()

async def self_ping():
    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        return
    await asyncio.sleep(30)
    async with ClientSession() as s:
        while True:
            try:
                async with s.get(url.rstrip("/") + "/", timeout=15):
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
        raise RuntimeError("Thiếu DISCORD_TOKEN")
    async with bot:
        await bot.start(token)

asyncio.run(main())
