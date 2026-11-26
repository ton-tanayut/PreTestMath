# คณิตคิดสนุก ป.5 — ระบบฝึกทำข้อสอบคณิตศาสตร์

โค้ดทั้งระบบอยู่ในไฟล์เดียวคือ `app.py` (Flask + Tailwind CDN)

- 12 บท / 93 หัวข้อย่อย หัวข้อละ **10 ข้อ** (ข้อสอบจริงจาก Word สูงสุด 4 ข้อ + โจทย์ที่สร้างขึ้นให้ครบ 10)
- เฉลยทีละขั้น พร้อมภาพประกอบเรื่ององศา พื้นที่ และปริมาตร
- เข้าสู่ระบบด้วย **Google** · **แดชบอร์ด** ประวัติการเรียน · หน้า **ข้อสอบจริง** จาก Word · หน้า **จัดการข้อสอบ** สำหรับครู
- ฐานข้อมูล: SQLite ในเครื่อง → ย้ายไป **PostgreSQL ฟรี** (Neon / Supabase) ได้ด้วยคำสั่งเดียว

## 1. รันในเครื่อง

```powershell
pip install -r requirements.txt
python app.py
```

เปิด http://127.0.0.1:5000 ถ้ายังไม่ได้ตั้งค่า Google หน้าเข้าสู่ระบบจะมี **โหมดทดลอง** ให้พิมพ์ชื่อแล้วเข้าใช้ได้เลย
(โหมดนี้ใช้ได้เฉพาะในเครื่องตัวเอง และปิดอัตโนมัติเมื่อตั้งค่า Google แล้ว)

## 2. ตั้งค่า Google Login

1. เข้า https://console.cloud.google.com → สร้างโปรเจกต์
2. **APIs & Services → OAuth consent screen** → เลือก External → ใส่ชื่อแอปและอีเมล → เพิ่ม scope `email`, `profile`, `openid`
3. **Credentials → Create credentials → OAuth client ID** → ประเภท **Web application**
4. **Authorized redirect URIs** ใส่
   - `http://127.0.0.1:5000/auth/callback` (ในเครื่อง)
   - `https://ชื่อเว็บของคุณ/auth/callback` (ตอนขึ้นเว็บจริง)
5. คัดลอก `.env.example` เป็น `.env` แล้วใส่ `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` และ `ADMIN_EMAILS` (อีเมลครูที่จะใส่เฉลย)
6. รีสตาร์ท `python app.py`

## 3. ข้อสอบจากไฟล์ Word

```powershell
python app.py import-word "D:\Job\Captain\ตัวอย่างข้อสอบ ME.docx" "D:\Job\Captain\ตัวอย่างข้อสอบ Pre-Test.docx"
```

- ดึงโจทย์ ตัวเลือก ตาราง และรูปภาพ เก็บลงฐานข้อมูล (รูปเก็บในฐานข้อมูลด้วย ย้ายเว็บแล้วรูปไม่หาย)
- **ไฟล์ Word ไม่มีเฉลย** → ครูเข้าเมนู **🛠️ จัดการข้อสอบ** เพื่อเลือกคำตอบ เขียนวิธีคิด ย้ายหัวข้อย่อย และแก้ตัวเลือกได้
- ข้อที่ยังไม่มีเฉลยจะยังแสดงให้ฝึก แต่ไม่นับคะแนน
- นำเข้าซ้ำได้ เฉลยที่ครูใส่ไว้จะไม่หาย

## 4. ย้ายขึ้นเว็บฟรี

### ฐานข้อมูล (PostgreSQL ฟรี)
- **Neon** (https://neon.tech) หรือ **Supabase** (https://supabase.com) → สร้างโปรเจกต์ → คัดลอก connection string

ย้ายข้อมูลทั้งหมด (ผู้ใช้ ประวัติ ข้อสอบ รูป) จากเครื่องขึ้นเว็บ:

```powershell
python app.py export-db backup.json
```

```powershell
$env:DATABASE_URL="postgresql://user:pass@host/db?sslmode=require"; python app.py import-db backup.json
```

ครูดาวน์โหลดไฟล์สำรองจากหน้า "จัดการข้อสอบ" ได้ด้วย (ปุ่ม ⬇️ ดาวน์โหลดฐานข้อมูล)

### เว็บเซิร์ฟเวอร์ (เช่น Render / Koyeb / Railway)
- อัปโหลดโฟลเดอร์นี้ขึ้น GitHub (ไฟล์ `.env`, `quiz.db`, `.secret_key` ถูกกันไว้ใน `.gitignore` แล้ว)
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- ตั้ง Environment variables: `DATABASE_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `ADMIN_EMAILS`, `SECRET_KEY`
- เพิ่ม `https://<โดเมนที่ได้>/auth/callback` ใน Google Console

## คำสั่งทั้งหมด

| คำสั่ง | ทำอะไร |
|---|---|
| `python app.py` | เปิดระบบ |
| `python app.py import-word ไฟล์.docx …` | นำเข้าข้อสอบจาก Word |
| `python app.py export-db backup.json` | ส่งออกฐานข้อมูลเป็น JSON |
| `python app.py import-db backup.json` | นำเข้าฐานข้อมูลปลายทาง (ข้อมูลเดิมที่ปลายทางถูกแทนที่) |
