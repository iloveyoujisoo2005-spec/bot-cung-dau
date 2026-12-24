"""Nâng cấp bot cung đấu: gộp kịch bản, tăng độ khó theo bậc, chỉ một Hoàng hậu.

Cách dùng: trong bot_cung_dau.py, thêm ngay TRÊN dòng asyncio.run(main()):
    import nang_cap; nang_cap.ap_dung(globals())
"""
import importlib
import random
import time

import discord

HH = 10  # bậc Hoàng hậu

# file kịch bản -> các bậc được dùng
NGUON = {
    "kb_noi_nhip": range(0, 10),
    "kb_thap": range(0, 3),
    "kb_trung": range(3, 8),
    "kb_cao": range(8, 10),
    "kb_hoang_hau": [HH],
}


def nap_su_kien(theo_cap):
    kho = {i: list(theo_cap.get(i, [])) for i in range(HH + 1)}
    for ten, cac_bac in NGUON.items():
        try:
            mod = importlib.import_module(ten)
        except Exception as e:
            print(f"[nang_cap] Không nạp được {ten}: {e}")
            continue
        ds = []
        for bien, gia_tri in vars(mod).items():
            if bien.startswith("SU_KIEN") and not bien.endswith("_GOC") and isinstance(gia_tri, list):
                ds += [{**ev, "tieu_de": ev["tieu_de"].replace("{label}", "ngươi")} for ev in gia_tri]
        print(f"[nang_cap] {ten}: {len(ds)} sự kiện")
        for i in cac_bac:
            kho[i] += ds
    return kho


