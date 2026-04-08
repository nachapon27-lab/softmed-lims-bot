from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import httpx
import pymysql
import datetime
import random
import string
import smtplib
from email.mime.text import MIMEText

app = FastAPI()

# ==================== CONFIG ====================
LINE_TOKEN   = "sEhNmlUTDjr1muy2n+OasXDeG0P2L3JigjIyPjN2enJ9w5zvUF8L9ieYlVoqU7Twpcr/KXTF3R9EuZWsfQw9VgJsN4knTZH4PpILkNhu8IjpAhvOUfHDQhSLxKjz7/01kcS9ovRIUKdMlmKY6/4OBwdB04t89/1O/w1cDnyilFU="
LINE_API     = "https://api.line.me/v2/bot/message/reply"
LINE_PUSH    = "https://api.line.me/v2/bot/message/push"
GROUP_ID     = ""   # ← ใส่ Group ID หลังจากเอาบอทเข้ากลุ่มแล้ว

EMAIL_FROM   = "your@gmail.com"       # ← ใส่ Gmail
EMAIL_PASS   = "your_app_password"    # ← App Password (ไม่ใช่รหัส Gmail ปกติ)
EMAIL_TO     = "support@softmed.com"  # ← อีเมลทีม Support

DB_CONFIG = {
    "host":   "localhost",
    "user":   "root",
    "password": "your_db_password",
    "db":     "softmed",
    "charset": "utf8mb4"
}

SUPPORT_INFO = """📋 ทีม Support Softmed LIMS
━━━━━━━━━━━━━━━━━━━
👤 คุณสมชาย  ☎️ 081-xxx-xxxx
👤 คุณสมหญิง ☎️ 082-xxx-xxxx
📧 support@softmed.com
🕐 จันทร์–ศุกร์ 08:00–17:00"""

# เก็บ State ของ User ที่กำลังแจ้งปัญหา
user_state = {}

# ==================== HELPERS ====================
def get_db():
    return pymysql.connect(**DB_CONFIG)

def gen_ticket():
    suffix = ''.join(random.choices(string.digits, k=6))
    return f"TK{datetime.datetime.now().strftime('%y%m%d')}{suffix}"

def reply(token, messages):
    if isinstance(messages, str):
        messages = [{"type": "text", "text": messages}]
    httpx.post(LINE_API, headers={"Authorization": f"Bearer {LINE_TOKEN}"},
               json={"replyToken": token, "messages": messages})

def push(to, text):
    httpx.post(LINE_PUSH, headers={"Authorization": f"Bearer {LINE_TOKEN}"},
               json={"to": to, "messages": [{"type": "text", "text": text}]})

def send_email(subject, body):
    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"]    = EMAIL_FROM
        msg["To"]      = EMAIL_TO
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(EMAIL_FROM, EMAIL_PASS)
            s.send_message(msg)
    except Exception as e:
        print(f"Email error: {e}")

def save_ticket(user_id, display_name, issue):
    ticket_no = gen_ticket()
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO tickets (ticket_no, user_id, display_name, issue) VALUES (%s,%s,%s,%s)",
                (ticket_no, user_id, display_name, issue)
            )
        db.commit()
    finally:
        db.close()
    return ticket_no

def find_ticket(ticket_no):
    db = get_db()
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT * FROM tickets WHERE ticket_no=%s", (ticket_no,))
            return cur.fetchone()
    finally:
        db.close()

# ==================== WEBHOOK ====================
@app.post("/webhook")
async def webhook(req: Request):
    body = await req.json()
    for event in body.get("events", []):
        if event["type"] != "message" or event["message"]["type"] != "text":
            continue

        text         = event["message"]["text"].strip()
        reply_token  = event["replyToken"]
        user_id      = event["source"]["userId"]

        # ดึงชื่อ User
        try:
            r = httpx.get(f"https://api.line.me/v2/bot/profile/{user_id}",
                          headers={"Authorization": f"Bearer {LINE_TOKEN}"})
            display_name = r.json().get("displayName", "ผู้ใช้")
        except:
            display_name = "ผู้ใช้"

        state = user_state.get(user_id)

        # --- แจ้งปัญหา ---
        if text == "แจ้งปัญหา":
            user_state[user_id] = "waiting_issue"
            reply(reply_token, "📝 กรุณาอธิบายปัญหาที่พบโดยละเอียดครับ")

        elif state == "waiting_issue":
            ticket_no = save_ticket(user_id, display_name, text)
            user_state.pop(user_id, None)

            reply(reply_token,
                  f"✅ รับแจ้งปัญหาแล้วครับ\n"
                  f"🎫 Ticket: {ticket_no}\n"
                  f"📌 ปัญหา: {text}\n"
                  f"⏳ สถานะ: รอดำเนินการ\n\n"
                  f"ทีมงานจะติดต่อกลับโดยเร็วครับ")

            alert = (f"🚨 แจ้งปัญหาใหม่\n"
                     f"🎫 {ticket_no}\n"
                     f"👤 {display_name}\n"
                     f"📌 {text}\n"
                     f"🕐 {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')}")

            if GROUP_ID:
                push(GROUP_ID, alert)
            send_email(f"[Softmed LIMS] ปัญหาใหม่ {ticket_no}", alert)

        # --- ติดตามการทำงาน ---
        elif text == "ติดตามการทำงาน":
            user_state[user_id] = "waiting_ticket"
            reply(reply_token, "🔍 กรุณาพิมพ์หมายเลข Ticket ครับ (เช่น TK240101001234)")

        elif state == "waiting_ticket":
            user_state.pop(user_id, None)
            ticket = find_ticket(text.upper())
            if ticket:
                reply(reply_token,
                      f"🎫 Ticket: {ticket['ticket_no']}\n"
                      f"📌 ปัญหา: {ticket['issue']}\n"
                      f"🔄 สถานะ: {ticket['status']}\n"
                      f"📅 แจ้งเมื่อ: {ticket['created_at'].strftime('%d/%m/%Y %H:%M')}")
            else:
                reply(reply_token, f"❌ ไม่พบ Ticket '{text}' กรุณาตรวจสอบหมายเลขอีกครั้งครับ")

        # --- ติดต่อเรา ---
        elif text == "ติดต่อเรา":
            reply(reply_token, SUPPORT_INFO)

    return JSONResponse({"status": "ok"})

@app.get("/")
def root():
    return {"status": "Softmed LIMS Bot running"}