import asyncio
import logging
import os
from pathlib import Path

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove,
)

TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "@guluston_reklama").strip()
CHANNEL_URL = os.getenv("CHANNEL_URL", "").strip()
ADMIN_IDS = {
    int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",")
    if x.strip().isdigit()
}
ADMIN_CONTACT = os.getenv("ADMIN_CONTACT", "@admin").strip()
DB_PATH = os.getenv("DB_PATH", "/data/bogdod_reklama.db")
if not Path(DB_PATH).parent.exists():
    DB_PATH = "./bogdod_reklama.db"

MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📢 Reklama berish")],
        [KeyboardButton(text="📋 Reklamam holati")],
        [KeyboardButton(text="☎️ Admin bilan aloqa")],
    ],
    resize_keyboard=True,
)

def admin_buttons(ad_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve:{ad_id}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject:{ad_id}"),
    ]])

async def db_init():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                state TEXT DEFAULT ''
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT DEFAULT '',
                body TEXT DEFAULT '',
                photo_id TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_ads_user ON ads(user_id, id DESC)")
        await db.commit()

async def save_user(user_id: int, username: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users(user_id, username) VALUES(?,?)
            ON CONFLICT(user_id) DO UPDATE SET username=excluded.username
        """, (user_id, username))
        await db.commit()

async def set_state(user_id: int, state: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET state=? WHERE user_id=?", (state, user_id))
        await db.commit()

async def get_state(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        row = await (await db.execute(
            "SELECT state FROM users WHERE user_id=?", (user_id,)
        )).fetchone()
    return row[0] if row else ""

async def add_ad(user_id: int, username: str, body: str, photo_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO ads(user_id,username,body,photo_id,status) VALUES(?,?,?,?,'pending')",
            (user_id, username, body, photo_id),
        )
        await db.commit()
        return cur.lastrowid

async def get_ad(ad_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        row = await (await db.execute("SELECT * FROM ads WHERE id=?", (ad_id,))).fetchone()
    return dict(row) if row else None

async def set_ad_status(ad_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE ads SET status=? WHERE id=? AND status='pending'", (status, ad_id))
        await db.commit()

async def send_ad_to_admin(bot: Bot, ad_id: int):
    ad = await get_ad(ad_id)
    if not ad:
        return
    username = f"@{ad['username']}" if ad["username"] else "username yo‘q"
    caption = f"🆕 Yangi reklama №{ad_id}\nMuallif: {username}\n\n{ad['body'] or '(matnsiz rasm)'}"
    for admin_id in ADMIN_IDS:
        try:
            if ad["photo_id"]:
                await bot.send_photo(admin_id, ad["photo_id"], caption=caption,
                                     reply_markup=admin_buttons(ad_id))
            else:
                await bot.send_message(admin_id, caption, reply_markup=admin_buttons(ad_id))
        except Exception:
            logging.exception("Admin %s ga reklama yuborilmadi", admin_id)

async def publish_ad(bot: Bot, ad: dict):
    if not CHANNEL_ID:
        raise RuntimeError("CHANNEL_ID sozlanmagan")
    body = ad["body"] or ""
    if ad["photo_id"]:
        await bot.send_photo(CHANNEL_ID, ad["photo_id"], caption=body or None)
    else:
        if not body.strip():
            raise ValueError("Reklama matni bo‘sh")
        await bot.send_message(CHANNEL_ID, body, disable_web_page_preview=False)

async def main():
    logging.basicConfig(level=logging.INFO)
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN kiritilmagan")
    if not ADMIN_IDS:
        raise RuntimeError("ADMIN_IDS kiritilmagan. Admin Telegram ID raqamini yozing.")
    await db_init()

    bot = Bot(TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(m: Message, state: FSMContext):
        await state.clear()
        await save_user(m.from_user.id, m.from_user.username or "")
        await set_state(m.from_user.id, "")
        await m.answer(
            "Assalomu alaykum! BOG‘DOD REKLAMA botiga xush kelibsiz.\n\n"
            "Reklamangizni yuboring. Admin tekshirib tasdiqlagandan keyin kanalga joylanadi.",
            reply_markup=MENU,
        )

    @dp.message(Command("admin"))
    async def admin_panel(m: Message):
        if m.from_user.id not in ADMIN_IDS:
            return
        async with aiosqlite.connect(DB_PATH) as db:
            rows = await (await db.execute(
                "SELECT id,username,body FROM ads WHERE status='pending' ORDER BY id"
            )).fetchall()
        if not rows:
            await m.answer("Hozircha kutilayotgan reklama yo‘q.")
            return
        for ad_id, username, body in rows:
            ad = await get_ad(ad_id)
            text = f"🆕 Reklama №{ad_id}\nMuallif: @{username or 'username yo‘q'}\n\n{body or '(matnsiz rasm)'}"
            if ad and ad["photo_id"]:
                await m.answer_photo(ad["photo_id"], caption=text, reply_markup=admin_buttons(ad_id))
            else:
                await m.answer(text, reply_markup=admin_buttons(ad_id))

    @dp.message(F.text == "📢 Reklama berish")
    async def begin_ad(m: Message):
        await save_user(m.from_user.id, m.from_user.username or "")
        await set_state(m.from_user.id, "waiting_ad")
        await m.answer(
            "Reklama matnini yuboring. Rasmli reklama bo‘lsa, rasmni izohi (caption) bilan birga yuboring.\n\n"
            "Bekor qilish: /cancel",
            reply_markup=ReplyKeyboardRemove(),
        )

    @dp.message(Command("cancel"))
    async def cancel(m: Message):
        await set_state(m.from_user.id, "")
        await m.answer("Bekor qilindi.", reply_markup=MENU)

    @dp.message(F.text == "📋 Reklamam holati")
    async def my_ads(m: Message):
        async with aiosqlite.connect(DB_PATH) as db:
            rows = await (await db.execute(
                "SELECT id,status FROM ads WHERE user_id=? ORDER BY id DESC LIMIT 10",
                (m.from_user.id,),
            )).fetchall()
        if not rows:
            await m.answer("Siz hali reklama yubormagansiz.", reply_markup=MENU)
            return
        labels = {
            "pending": "⏳ Ko‘rib chiqilmoqda",
            "approved": "✅ Kanalga joylandi",
            "rejected": "❌ Rad etildi",
        }
        await m.answer(
            "\n".join(f"№{ad_id}: {labels.get(status, status)}" for ad_id, status in rows),
            reply_markup=MENU,
        )

    @dp.message(F.text == "☎️ Admin bilan aloqa")
    async def contact(m: Message):
        await m.answer(f"Admin bilan bog‘lanish: {ADMIN_CONTACT}", reply_markup=MENU)

    @dp.callback_query(F.data.startswith(("approve:", "reject:")))
    async def moderate(c: CallbackQuery):
        if c.from_user.id not in ADMIN_IDS:
            await c.answer("Bu amal faqat admin uchun.", show_alert=True)
            return
        action, raw_id = c.data.split(":", 1)
        ad_id = int(raw_id)
        ad = await get_ad(ad_id)
        if not ad or ad["status"] != "pending":
            await c.answer("Bu reklama avval ko‘rib chiqilgan.", show_alert=True)
            return
        if action == "approve":
            try:
                await publish_ad(c.bot, ad)
            except Exception as e:
                logging.exception("Kanalga joylashda xato")
                await c.answer("Kanalga joylab bo‘lmadi. CHANNEL_ID va bot adminligini tekshiring.", show_alert=True)
                return
            await set_ad_status(ad_id, "approved")
            try:
                await c.bot.send_message(ad["user_id"], f"✅ Reklamangiz №{ad_id} kanalga joylandi.")
            except Exception:
                pass
            await c.message.edit_reply_markup(reply_markup=None)
            await c.answer("Tasdiqlandi va kanalga joylandi.")
        else:
            await set_ad_status(ad_id, "rejected")
            try:
                await c.bot.send_message(ad["user_id"], f"❌ Reklamangiz №{ad_id} admin tomonidan rad etildi.")
            except Exception:
                pass
            await c.message.edit_reply_markup(reply_markup=None)
            await c.answer("Reklama rad etildi.")

    @dp.message()
    async def receive_ad(m: Message):
        if await get_state(m.from_user.id) != "waiting_ad":
            return
        body = (m.caption or m.text or "").strip()
        photo_id = m.photo[-1].file_id if m.photo else ""
        if not body and not photo_id:
            await m.answer("Iltimos, reklama matnini yoki matnli rasm yuboring.")
            return
        if len(body) > 1000:
            await m.answer("Matn 1000 belgidan oshmasin. Qisqartirib qayta yuboring.")
            return
        ad_id = await add_ad(m.from_user.id, m.from_user.username or "", body, photo_id)
        await set_state(m.from_user.id, "")
        await m.answer(f"✅ Reklamangiz qabul qilindi. Raqami: №{ad_id}. Admin tekshirganidan so‘ng xabar beramiz.", reply_markup=MENU)
        await send_ad_to_admin(bot, ad_id)

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
