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
online_users = {}

def get_keyboard():
    return (
        Keyboard(inline=True)
        .add(Callback("🟢 Я В ИГРЕ", payload={"cmd": "join"}), color=KeyboardButtonColor.POSITIVE)
        .row()
        .add(Callback("🔴 Я ВЫШЕЛ", payload={"cmd": "leave"}), color=KeyboardButtonColor.NEGATIVE)
        .get_json()
    )

def format_text():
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

@bot.on.chat_message(text="/checkin")
async def send_checkin(message: Message):
    if message.peer_id != CHECKIN_PEER_ID:
        return
    await message.answer(message=format_text(), keyboard=get_keyboard())

@bot.on.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=GroupTypes.MessageEvent)
async def handle_callback(event: GroupTypes.MessageEvent):
    peer_id = event.object.peer_id
    if peer_id != CHECKIN_PEER_ID:
        return
    user_id = event.object.user_id
    cmid = event.object.conversation_message_id
    cmd = event.object.payload.get("cmd")
    users = await bot.api.users.get(user_ids=[user_id])
    full_name = f"{users[0].first_name} {users[0].last_name}"
    if cmd == "join":
        online_users[user_id] = full_name
        note = "Вы отметились: В ИГРЕ"
    elif cmd == "leave":
        online_users.pop(user_id, None)
        note = "Вы отметились: ВЫШЕЛ"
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
        message=format_text(),
        keyboard=get_keyboard()
    )

print("Бот Brooks Corporation запущен!")
bot.run_forever()