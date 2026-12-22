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

RANKS = [
    ("Cung nữ", 0),
    ("Thường tại", 50),
    ("Tài nhân", 120),
    ("Chiêu nghi", 220),
    ("Quý phi", 350),
]

RULES_TEXT = (
    "📜 **LUẬT GIẢ LẬP CUNG ĐẤU (MVP)**\n"
    "1. **Ngai vàng duy nhất:** Chỉ có **1 Hoàng hậu** tại vị.\n"
    "2. **Thăng vị:** Dùng `/thinhan` nhận bạc + công trạng.\n"
    "3. **Tung tin & Phá:** `/tungtin` làm giảm **Danh tiếng** mục tiêu.\n"
    "4. **Giải oan & Lật kèo:** `/dieu-tra`, `/giai-oan`, `/do-loi`.\n"
    "5. **Đảo chính & Chiêu cuối:** `/dao-chinh` (120 công + 150 bạc), `/ulti` (Binh biến / Phượng Hoàng)."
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

def ensure_player(data: Dict[str, Any], user_id: int) -> Dict[str, Any]:
    key = str(user_id)
    if key not in data["players"]:
        data["players"][key] = {
            "silver": 100,
            "merit": 0,
            "reputation": 50,
            "schemes": 20,
            "prestige": 20,
            "last_thinhan": 0,
            "last_rumor": 0,
            "last_ulti": 0,
        }
    else:
        data["players"][key].setdefault("last_ulti", 0)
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

@bot.tree.command(name="luat", description="Xem luật chơi giả lập cung đấu")
async def luat_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(RULES_TEXT)

@bot.tree.command(name="thongbao-luat", description="Đăng thông báo luật chơi cho toàn kênh")
@app_commands.checks.has_permissions(manage_messages=True)
async def thongbao_luat(interaction: discord.Interaction):
    embed = discord.Embed(
        title="👑 CHIẾU CÁO CUNG ĐÌNH — LUẬT CHƠI",
        description=RULES_TEXT,
        color=discord.Color.gold(),
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="nhap-cung", description="Đăng ký nhân vật vào cung")
async def nhap_cung(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id)
    save_data(bot.data)
    await interaction.response.send_message(
        f"✨ {interaction.user.mention} đã nhập cung! Bậc: **{get_rank(p['merit'])}** | Bạc: **{p['silver']}** | Danh tiếng: **{p['reputation']}**."
    )

@bot.tree.command(name="trang-thai", description="Xem chỉ số nhân vật và Hoàng hậu hiện tại")
async def trang_thai(interaction: discord.Interaction, nguoi_choi: Optional[discord.Member] = None):
    target = nguoi_choi or interaction.user
    p = ensure_player(bot.data, target.id)
    save_data(bot.data)

    empress_id = bot.data.get("empress_id")
    is_empress = (empress_id == str(target.id))
    title_badge = "👑 HOÀNG HẬU" if is_empress else get_rank(p["merit"])
    nxt = next_rank_info(p["merit"])
    nxt_str = f"{nxt[0]} ({nxt[1]} công)" if nxt else "Đã chạm đỉnh bậc phi tần"

    active_rumors = [r for r in bot.data["rumors"] if r["target_id"] == str(target.id) and not r["resolved"]]

    embed = discord.Embed(title=f"Hồ sơ: {target.display_name}", color=discord.Color.purple())
    embed.add_field(name="Chức vị", value=title_badge, inline=True)
    embed.add_field(name="Bậc kế tiếp", value=nxt_str, inline=True)
    embed.add_field(name="Bạc", value=str(p["silver"]), inline=True)
    embed.add_field(name="Công trạng", value=str(p["merit"]), inline=True)
    embed.add_field(name="Danh tiếng", value=str(p["reputation"]), inline=True)
    embed.add_field(name="Tâm kế / Uy vọng", value=f"{p['schemes']} / {p['prestige']}", inline=True)
    if is_empress:
        embed.add_field(name="Khiên ngai vàng", value=str(bot.data["empress_shield"]), inline=False)
    if active_rumors:
        embed.add_field(name="Tin đồn đang dính", value=f"{len(active_rumors)} vụ", inline=False)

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
        f"🪷 {interaction.user.mention} thỉnh an: **+{silver_gain} bạc**, **+{merit_gain} công trạng**."
    )

