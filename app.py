import requests
import sqlite3
import hashlib
import time

# =========================================================
TOKEN = "8354770879:AAETjEZKHSXVvgVOtS6H-rAy_Oe5mvk0xoA"
URL = f"https://api.telegram.org/bot{TOKEN}/"
ADMIN_PASSWORD_HASH = hashlib.sha256("1230".encode()).hexdigest()
# =========================================================

# --- MA'LUMOTLAR BAZASI ---
conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY, project_name TEXT, project_link TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS stats(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, phone TEXT)")
cursor.execute("INSERT OR IGNORE INTO config (id, project_name, project_link) VALUES (1, 'QADIM', 'https://openbudget.uz')")
conn.commit()

def send_message(chat_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        data["reply_markup"] = reply_markup
    requests.post(URL + "sendMessage", json=data)

def get_updates(offset=None):
    params = {"timeout": 100, "offset": offset}
    r = requests.get(URL + "getUpdates", params=params)
    return r.json()

# --- ASOSIY LOGIKA ---
def main():
    print("="*30)
    print("✅ BOT KUTUBXONASIZ ISHGA TUSHDI!")
    print("🚀 Terminal xabarlarni kutmoqda...")
    print("="*30)
    
    last_update_id = None
    
    while True:
        updates = get_updates(last_update_id)
        
        if "result" in updates:
            for update in updates["result"]:
                last_update_id = update["update_id"] + 1
                message = update.get("message")
                
                if not message:
                    continue
                
                chat_id = message["chat"]["id"]
                text = message.get("text")
                contact = message.get("contact")
                user_name = message["from"].get("first_name", "Foydalanuvchi")

                # 1. Start komandasi
                if text == "/start":
                    print(f"👤 Start: {user_name}")
                    markup = {
                        "keyboard": [[{"text": "📱 Telefon raqam yuborish", "request_contact": True}]],
                        "resize_keyboard": True,
                        "one_time_keyboard": True
                    }
                    send_message(chat_id, f"Salom {user_name}! Ovoz berish uchun raqamingizni yuboring:", markup)

                # 2. Kontakt kelganda
                elif contact:
                    phone = contact["phone_number"]
                    cursor.execute("INSERT INTO stats (user_id, name, phone) VALUES (?, ?, ?)", (chat_id, user_name, phone))
                    conn.commit()
                    print(f"📞 Yangi raqam: {user_name} | {phone}")
                    
                    cursor.execute("SELECT project_name, project_link FROM config WHERE id=1")
                    conf = cursor.fetchone()
                    
                    inline_markup = {
                        "inline_keyboard": [[{"text": f"✅ {conf[0]} uchun ovoz", "url": conf[1]}]]
                    }
                    send_message(chat_id, "Rahmat! Ovoz berish tugmasini bosing:", inline_markup)

                # 3. Admin parolini tekshirish
                elif text == "1230" or (text and hashlib.sha256(text.encode()).hexdigest() == ADMIN_PASSWORD_HASH):
                    print("🔐 Admin panelga kirildi")
                    admin_kb = {
                        "keyboard": [
                            [{"text": "📊 Statistika"}, {"text": "📱 Ro'yxat"}],
                            [{"text": "🚪 Chiqish"}]
                        ],
                        "resize_keyboard": True
                    }
                    send_message(chat_id, "Xush kelibsiz Admin!", admin_kb)

                # 4. Statistika
                elif text == "📊 Statistika":
                    cursor.execute("SELECT COUNT(*) FROM stats")
                    total = cursor.fetchone()[0]
                    send_message(chat_id, f"📈 Jami telefonlar: {total} ta")

                # 5. Ro'yxat
                elif text == "📱 Ro'yxat":
                    cursor.execute("SELECT name, phone FROM stats ORDER BY id DESC LIMIT 10")
                    rows = cursor.fetchall()
                    report = "<b>Oxirgi 10 ta:</b>\n\n"
                    for r in rows:
                        report += f"{r[0]} | {r[1]}\n"
                    send_message(chat_id, report)

                # 6. Chiqish
                elif text == "🚪 Chiqish":
                    send_message(chat_id, "Chiqildi", {"remove_keyboard": True})

        time.sleep(1) # Serverni yuklamaslik uchun

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBot to'xtatildi")