# BOG‘DOD REKLAMA — Telegram bot

Bu bot foydalanuvchilardan matnli yoki rasmli reklama qabul qiladi. Admin tasdiqlasa, reklama ko‘rsatilgan Telegram kanaliga joylanadi.

## Railway Variables

Railway → Service → Variables bo‘limida quyidagilarni kiriting:

- `BOT_TOKEN` — BotFather bergan yangi bot tokeni.
- `ADMIN_IDS` — adminning Telegram raqamli ID raqami. Bir nechta admin bo‘lsa vergul bilan ajrating.
- `CHANNEL_ID` — reklama chiqadigan kanal. Siz bergan kanal `@guluston_reklama` qilib oldindan qo‘yildi; kerak bo‘lsa Railway Variables orqali almashtirasiz.
- `CHANNEL_URL` — ixtiyoriy, kanal havolasi.
- `ADMIN_CONTACT` — admin username'i, masalan `@username`.
- `DB_PATH` — ixtiyoriy, doimiy disk uchun `/data/bogdod_reklama.db`.

Start command: `python bot.py`

## Ishga tushirishdan oldin

1. BotFather orqali yangi bot yarating va tokenni Railway Variables ichiga kiriting.
2. @guluston_reklama kanaliga botni administrator qilib qo‘shing va post joylash huquqini bering.
3. Admin Telegram ID raqamini `ADMIN_IDS` ga kiriting.
4. Admin ham botni Telegramda ochib, bir marta `/start` yuborsin — shunda bot unga yangi reklamalarni shaxsiy xabarda yubora oladi.
5. Railway'da doimiy ma'lumot saqlanishi uchun `/data` yo‘liga Volume ulang.
6. Deploy qiling va foydalanuvchi botga `/start` yuborsin.

## Bot buyruqlari

- `/start` — botni boshlash.
- `/cancel` — reklama yuborishni bekor qilish.
- `/admin` — admin uchun kutilayotgan reklamalar ro‘yxati.

## Foydalanish

- Foydalanuvchi `📢 Reklama berish` tugmasini bosadi.
- Matn yoki matnli rasm yuboradi.
- Reklama adminlarga tasdiqlash/rad etish tugmalari bilan boradi.
- Admin tasdiqlasa, reklama `CHANNEL_ID` kanaliga darhol joylanadi.
- Foydalanuvchi `📋 Reklamam holati` orqali holatini tekshiradi.

Eslatma: hozirgi versiya matnli va rasmli reklamalarni qabul qiladi. Video/fayl reklamalari hozircha kiritilmagan. Bu alohida yangi bot loyihasi: Labo Bor yuk tashish botining fayllari va tokeni o‘zgartirilmaydi.