def ap_dung(g):
    bot = g["bot"]
    BAC = g["BAC_DIEU_KIEN"]
    kho = nap_su_kien(g["SU_KIEN_THEO_CAP"])

    def bac(p):
        return max(0, min(HH, int(p.get("rank_index", 0))))

    def he_so_thuong(p):
        # Bậc càng cao, Công trạng nhận được càng ít (100% -> 37%)
        return max(0.35, 1 - 0.07 * bac(p))

    def ap_do_kho(p, deltas):
        out = dict(deltas)
        for k in ("silver", "merit", "reputation"):
            v = out.get(k, 0)
            if v < 0:  # phạt nặng dần theo bậc
                out[k] = int(round(v * BAC[bac(p)]["he_so"]))
            elif v > 0 and k == "merit":
                out[k] = max(1, int(round(v * he_so_thuong(p))))
        return out

    def pick_pool_for_player(p, uid_str):
        idx = HH if str(bot.data.get("empress_id")) == uid_str else bac(p)
        return kho[idx] or g["SU_KIEN_NOI_NHIP"]

    # ---- Chỉ một Hoàng hậu ----
    def sua_du_lieu_cu():
        emp = str(bot.data.get("empress_id"))
        for uid, p in bot.data.get("players", {}).items():
            if uid != emp and int(p.get("rank_index", 0)) >= HH:
                p["rank_index"], p["rank"] = 9, "Quý phi"

    async def check_and_sync_rank(user_id, guild, fallback):
        p = g["ensure_player"](bot.data, user_id)
        cur = bac(p)
        dich = g["get_rank_index"](p.get("merit", 0))
        doi = False
        while cur < dich:
            if cur + 1 == HH and bot.data.get("empress_id"):
                break  # ngai đã có chủ: phải /tranh-ngoi
            if not g["kiem_tra_dieu_kien_thang_bac"](p, cur + 1)[0]:
                break
            g["record_consequence"](p, "Thăng vị", f"{BAC[cur]['ten']} -> {BAC[cur + 1]['ten']}")
            cur += 1
            p["rank_index"], p["rank"] = cur, BAC[cur]["ten"]
            doi = True
            if cur == HH:
                await g["set_empress"](user_id, guild, fallback,
                                       f"{g['player_label'](user_id)} hội đủ công danh, đăng cơ.")
        if doi:
            await g["save_data_async"](bot.data)
        return p["rank"] if doi else None

    # ---- Xử lý lựa chọn (đọc được cả hai kiểu kịch bản) ----
    def _cb(view, ch):
        async def callback(i):
            if i.user.id != view.target_id:
                await i.response.send_message("Sự kiện này của người khác!", ephemeral=True)
                return
            view.stop()
            nhan, deltas, canh, hau_qua, he_luy = ch[:5]
            bay = next((x for x in ch[5:] if isinstance(x, dict)), None)
            loa = next((x for x in ch[5:] if isinstance(x, str)), None)
            p = g["ensure_player"](bot.data, view.target_id)
            ten = g["player_label"](view.target_id)
            bien_dong = g["apply_deltas"](p, ap_do_kho(p, deltas))
            cap = bac(p)
            if bay is None and cap >= 5:  # bậc cao luôn có rủi ro ngầm
                bay = {"ty_le": 0, "bien_dong": {"merit": -15, "scars": 1},
                       "loi": "Phe đối địch âm thầm đàn hặc sau lưng!"}
            if bay and random.random() < min(0.75, bay["ty_le"] + 0.03 * cap):
                phat = g["apply_deltas"](p, ap_do_kho(p, bay["bien_dong"]))
                hau_qua = f"{hau_qua} | {bay['loi']} ({phat})"
                g["record_consequence"](p, "Sập bẫy", bay["loi"])
            g["record_consequence"](p, view.ev["tieu_de"], hau_qua.replace("{label}", p["name"]))
            await g["save_data_async"](bot.data)
            await i.response.edit_message(
                embed=g["cons_embed"](view.target_id, view.ev["tieu_de"], nhan,
                                      canh.replace("{label}", ten),
                                      hau_qua.replace("{label}", ten), he_luy, bien_dong),
                view=None,
            )
            if loa and i.guild:
                kenh = discord.utils.get(i.guild.text_channels, name=g["NEWS_CHANNEL_NAME"])
                if kenh:
                    try:
                        await kenh.send(loa.replace("{label}", ten))
                    except discord.HTTPException as e:
                        print(f"[nang_cap] Không gửi được tin: {e}")
            await check_and_sync_rank(view.target_id, i.guild, i.channel)
            await i.followup.send(view=g["NextTurnView"](view.target_id))
        return callback

    g["pick_pool_for_player"] = pick_pool_for_player
    g["check_and_sync_rank"] = check_and_sync_rank
    g["RandomEventView"]._cb = _cb
    sua_du_lieu_cu()

    # ---- Lệnh thay thế ----
    bot.tree.remove_command("thinhan")
    bot.tree.remove_command("tranh-ngoi")

    @bot.tree.command(name="thinhan", description="Thỉnh an nhận ngân lượng & công trạng")
    async def thinhan(i: discord.Interaction):
        p = g["ensure_player"](bot.data, i.user.id, i.user.display_name)
        cho = 30 + 30 * bac(p) - (time.time() - p["last_thinhan"])
        if cho > 0:
            await i.response.send_message(f"⏳ Đợi {int(cho) + 1}s.", ephemeral=True)
            return
        p["last_thinhan"] = time.time()
        s = random.randint(25, 50)
        m = max(1, int(random.randint(15, 30) * he_so_thuong(p)))
        g["apply_deltas"](p, {"silver": s, "merit": m, "schemes": 4, "prestige": 4})
        await g["save_data_async"](bot.data)
        await i.response.send_message(f"🪷 {g['player_label'](i.user.id)} thỉnh an: **+{s} bạc**, **+{m} công**.")
        await check_and_sync_rank(i.user.id, i.guild, i.channel)

    @bot.tree.command(name="tranh-ngoi", description="Khiêu chiến giành ngôi Hoàng hậu (cần Quý phi)")
    async def tranh_ngoi(i: discord.Interaction):
        p = g["ensure_player"](bot.data, i.user.id, i.user.display_name)
        emp = bot.data.get("empress_id")
        if str(emp) == str(i.user.id):
            await i.response.send_message("Bạn đang là Hoàng hậu rồi.", ephemeral=True)
            return
        if bac(p) < 9:
            await i.response.send_message("Phải thăng tới **Quý phi** mới được tranh ngôi.", ephemeral=True)
            return
        ok, ly_do = g["kiem_tra_dieu_kien_thang_bac"](p, HH)
        if not ok:
            await i.response.send_message(f"Chưa đủ điều kiện: {ly_do}", ephemeral=True)
            return
        cho = 600 - (time.time() - p.get("last_tranh", 0))
        if cho > 0:
            await i.response.send_message(f"⏳ Đợi {int(cho) + 1}s mới được tranh tiếp.", ephemeral=True)
            return
        p["last_tranh"] = time.time()
        await i.response.defer()
        if not emp or random.random() < 0.4:
            await g["set_empress"](i.user.id, i.guild, i.channel,
                                   f"{g['player_label'](i.user.id)} đoạt ngôi **Hoàng hậu**.")
            await i.followup.send("👑 Đã đoạt ngôi **Hoàng hậu**!")
        else:
            g["apply_deltas"](p, ap_do_kho(p, {"merit": -35, "reputation": -15, "scars": 1}))
            await g["save_data_async"](bot.data)
            await i.followup.send("⚔️ Tranh ngôi thất bại!")