@bot.tree.command(name="tungtin", description="Tung tin đồn phá Danh tiếng người khác")
async def tungtin(interaction: discord.Interaction, muc_tieu: discord.Member, noi_dung: str):
    if muc_tieu.id == interaction.user.id:
        await interaction.response.send_message("Không thể tự tung tin đồn cho chính mình.", ephemeral=True)
        return

    author = ensure_player(bot.data, interaction.user.id)
    target = ensure_player(bot.data, muc_tieu.id)
    now = time.time()
    if now - author["last_rumor"] < 60:
        await interaction.response.send_message("⏳ Đợi 60s.", ephemeral=True)
        return

    author["last_rumor"] = now
    penalty = random.randint(8, 16)
    target["reputation"] = max(0, target["reputation"] - penalty)
    author["schemes"] += 3

    rumor_id = len(bot.data["rumors"]) + 1
    leaked = random.random() < min(0.65, max(0.15, (100 - author["schemes"]) / 140))

    bot.data["rumors"].append({
        "id": rumor_id,
        "target_id": str(muc_tieu.id),
        "author_id": str(interaction.user.id),
        "text": noi_dung[:180],
        "penalty": penalty,
        "resolved": False,
        "created_at": now,
    })
    save_data(bot.data)

    msg = f"🤫 Tin đồn #{rumor_id} nhắm vào {muc_tieu.mention}: *\"{noi_dung[:180]}\"* (-{penalty} Danh tiếng)."
    if leaked:
        author["reputation"] = max(0, author["reputation"] - 6)
        msg += f" ⚠️ **Lộ dấu vết!** {interaction.user.mention} (-6 Danh tiếng)."
        save_data(bot.data)

    await interaction.response.send_message(msg)
    await post_news(interaction.guild, msg)

@bot.tree.command(name="dieu-tra", description="Tốn 40 bạc để điều tra manh mối tin đồn mới nhất")
async def dieu_tra(interaction: discord.Interaction, muc_tieu: discord.Member):
    investigator = ensure_player(bot.data, interaction.user.id)
    if investigator["silver"] < 40:
        await interaction.response.send_message("❌ Cần **40 bạc**.", ephemeral=True)
        return

    rumors = [r for r in bot.data["rumors"] if r["target_id"] == str(muc_tieu.id) and not r["resolved"]]
    if not rumors:
        await interaction.response.send_message("Không có tin đồn chưa giải.", ephemeral=True)
        return

    investigator["silver"] -= 40
    latest = rumors[-1]
    save_data(bot.data)
    await interaction.response.send_message(f"🕵️ Tin đồn **#{latest['id']}**: nghi phạm <@{latest['author_id']}>.", ephemeral=True)

@bot.tree.command(name="giai-oan", description="Tốn 60 bạc để gỡ tin đồn mới nhất")
async def giai_oan(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id)
    rumors = [r for r in bot.data["rumors"] if r["target_id"] == str(interaction.user.id) and not r["resolved"]]
    if not rumors:
        await interaction.response.send_message("Không có tin đồn cần giải.", ephemeral=True)
        return
    if p["silver"] < 60:
        await interaction.response.send_message("❌ Cần **60 bạc**.", ephemeral=True)
        return

    p["silver"] -= 60
    latest = rumors[-1]
    latest["resolved"] = True
    p["reputation"] = min(100, p["reputation"] + latest["penalty"])
    save_data(bot.data)

    msg = f"🕊️ {interaction.user.mention} giải oan tin đồn **#{latest['id']}** (+{latest['penalty']} Danh tiếng)."
    await interaction.response.send_message(msg)
    await post_news(interaction.guild, msg)

