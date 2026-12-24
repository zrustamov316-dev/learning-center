Sen tajribali full-stack dasturchi va UI/UX dizaynersan. O'quv markazi uchun talaba paneli yarat. Interfeys o'zbek tilida (keyin rus va ingliz qo'shiladigan qilib, i18n bilan).

TEXNOLOGIYA
React + TypeScript + Vite + Tailwind; Python FastAPI + PostgreSQL + SQLAlchemy + Alembic; JWT auth, bcrypt.

ROLLAR: talaba, o'qituvchi, admin. Ruxsatlar backendda tekshirilsin.

UMUMIY KO'RINISH
Chapda yig'iladigan sidebar (telefonda pastki menyu), tepada bildirishnomalar va chiqish.
Menyu: Bosh sahifa, To'lovlarim, Guruhlarim, Ko'rsatkichlarim, Reyting, Do'kon, Qo'shimcha darslar, Sozlamalar.

SAHIFALAR
1. Kirish: login va parol, parolni ko'rsatish tugmasi, aniq xato xabarlari.
2. Bosh sahifa: kumushlar, bosqich va XP progress (masalan 649/750), umumiy reyting, bugungi dars, yaqin muddatli vazifalar (qolgan vaqt sanog'i bilan), dars kunlari belgilangan kalendar.
3. To'lovlarim: jadval (miqdor, holat, turi, vaqt), holat va sana filtri, keyingi to'lov sanasi, qarzdorlik, PDF chek.
4. Guruhlarim: guruhlar ro'yxati, ichida darslar jadvali (mavzu, video soni, vazifa holati, muddat, dars sanasi), filtr va saralash. Holatlar: Berilmagan, Bajarilmagan, Tekshirilmoqda, Qabul qilingan, Qaytarilgan.
5. Dars sahifasi: video, materiallar, vazifa topshirish (fayl yoki GitHub havola), o'qituvchi izohi.
6. Ko'rsatkichlarim: XP va kumush manbalari (davomat, uy vazifasi, imtihon), har birining tarixi va grafigi.
7. Reyting: guruh / filial / barcha filiallar; haftalik / oylik / 3 oylik. Talabaning o'z o'rni doim ko'rinib tursin.
8. Do'kon: "Sotuvda" va "Sotib olganlarim", kategoriya, narx oralig'i, qidiruv, "kumushim yetadi" filtri, sotib olishdan oldin tasdiqlash, qoldiq soni.
9. Qo'shimcha darslar: akkordeon ko'rinishidagi kurslar, video va ko'rilganlik belgisi.
10. Sozlamalar: profil, parol, til, tungi rejim, bildirishnomalar.

QOIDALAR
- Kumush sarflansa XP kamaymaydi.
- Har bir XP/kumush o'zgarishi alohida tranzaksiya sifatida saqlansin.
- Xarid bitta DB tranzaksiyasida bajarilsin, balans manfiy bo'lmasin.

YAXSHILANISHLAR
- Telegram bot: vazifa muddatiga 3 soat qolganda eslatma, yangi baho, to'lov sanasi.
- Uzun mavzu nomlari kesilmasin, telefonda jadval o'rniga kartochkalar.
- Keng ekranda bo'sh joy qolmaydigan grid.
- Har sahifada yuklanish, bo'sh va xato holatlari.

DIZAYN
Zamonaviy, toza, o'z brendi va rang palitrasi bilan. Boshqa markaz logotipi yoki nomi ishlatilmasin. Demo ma'lumotlarda faqat o'ylab topilgan ismlar bo'lsin.

ISH TARTIBI
Avval DB sxemasi, API ro'yxati va papka tuzilmasini ko'rsat va tasdig'imni kut. Keyin: (1) auth, (2) bosh sahifa va darslar, (3) XP, reyting, do'kon, (4) to'lovlar, o'qituvchi va admin panel, (5) Telegram bot va deploy. Har bosqichda to'liq ishlaydigan kod ber.