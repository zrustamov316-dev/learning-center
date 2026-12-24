# IMPLEMENTATSiya rejasi

## 1. Maqsad va asosiy qarorlar
- Talaba, o'qituvchi va admin rollari uchun o'quv markazi paneli.
- Frontend: React + TypeScript + Vite + Tailwind.
- Backend: Python FastAPI, PostgreSQL, SQLAlchemy, Alembic.
- Autentifikatsiya: JWT access/refresh, refresh tokenlar serverda saqlanadi, bcrypt.
- Backendda har bir himoyalangan endpoint uchun role/permission tekshiruvi majburiy.
- Frontend i18n bilan quriladi; birinchi relizda o'zbekcha, keyin rus va ingliz lug'atlari qo'shiladi.
- Demo ma'lumotlarda faqat aniq belgilangan, o'ylab topilgan ismlar ishlatiladi; boshqa markaz brendi, logotipi yoki nomi ko'chirilmaydi.

## 2. DB sxemasi

### Asosiy entitylar
- `users`: id, email/username (unikal), password_hash, full_name, phone, avatar_url, preferred_language, theme, notifications_enabled, is_active, created_at, updated_at.
- `roles`: id, code (`student|teacher|admin`), name.
- `user_roles`: user_id, role_id; foydalanuvchi bir nechta rolga ega bo'lishi mumkin.
- `refresh_tokens`: id, user_id, token_hash, expires_at, revoked_at, created_at, replaced_by_token_id nullable, device_info nullable.
- `branches`: id, name, address, is_active.
- `profiles`: user_id, branch_id, phone optional, telegram_chat_id optional.
- `groups`: id, branch_id, name, course_id, teacher_id, schedule_json, is_active.
- `group_students`: group_id, student_id, joined_at, is_active.

### Akademik kontent
- `courses`: id, title, description, is_active.
- `lessons`: id, course_id, title, description, video_url/provider_id, materials_json, sort_order.
  - Dars kursga tegishli; `lessons.group_id` va darsdagi schedule/due maydonlari yo'q.
- `lesson_materials`: id, lesson_id, title, file_url, sort_order.
- `group_lessons`: id, group_id, lesson_id, scheduled_at, due_at.
  - Guruhning dars o'tkazilishi va vazifa muddati shu yozuvga bog'lanadi.
- `assignments`: id, lesson_id, title, instructions, allowed_submission_types.
  - Har darsga bitta assignment; `lesson_id` unique.
  - Vazifa muddati `group_lessons.due_at`dan olinadi; kerak bo'lsa boshqa due_at qo'shishdan avval bitta asosiy manba saqlanadi.
- `submissions`: id, assignment_id, group_lesson_id, student_id, file_url nullable, github_url nullable, comment, status (`not_submitted|submitted|under_review|accepted|returned`), submitted_at, reviewed_at.
  - `(group_lesson_id, student_id)` ustida unique constraint bo'ladi.
- `submission_reviews`: id, submission_id, teacher_id, comment, score nullable, status, created_at.
- `lesson_progress`: id, group_lesson_id, lesson_id, student_id, is_viewed, viewed_at.
- `attendance`: id, group_lesson_id, student_id, status (`present|absent|late|excused`), marked_by, marked_at, comment nullable.
  - Unique constraint: `(group_lesson_id, student_id)`.
- `exams`: id, group_id, title, exam_type, starts_at, ends_at, max_score.
- `exam_results`: id, exam_id, student_id, score, graded_by, graded_at, comment nullable.
- `levels`: id, code/name, min_xp, max_xp nullable, sort_order.
- `extra_courses`: id, title, description, is_active.
- `extra_lessons`: id, extra_course_id, title, video_url/provider_id, sort_order.
- `extra_lesson_progress`: id, extra_lesson_id, student_id, is_viewed, viewed_at.

