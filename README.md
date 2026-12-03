# Qarz monitoringi API

Mohirdev topshirig'i uchun Python, FastAPI, SQLAlchemy va PostgreSQL yordamida yozilgan backend.
Frontend talab qilinmagani uchun API'ni Swagger (`/docs`) orqali sinash mumkin.

## Imkoniyatlar

- Ro'yxatdan o'tish, login va JWT token orqali kirish.
- Faqat o'z qarzlarini ko'rish, qo'shish, tahrirlash va o'chirish.
- Berilgan (`owed_to`), olingan (`owed_by`) va odamlar bo'yicha (`individual`) filtrlar.
- Valyuta va eslatma oralig'ini sozlash.
- Har bir qarzga eslatma vaqti belgilash, vaqti kelgan eslatmalarni olish.
- Valyutalar bo'yicha berilgan/olingan qarzlar jami va balans.
- Qarz to'liq qaytarilganini `is_paid=true` orqali belgilash.

## Ishga tushirish (Windows PowerShell)

Python 3.12+ va PostgreSQL o'rnatilgan bo'lishi kerak.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Oxirgi buyruq chiqargan qiymatni `.env` ichidagi `SECRET_KEY` ga yozing.
`DATABASE_URL` ichida o'zingizning PostgreSQL login/parolingizni ko'rsating.
Parolda `@`, `:` kabi belgilar bo'lsa, URL uchun kodlang.

