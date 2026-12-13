from aiohttp import web
from aiogram.utils.web_app import safe_parse_webapp_init_data
from loader import db, bot
from config import ADMIN_IDS, BOT_TOKEN

async def get_uid(request):
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, request.headers.get("X-Telegram-Init-Data", ""))
        return data.user.id, data.user.first_name, data.user.username, data.user.photo_url
    except Exception:
        return None, None, None, None

async def api_me(request):
    uid, name, username, photo = await get_uid(request)
    if not uid: return web.json_response({"error": "auth"}, status=401)
    
    stars, is_banned = db.get_web_user(uid)
    db.save_web_user_info(uid, username, photo)
    
    return web.json_response({
        "id": uid, "balance": stars, "is_admin": uid in ADMIN_IDS, "is_banned": bool(is_banned)
    })

async def api_give(request):
    uid, _, _, _ = await get_uid(request)
    if uid not in ADMIN_IDS: return web.json_response({"error": "forbidden"}, status=403)
    
    body = await request.json()
    target_id = int(body.get("target_id"))
    amount = int(body.get("amount"))
    
    db.update_stars(target_id, amount)
    stars, _ = db.get_web_user(target_id)
    try: await bot.send_message(target_id, f"💰 Вам начислено {amount} ★\nБаланс: {stars} ★")
    except: pass
    return web.json_response({"ok": True, "new_balance": stars})

async def api_ban(request):
    uid, _, _, _ = await get_uid(request)
    if uid not in ADMIN_IDS: return web.json_response({"error": "forbidden"}, status=403)
    
    body = await request.json()
    target_id = int(body.get("target_id"))
    ban_status = 1 if body.get("ban") else 0
    
    db.set_ban(target_id, ban_status)
    return web.json_response({"ok": True, "is_banned": bool(ban_status)})

async def api_balance(request):
    uid, _, _, _ = await get_uid(request)
    stars, _ = db.get_web_user(uid)
    return web.json_response({"balance": stars})

async def api_play(request):
    uid, _, _, _ = await get_uid(request)
    stars, is_banned = db.get_web_user(uid)
    
    if is_banned: return web.json_response({"error": "banned"}, status=403)
    
    body = await request.json()
    bet = int(body.get("bet", 0))
    
    if stars < bet: return web.json_response({"error": "no_funds"}, status=400)
    
    import random
    win = random.choice([True, False])
    payout = bet * 2 if win else 0
    
    db.update_stars(uid, -bet + payout)
    new_stars, _ = db.get_web_user(uid)
    
    return web.json_response({"win": win, "payout": payout, "balance": new_stars})

def setup_web_routes(app):
    app.router.add_post("/api/me", api_me)
    app.router.add_post("/api/give", api_give)
    app.router.add_post("/api/ban", api_ban)
    app.router.add_post("/api/balance", api_balance)
    app.router.add_post("/api/play", api_play)
