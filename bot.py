import os
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from vkbottle import Bot, Keyboard, KeyboardButtonColor, Callback, GroupEventType, GroupTypes
from vkbottle.bot import Message

TOKEN = "vk1.a.bJiV0USsQAEHropLdz2m3-JFLoYI_BeupjziLgnV4fnYZyoFZhv24ERuXAAGilS4YvQQJELRs-cvWXb0lLwCQBV2bAt94rhKtrRxtZZm3uJ-qDCACQt-9AxOC7d6Xy6JXU5CPDUWlZ3P3zlvymARLL6-DGHGfgCMtXCqdyNNrSUkvKJSyeam1s4pfbNDBEbHH_K68EhBUa1YpaMUbx1UJw"
CHECKIN_PEER_ID = 2000000004

# Мини-сервер, чтобы Render не выключал бота
class HealthCheck(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        return

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheck)
    server.serve_forever()

threading.Thread(target=run_health_server, daemon=True).start()

bot = Bot(token=TOKEN)

# --- 1. ОНЛАЙН (/checkin) ---
online_users = {}

def get_checkin_keyboard():
    return (
        Keyboard(inline=True)
        .add(Callback("🟢 Я В ИГРЕ", payload={"cmd": "join"}), color=KeyboardButtonColor.POSITIVE)
        .row()
        .add(Callback("🔴 Я ВЫШЕЛ", payload={"cmd": "leave"}), color=KeyboardButtonColor.NEGATIVE)
        .get_json()
    )

def format_checkin_text():
    count = len(online_users)
    lines = [
        "📡 BROOKS CORPORATION — CHECK-IN",
        "Отметка присутствия в MTA Province",
        "",
        f"Сейчас в игре ({count}):"
    ]
    if count == 0:
        lines.append("— Пока никого нет")
    else:
        for name in online_users.values():
            lines.append(f"• {name} — Онлайн")
    return "\n".join(lines)

# --- 2. АВТОПАРК (/fleet) ---
FLEET = {
    "1": {"name": "Mercedes-Benz Sprinter Classic 311 CDI (Делфтский фаянс)", "btn": "1. Sprinter (Делфт)", "user_id": None, "user_name": None},
    "2": {"name": "Mercedes-Benz Sprinter Classic 311 CDI (10 Лет историй)", "btn": "2. Sprinter (10 Лет)", "user_id": None, "user_name": None},
    "3": {"name": "ГАЗель NEXT", "btn": "3. ГАЗель NEXT", "user_id": None, "user_name": None},
    "4": {"name": "Scania Topline R480 (Делфтский фаянс)", "btn": "4. Scania R480", "user_id": None, "user_name": None},
    "5": {"name": "Volvo VNL (Делфтский фаянс)", "btn": "5. Volvo (Делфт)", "user_id": None, "user_name": None},
    "6": {"name": "Volvo VNL (10 Лет историй)", "btn": "6. Volvo (10 Лет)", "user_id": None, "user_name": None},
}

def get_fleet_keyboard():
    kb = Keyboard(inline=True)
    for i, car_id in enumerate(["1", "2", "3", "4", "5", "6"]):
        car = FLEET[car_id]
        color = KeyboardButtonColor.POSITIVE if car["user_id"] is None else KeyboardButtonColor.NEGATIVE
        kb.add(Callback(car["btn"], payload={"cmd": "fleet", "id": car_id}), color=color)
        if i % 2 == 1 and i < 5:
            kb.row()
    return kb.get_json()

def format_fleet_text():
    free_count = sum(1 for c in FLEET.values() if c["user_id"] is None)
    lines = [
        "🚛 BROOKS CORPORATION — АВТОПАРК",
        f"Свободно машин: {free_count} из {len(FLEET)}",
        "Нажмите на кнопку ниже, чтобы взять или вернуть авто:",
        ""
    ]
    for car_id, car in FLEET.items():
        if car["user_id"] is None:
            status = "🟢 Свободен"
        else:
            status = f"🔴 Занят ({car['user_name']})"
        lines.append(f"{car_id}. {car['name']} — {status}")
    return "\n".join(lines)

# --- КОМАНДЫ ---
@bot.on.chat_message(text="/checkin")
async def send_checkin(message: Message):
    if message.peer_id != CHECKIN_PEER_ID:
        return
    await message.answer(message=format_checkin_text(), keyboard=get_checkin_keyboard())

@bot.on.chat_message(text="/fleet")
async def send_fleet(message: Message):
    if message.peer_id != CHECKIN_PEER_ID:
        return
    await message.answer(message=format_fleet_text(), keyboard=get_fleet_keyboard())

# --- НАЖАТИЯ НА КНОПКИ ---
@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=GroupTypes.MessageEvent)
async def handle_callback(event: GroupTypes.MessageEvent):
    peer_id = event.object.peer_id
    if peer_id != CHECKIN_PEER_ID:
        return

    user_id = event.object.user_id
    cmid = event.object.conversation_message_id
    payload = event.object.payload or {}
    cmd = payload.get("cmd")

    users = await bot.api.users.get(user_ids=[user_id])
    full_name = f"{users[0].first_name} {users[0].last_name}"

    if cmd == "join":
        online_users[user_id] = full_name
        note = "Вы отметились: В ИГРЕ"
        text = format_checkin_text()
        kb = get_checkin_keyboard()

    elif cmd == "leave":
        online_users.pop(user_id, None)
        note = "Вы отметились: ВЫШЕЛ"
        text = format_checkin_text()
        kb = get_checkin_keyboard()

    elif cmd == "fleet":
        car_id = payload.get("id")
        car = FLEET.get(car_id)
        if not car:
            return
        if car["user_id"] is None:
            car["user_id"] = user_id
            car["user_name"] = full_name
            note = f"Вы взяли машину №{car_id}"
        elif car["user_id"] == user_id:
            car["user_id"] = None
            car["user_name"] = None
            note = f"Вы вернули машину №{car_id}"
        else:
            note = f"Занята! Её взял(а) {car['user_name']}"
        text = format_fleet_text()
        kb = get_fleet_keyboard()
    else:
        return

    await bot.api.messages.send_message_event_answer(
        event_id=event.object.event_id,
        user_id=user_id,
        peer_id=peer_id,
        event_data=json.dumps({"type": "show_snackbar", "text": note}, ensure_ascii=False)
    )
    await bot.api.messages.edit(
        peer_id=peer_id,
        conversation_message_id=cmid,
        message=text,
        keyboard=kb
    )

print("Бот Brooks Corporation запущен!")
bot.run_forever()