@bot.tree.command(name="do-loi", description="Tốn 90 bạc để thử đẩy ngược tội")
async def do_loi(interaction: discord.Interaction):
    p = ensure_player(bot.data, interaction.user.id)
    rumors = [r for r in bot.data["rumors"] if r["target_id"] == str(interaction.user.id) and not r["resolved"]]
    if not rumors:
        await interaction.response.send_message("Không có tin đồn để đổi lỗi.", ephemeral=True)
        return
    if p["silver"] < 90:
        await interaction.response.send_message("❌ Cần **90 bạc**.", ephemeral=True)
        return

    p["silver"] -= 90
    latest = rumors[-1]
    author = ensure_player(bot.data, int(latest["author_id"]))

    chance = min(0.8, max(0.25, (p["prestige"] + p["reputation"]) / 180))
    if random.random() < chance:
        latest["resolved"] = True
        p["reputation"] = min(100, p["reputation"] + latest["penalty"])
        author["reputation"] = max(0, author["reputation"] - latest["penalty"])
        save_data(bot.data)
        msg = f"🔄 **LẬT KÈO!** {interaction.user.mention} đổ ngược tin đồn #{latest['id']} cho <@{latest['author_id']}>!"
    else:
        p["reputation"] = max(0, p["reputation"] - 5)
        save_data(bot.data)
        msg = f"❌ Đổi lỗi thất bại! {interaction.user.mention} -5 Danh tiếng."

    await interaction.response.send_message(msg)
    await post_news(interaction.guild, msg)

@bot.tree.command(name="dao-chinh", description="Khiêu chiến lật đổ Hoàng hậu (150 bạc, 120 công trạng)")
async def dao_chinh(interaction: discord.Interaction):
    challenger = ensure_player(bot.data, interaction.user.id)
    if challenger["merit"] < 120:
        await interaction.response.send_message("❌ Cần **120 công trạng**.", ephemeral=True)
        return
    if challenger["silver"] < 150:
        await interaction.response.send_message("❌ Cần **150 bạc**.", ephemeral=True)
        return

    challenger["silver"] -= 150
    empress_id = bot.data.get("empress_id")

    if not empress_id:
        bot.data["empress_id"] = str(interaction.user.id)
        bot.data["empress_shield"] = 100
        bot.data["reign_count"] += 1
        save_data(bot.data)
        msg = f"👑 {interaction.user.mention} đăng cơ làm **Hoàng hậu**!"
        await interaction.response.send_message(msg)
        await post_news(interaction.guild, msg)
        return

    if empress_id == str(interaction.user.id):
        await interaction.response.send_message("Bạn đang là Hoàng hậu rồi!", ephemeral=True)
        return

    empress = ensure_player(bot.data, int(empress_id))
    atk_power = challenger["schemes"] * 1.3 + challenger["reputation"] * 0.6 + random.randint(10, 45)
    def_power = empress["prestige"] * 1.2 + empress["reputation"] * 0.7 + bot.data["empress_shield"] * 0.4 + random.randint(10, 45)

    if atk_power > def_power:
        old_id = empress_id
        bot.data["empress_id"] = str(interaction.user.id)
        bot.data["empress_shield"] = 100
        bot.data["reign_count"] += 1
        empress["merit"] = max(0, empress["merit"] - 60)
        save_data(bot.data)
        msg = f"⚔️ **ĐẢO CHÍNH THÀNH CÔNG!** {interaction.user.mention} lật đổ <@{old_id}> lên làm **Hoàng hậu**."
    else:
        bot.data["empress_shield"] = max(20, bot.data["empress_shield"] - 25)
        challenger["merit"] = max(0, challenger["merit"] - 35)
        save_data(bot.data)
        msg = f"🛡️ **ĐẢO CHÍNH BẤT THÀNH!** <@{empress_id}> giữ ngai (khiên còn {bot.data['empress_shield']})."

    await interaction.response.send_message(msg)
    await post_news(interaction.guild, msg)

