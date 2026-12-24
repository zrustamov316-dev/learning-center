# Deploy yo'riqnomasi

> Haqiqiy serverga joylashdan oldin foydalanuvchi tasdig'i olinishi shart. Ushbu hujjat avtomatik deploy qilmaydi.

## 1. Server tayyorligi
- Docker Engine va Docker Compose plugin.
- PostgreSQL portini internetga ochmang; faqat Docker tarmog'i ichida.
- HTTPS/reverse proxy (masalan Caddy/Nginx).
- `.env` uchun xavfsiz secret provisioning.

## 2. Secrets
Repositoryga `.env`ni commit qilmang. Serverda:

```bash
cp .env.example .env
chmod 600 .env
```

Quyidagilar .env da bo'lishi kerak:
- kuchli `POSTGRES_PASSWORD`
- kuchli `JWT_SECRET`
- `DATABASE_URL`
- Telegram bot tokeni
- Telegram webhook secreti

Demo akkauntlari deploy jarayonida yaratilmasin. Foydalanuvchilarni admin tomonidan yoki alohida provisioning jarayoni bilan yarating.

## 3. Tasdiqlangan joylash

```bash
docker compose config
docker compose build
docker compose up -d postgres
docker compose run --rm backend alembic upgrade head
docker compose up -d backend frontend
docker compose ps
```

## 4. Deploydan oldin tekshiruv
- [ ] DNS va HTTPS tayyor
- [ ] `.env` secrets mavjud va default qiymatlar emas
- [ ] Database backup strategiyasi
- [ ] Demo seed/deploy seed ishlatilmagan
- [ ] Migration tekshirildi
- [ ] Health endpoint va frontend javob beradi

## Render-qadam
1. GitHub repozitoriyasini push qiling (pushdan oldin alohida tasdiq oling).
2. Render dashboard'da **Blueprint** > New Blueprint Instance > repozitoriyadagi `render.yaml`ni tanlang.
3. PostgreSQL database, API va frontend servislarini tekshiring.
4. API `VITE_API_URL` o'rniga API service HTTPS URLini frontend environment'da kiriting.
5. `ALLOWED_ORIGINS`ga frontend HTTPS URLini kiriting.
6. `TELEGRAM_BOT_TOKEN`ni Render secret environment sifatida kiriting.
7. Birinchi migrationni Render Shell orqali ishga tushiring: `alembic upgrade head`.
8. Birinchi adminni Shell orqali yarating: `python scripts/create_admin.py`.
   Bu demo akkaunt yaratmaydi; admin email/parolini terminalda o'zingiz kiritasiz.

## Yuklangan fayllar
Render containerining filesystem'i ephemeral bo'lishi mumkin. Deploy/paydo bo'lgan container qayta ishga tushganda yoki replace bo'lganda `/app/uploads` yo'qolishi mumkin.
- Tavsiya: fayllar uchun S3-compatible object storage (Cloudflare R2, AWS S3 yoki Render bilan mos storage) + metadata DB.
- Agar Render Disk ishlatilsa, backend disk planiga `/app/uploads` mount qilinadi va backup/policy sozlanadi; disk mahsulot planiga bog'liq.
- Production'da lokal `/app/uploads`ni yagona/umumiy storage sifatida hisoblamang.

Haqiqiy server ma'lumotlari (host, SSH, domen) berilgach, avtomatik joylashuvdan oldin tasdiq so'raladi.