### XP, kumush va reyting
- `xp_silver_transactions`: id, user_id, currency (`xp|silver`), delta, source_type (`attendance|homework|exam|purchase|adjustment|bonus`), source_id nullable, description, idempotency_key unique, created_at, actor_id nullable.
- Mukofot berish har bir idempotency kaliti bilan bir martalik bajariladi; qayta urinish mavjud tranzaksiyani qaytaradi, yangi balans o'zgarmaydi.
- `student_balances`: student_id, xp, silver, updated_at.
- `rank_period_snapshots`: id, scope_type (`group|branch|all`), scope_id nullable, period_type (`weekly|monthly|quarterly`), period_start, period_end, student_id, rank, xp, created_at.
- `purchase_requests` yoki shop purchase modellari:
  - `shop_items`: id, name, description, category, price_silver (butun son), stock nullable, image_url, is_active.
  - `purchase_transactions`: id, user_id, shop_item_id, quantity, unit_price_silver, total_silver, status (`completed|cancelled`), created_at.
- Xaridda bir xil DB transaction ichida talaba balans qatori va shop item stock qatori `SELECT FOR UPDATE` bilan qulflanadi, stock/balans tekshiriladi, so'ng balans, stock va purchase yoziladi.

### To'lovlar
- `payments`: asosiy to'langan/aniqlangan amaliy to'lovlarni saqlaydi: id, student_id, amount (butun so'm), status (`paid|pending|overdue|cancelled`), type, paid_at, invoice_no, receipt_url nullable, created_at.
- `payment_schedules`: kelajakdagi majburiyat/jadvalni saqlaydi: id, student_id, amount (butun so'm), due_at, status (`scheduled|issued|cancelled|completed`), period, generated_payment_id nullable, created_at.
- `payments` studentning real transaction/pay orderlarini va statusini, `payment_schedules` esa rejalashtirilgan muddatlarni ifodalaydi.
- Schedule'dan payment yaratilishi/closing operatori alohida va idempotent bo'ladi; bitta schedule bir nechta payment hosil qilmaydi.

### Bildirishnomalar va Telegram
- `notifications`: id, user_id, type, title, body, data_json, is_read, created_at.
- `telegram_accounts`: id, user_id, telegram_chat_id unikali, username nullable, is_connected, created_at.
- `notification_jobs`: id, type, payload_json, scheduled_at, status (`pending|processing|done|failed`), attempts, last_error nullable.

### Muhim cheklovlar
- XP/kumush o'zgarishi faqat `xp_silver_transactions` orqali yoziladi.
- Kumush xarid transaction ichida bajariladi: item mavjudligi/stock, balans tekshiruvi, zaxira kamayishi va balans tranzaksiya bir xil DB transaction ichida.
- Kumush sarflash XPga ta'sir qilmaydi.
- Submission statuslari kelishilgan state machine bo'yicha o'zgaradi.
- Balanslar to'g'ridan-to'g'ri boshqarilmasin; transactionlardan derived yoki reconciliation bilan saqlansin.
- Vaqt maydonlari UTC'da saqlanadi (`timestamptz`). API/UI'da Asia/Tashkent uchun formatlash ko'rsatiladi.
- Pul summalari butun son (so'm); floating-point yoki decimal uchun front-end narx/amaliyotlarda ishlatilmaydi.

## 3. API ro'yxati

Base path: `/api/v1`; autentifikatsiya JWT Bearer.

### Auth
- `POST /auth/login` — login urinishlariga hisob va IP asosida rate limit.
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`
- `POST /password/change`
- Refresh token serverda hash/ro'yxatdan o'tkaziladi, family/revoke ma'lumotlari saqlanadi.

### Dashboard va profil
- `GET /dashboard`
- `GET /dashboard/calendar?from=&to=`
- `GET /profile`
- `PATCH /profile`
- `PUT /settings`

### Kurslar/darslar/guruhlar
- Kurs, dars va vazifa uchun CRUD: admin uchun `/courses`, `/lessons`, `/assignments` (shu bilan birga OpenAPI'da asosiy CRUD yo'llari aniqlanadi).
- `GET /groups?branch_id=&search=&page=&page_size=`
- `GET /groups/{group_id}`
- `GET /groups/{group_id}/lessons`
- `GET /lessons/{lesson_id}`
- `GET /lessons/{lesson_id}/materials`
- `GET /group-lessons/{group_lesson_id}`
- `POST /group-lessons/{group_lesson_id}/submissions`
- `GET /submissions/{submission_id}`
- `PATCH /submissions/{submission_id}/review` — yagona review endpointi; role/ownership tekshiruvi bilan teacher/admin.
- `GET /extra-courses`
- `GET /extra-courses/{course_id}`
- `POST /extra-lessons/{lesson_id}/view`

### Davomat va imtihon
- `GET /attendance/group-lessons/{group_lesson_id}`
- `POST/PATCH /attendance/group-lessons/{group_lesson_id}` — teacher faqat o'z guruhiga yozadi.
- `GET /exams`
- `GET /exams/{exam_id}`
- `POST/PATCH /exams/{exam_id}`
- `GET /exams/{exam_id}/results`
- `POST/PATCH /exam-results` — teacher/admin.

### To'lovlar
- `GET /payments`
- `GET /payments/upcoming`
- `GET /payments/{payment_id}`
- `GET /payments/{payment_id}/receipt.pdf`
- `GET /payment-schedules`

### XP/kumush va reyting
- `GET /progress/balance`
- `GET /progress/transactions?currency=&source=&from=&to=&page=&page_size=`
- `GET /rankings?scope=group|branch|all&scope_id=&period=weekly|monthly|quarterly&page=&page_size=`
- `GET /rankings/me?scope=&period=`

### Do'kon
- `GET /shop/items?category=&min_price=&max_price=&search=&affordable_only=&page=&page_size=`
- `GET /shop/purchases`
- `POST /shop/items/{item_id}/purchase`

### Bildirishnomalar
- `GET /notifications`
- `PATCH /notifications/{notification_id}/read`
- `POST /notifications/read-all`

### O'qituvchi/admin
- `GET /teacher/groups`
- `GET /teacher/groups/{group_id}/submissions`
- `GET /admin/users`
- `POST/PATCH /admin/users/{user_id}`
- `POST/PATCH/DELETE /admin/groups/{group_id}`
- `POST/PATCH /admin/payments/{payment_id}`
- `POST/PATCH /admin/shop/items/{item_id}`

Takroriy `PATCH /teacher/submissions/{submission_id}/review` endpointi olib tashlanadi; yagona canonical review endpointi yuqoridagi `/submissions/{submission_id}/review`.

### Telegram
- `POST /telegram/connect`
- `POST /telegram/webhook` — Telegram provider secret/token tekshiruvi bilan

## 4. Frontend papka tuzilmasi

```text
frontend/
  src/
    app/
      App.tsx
      router.tsx
      providers/
    components/
      layout/
      ui/
      feedback/
    features/
      auth/
      dashboard/
      payments/
      groups/
      lessons/
      progress/
      rankings/
      shop/
      extra-courses/
      settings/
      teacher/
      admin/
      notifications/
    i18n/
      uz.json
      ru.json
      en.json
    services/
    hooks/
    types/
    utils/
  tests/
  public/
```

- Shared layout: collapsible desktop sidebar, mobil pastki/side menyu, header, notifications, logout.
- Har sahifada loading, empty va error state'lari.
- Responsive tabel uchun jadvaldan karta ko'rinishiga o'tish breakpoint asosida.
- Uzun mavzu nomlari wrap; kesilmaydi.

## 5. Backend papka tuzilmasi

```text
backend/
  app/
    api/
      routes/
      dependencies.py
    core/
      config.py
      security.py
      permissions.py
    db/
      base.py
      session.py
    models/
    schemas/
    services/
    repositories/
    tasks/
    main.py
  alembic/
    versions/
  tests/
  alembic.ini
```

## 6. Xavfsizlik, huquqlar va testlar
- Talaba faqat o'z profili, balanslari, to'lovlari, topshiriqlari va natijalarini ko'radi.
- O'qituvchi faqat tayinlangan guruhlari, ular guruh_lessons/submissions/attendance/exam natijalari bilan ishlaydi.
- Admin scope kerakli permissionlarga ko'ra o'z ruxsatini oladi.
- Talaba/o'qituvchi scope'lari uchun backend testlari: boshqa talaba IDsi, boshqa o'qituvchi guruhi, to'g'ridan-to'g'ri object lookup va endpoint list'lari testlanadi.
- File upload: MIME/extension allowlist, maksimum hajm, xavfsiz filename va virus scanner integration nuqtasi bo'ladi.
- Yuklangan fayllarga `Authorization` bilan ruxsat tekshiruvi orqali kirish; ochiq statik URL ishlatilmaydi.
- Login urinishlari uchun hisob/IP asosida rate limit va xato javoblari.

## 7. Implementatsiya bosqichlari

1. **[Bajarildi] DB, API kontrakti, papka tuzilmasi va tayyorlik**
   - Alembic migratsiyalari, asosiy model/schema/Pydantic/OpenAPI.
   - Yuqoridagi akademik/journal/to'lov jadvallari, constraints va indekslar.
   - Frontend route shell va shared layout.
   - Bu bosqichda DB/API reja tasdiqlanadi.

2. **[Bajarildi] Auth va asosiy xavfsizlik**
   - Login, JWT access/refresh, refresh token saqlash/aylantirish/revoke/logout, role guard, password change.
   - Login rate limit, permission enforcement.

3. **[Bajarildi] Bosh sahifa, darslar, o'qituvchi davomat va vazifa tekshiruvi**
   - **A [Bajarildi]** Dashboard, calendar, upcoming tasks, lesson page, materials, submission (file/GitHub), fayl turi/hajmi cheklovi va talaba scope testlari.
   - **B [Bajarildi]** O'qituvchining davomat belgilash, vazifa tekshirish va comment/izoh qismi.
   - **B [Bajarildi]** Talaba/o'qituvchi authorization testlari.
   - **B [Bajarildi]** Imtihon va natijalarni yaratish/ko'rish/baholash API'lari.

4. **[Bajarildi] XP, reyting, do'kon**
   - Idempotent XP/kumush yozish, transaction history, balance, ranking, atomic purchase flow (`SELECT FOR UPDATE`) bajarildi.
   - PostgreSQL parallel purchase testi qo'shildi; Docker/PostgreSQL konfiguratsiya bo'lmaganda test environmentda skip qilinadi.

5. **[Bajarildi] To'lovlar, o'qituvchi/admin kengaytmalari va admin**
   - Payment table/filter/PDF receipt; payment schedule lifecycle; admin CRUD; shop/admin bajarildi.
   - `payments` va `payment_schedules` mas'uliyatlari ajratildi.

6. **[Bajarildi] Telegram bot va deploy**
   - Qo'shimcha darslar, sozlamalar, bildirishnomalar qo'shildi.
   - Telegram bot webhook/secret va 3 soat, yangi baho, to'lov eslatma vazifalari uchun job integratsiyasi qo'shildi.
   - Docker/compose, .env.example, deploy yo'riqnomasi qo'shildi; haqiqiy serverga joylashuvdan oldin foydalanuvchi tasdig'i talab qilinadi.
   - Deploy'da demo akkaunt seed qilinmaydi.
   - Render Blueprint (`render.yaml`) va deployment yo'riqnomasi tayyorlandi; haqiqiy deploy faqat foydalanuvchi tasdig'idan keyin bajariladi.
   - Settings API/UI backend bilan bog‘landi; Telegram vazifaga 3 soat qolgan, yangi baho va to‘lov eslatmalari talabalarining Telegram akkauntlariga bog‘landi.
   - Loading, empty va error holatlari qo‘shimcha darslar, bildirishnomalar va sozlamalar uchun tekshirildi.

Har bosqichda migratsiya/API yoki UI zarur bo'lsa to'liq, ishlaydigan kod; testlar; loading/empty/error holatlar; bosqichdan keyin qisqa verification checklist. Uzoq/yirik bosqichlar boshqa bosqichlarga bo'linadi.

## 8. Ochiq texnik qarorlar
- Brend: hozircha neutral demo branding; yakuniy nom/rang palitrasi keyin qo'shiladi.
- PDF chek: usul hali belgilanmagan. Implementatsiya oldidan HTML-to-PDF kutubxonasi yoki mavjud template/provider tanlanadi.
- Video: provider hali belgilanmagan (ichki storage/CDN yoki YouTube/Vimeo variantlari ko'rib chiqiladi).
- Telegram: bot/token provisioning hali tayyor emas. Secrets .env yoki deployment secret store orqali beriladi, kodga yozilmaydi.