@bot.tree.command(name="ulti", description="Chiêu cuối: Binh biến lật ngai hoặc Phượng Hoàng hộ giá")
@app_commands.choices(
    che_do=[
        app_commands.Choice(name="Binh biến (Công Hoàng hậu - 220 bạc)", value="coup"),
        app_commands.Choice(name="Phượng Hoàng (Hoàng hậu hồi khiên & xóa tin - 180 bạc)", value="guard"),
    ]
)
async def ulti_cmd(interaction: discord.Interaction, che_do: app_commands.Choice[str]):
    p = ensure_player(bot.data, interaction.user.id)
    now = time.time()
    cooldown = 60 * 60 * 6
    if now - p["last_ulti"] < cooldown:
        remain = int(cooldown - (now - p["last_ulti"]))
        await interaction.response.send_message(f"⏳ Chiêu cuối đang hồi, thử lại sau **{remain}s**.", ephemeral=True)
        return

    empress_id = bot.data.get("empress_id")

    if che_do.value == "guard":
        if empress_id != str(interaction.user.id):
            await interaction.response.send_message("❌ Chỉ **Hoàng hậu** mới dùng được Phượng Hoàng hộ giá.", ephemeral=True)
            return
        if p["silver"] < 180 or p["prestige"] < 50:
            await interaction.response.send_message("❌ Cần **180 bạc** và **50 uy vọng**.", ephemeral=True)
            return

        p["silver"] -= 180
        p["prestige"] -= 20
        p["last_ulti"] = now
        bot.data["empress_shield"] = min(150, bot.data["empress_shield"] + 35)

        cleared = 0
        for r in bot.data["rumors"]:
            if r["target_id"] == str(interaction.user.id) and not r["resolved"]:
                r["resolved"] = True
                cleared += 1

        p["reputation"] = min(100, p["reputation"] + 15)
        save_data(bot.data)

        msg = (
            f"🔥👑 **PHƯỢNG HOÀNG HỘ GIÁ!** {interaction.user.mention} hồi **+35 Khiên** "
            f"(hiện {bot.data['empress_shield']}), xóa **{cleared} tin đồn**, +15 Danh tiếng."
        )
        await interaction.response.send_message(msg)
        await post_news(interaction.guild, msg)
        return

    if not empress_id:
        await interaction.response.send_message("Ngai vàng đang trống, dùng `/dao-chinh` để đăng cơ.", ephemeral=True)
        return
    if empress_id == str(interaction.user.id):
        await interaction.response.send_message("Bạn đang là Hoàng hậu rồi!", ephemeral=True)
        return
    if p["silver"] < 220 or p["schemes"] < 60:
        await interaction.response.send_message("❌ Cần **220 bạc** và **60 tâm kế**.", ephemeral=True)
        return

    p["silver"] -= 220
    p["schemes"] -= 25
    p["last_ulti"] = now

    empress = ensure_player(bot.data, int(empress_id))
    atk_power = p["schemes"] * 1.7 + p["reputation"] * 0.8 + random.randint(25, 65)
    def_power = empress["prestige"] * 1.1 + empress["reputation"] * 0.6 + bot.data["empress_shield"] * 0.3 + random.randint(10, 40)

    if atk_power > def_power:
        old_id = empress_id
        bot.data["empress_id"] = str(interaction.user.id)
        bot.data["empress_shield"] = 100
        bot.data["reign_count"] += 1
        empress["merit"] = max(0, empress["merit"] - 80)
        save_data(bot.data)
        msg = (
            f"⚡👑 **BINH BIẾN THÀNH CÔNG!** {interaction.user.mention} lật đổ <@{old_id}> "
            f"({atk_power:.0f} vs {def_power:.0f}) lên làm **Hoàng hậu**!"
        )
    else:
        bot.data["empress_shield"] = max(10, bot.data["empress_shield"] - 40)
        p["merit"] = max(0, p["merit"] - 50)
        p["reputation"] = max(0, p["reputation"] - 10)
        save_data(bot.data)
        msg = (
            f"🛡️💥 **BINH BIẾN BỊ DẬP!** <@{empress_id}> giữ ngai ({atk_power:.0f} vs {def_power:.0f}), "
            f"khiên còn **{bot.data['empress_shield']}**."
        )

    await interaction.response.send_message(msg)
    await post_news(interaction.guild, msg)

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
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("Thiếu biến môi trường DISCORD_TOKEN")
    async with bot:
        await bot.start(token)

asyncio.run(main())