PostgreSQL bazasini yarating (parol terminalda so'raladi):

```powershell
psql -U postgres -h localhost -c "CREATE DATABASE debt_manager;"
.\.venv\Scripts\python.exe -m app.init_db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

`init_db` jadvallarni birinchi marta yaratadi. Mavjud jadvallar tuzilishini avtomatik o'zgartirmaydi.
Bu kichik o'quv loyihasida alohida migratsiya tizimi qo'shilmagan.

## Swagger orqali sinash

1. `POST /api/auth/register/` ga username, full_name va password yuboring.
2. Swagger tepasidagi **Authorize** tugmasini bosing va username/parolingizni kiriting.
3. `POST /api/debts/` orqali qarz kiriting.
4. Ro'yxat, individual guruhlar va monitoringni tekshiring.

Login `application/x-www-form-urlencoded` formatida `username` va `password` qabul qiladi.
Boshqa dasturdan ishlatganda tokenni `Authorization: Bearer <token>` sarlavhasida yuboring.

Ro'yxatdan o'tish namunasi:

```json
{
  "username": "ali",
  "full_name": "Ali Valiyev",
  "password": "example-password-123"
}
```

Qarz namunasi:

```json
{
  "debt_type": "owed_to",
  "person_name": "Vali Aliyev",
  "amount": "250000.00",
  "currency": "UZS",
  "description": "Shaxsiy xarajat uchun berilgan qarz",
  "borrowed_at": "2026-12-03T12:00:00+05:00",
  "due_at": "2026-12-20T12:00:00+05:00",
  "reminder_at": "2026-12-19T12:00:00+05:00"
}
```

## Endpointlar

| Metod | Manzil | Vazifa |
| --- | --- | --- |
| POST | `/api/auth/register/` | Ro'yxatdan o'tish |
| POST | `/api/auth/login/` | Token olish |
| GET | `/api/auth/me/` | O'z profilini olish |
| GET | `/api/settings/` | Sozlamalarni olish |
| PUT, PATCH | `/api/settings/` | Sozlamalarni yangilash |
| GET | `/api/monitoring/` | Qarzdorlik statistikasi |
| POST | `/api/debts/` | Qarz qo'shish |
| GET | `/api/debts/` | Qarzlar yoki individual guruhlar |
| GET | `/api/debts/reminders/` | Vaqti kelgan eslatmalar |
| GET | `/api/debts/{id}/` | Bitta qarzni olish |
| PUT, PATCH | `/api/debts/{id}/` | Qarzni yangilash |
| DELETE | `/api/debts/{id}/` | Qarzni o'chirish |

Topshiriqdagi `UPDATE` amali HTTP'da `PUT` (to'liq yangilash) va `PATCH` (qisman o'zgartirish) bilan bajariladi.

Filtr misollari:

```text
/api/debts/?debt_type=owed_to
/api/debts/?debt_type=owed_by
/api/debts/?debt_type=individual
/api/debts/?person_name=Vali%20Aliyev
/api/debts/?debt_type=individual&person_name=Vali%20Aliyev
/api/debts/?currency=USD&is_paid=false
/api/monitoring/?currency=UZS
```

`individual` rejimi har bir ism va valyuta uchun jami, balans va yozuvlar sonini qaytaradi.
O'sha odamning alohida qarzlarini olish uchun `person_name` filtridan foydalaning.
Ism bo'yicha moslik aniq: bir xil ismli odamlar bitta guruh hisoblanadi. Zarur bo'lsa ismiga farqlovchi izoh qo'shing.

## Hisoblash qoidalari

- `owed_to`: men bergan qarz, boshqalar menga qaytaradi.
- `owed_by`: men olgan qarz, men qaytaraman.
- `balance = total_owed_to - total_owed_by`. Manfiy balansda olingan qarz ko'proq.
- To'langan (`is_paid=true`) qarzlar ro'yxatda qoladi, lekin jami va balansga qo'shilmaydi.
- Har bir valyuta alohida hisoblanadi; valyutalar o'rtasida kurs bo'yicha konvertatsiya yo'q.
- UZS, USD, EUR va RUB qo'llab-quvvatlanadi. Summalarda 2 ta kasr xonasi bor.
- API pulni aniqlikni saqlash uchun JSON matn sifatida qaytaradi: `"100.50"`.
- `currency` yuborilmasa, profildagi valyuta ishlatiladi.
- Sanalarni vaqt zonasi bilan yuboring: `+05:00` yoki `Z`.
- `reminder_at` yuborilmasa, `due_at - reminder_minutes` hisoblanadi. `null` eslatmani o'chiradi.
- `PATCH` orqali qaytarish vaqti o'zgarsa, faol eslatma yangi muddat va profil oralig'idan hisoblanadi.
  Maxsus vaqtni saqlamoqchi bo'lsangiz, `reminder_at` ni ham yuboring. O'chirilgan eslatma o'chirilgan holda qoladi.
- Profil sozlamalari mavjud qarzlarni avtomatik o'zgartirmaydi.
- Eslatmalar endpointi vaqti kelgan, to'lanmagan qarzlarni qaytaradi. SMS/email jo'natish yo'q;
  bu endpoint kelajakdagi frontend tomonidan davriy so'ralishi mumkin.

## Testlar

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Oddiy ishga tushirishda testlar vaqtinchalik SQLite xotira bazasidan foydalanadi.
Asosiy dastur PostgreSQL uchun sozlangan. Har bir endpoint, foydalanuvchi ajratilishi,
valyutalar, sanalar, filtrlar va eslatmalar tekshiriladi.

PostgreSQL bilan ham ayni testlarni ishlatish mumkin. Faqat alohida test bazasini ko'rsating:
test yakunida shu bazadagi loyiha jadvallari o'chiriladi.

```powershell
psql -U postgres -h localhost -c "CREATE DATABASE debt_manager_test;"
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres:your_password@localhost:5432/debt_manager_test"
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:TEST_DATABASE_URL
```

## Fayllar

```text
app/
  config.py          # .env sozlamalari
  database.py        # Baza ulanishi va sessiya
  models.py          # User va Debt jadvallari
  schemas.py         # So'rov/javob validatsiyasi
  security.py        # Parol xeshi va JWT
  init_db.py         # Jadvallarni yaratish
  main.py            # FastAPI dasturi
  routers/           # auth, settings, debts, monitoring
tests/               # API testlari
```

O'rganish uchun: [FastAPI autentifikatsiya qo'llanmasi](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
va [SQLAlchemy ORM qo'llanmasi](https://docs.sqlalchemy.org/en/20/orm/quickstart.html).
