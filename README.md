# UzCorpus Manager — 3-bosqich

Mavjud 2-bosqich FastAPI/SQLAlchemy backendiga ulangan React, TypeScript va Tailwind CSS interfeysi. Dizayn berilgan «Korpus qidiruvi» namunasidagi globus, ko‘k qidiruv tugmasi, tahlil tablari va KWIC ustunlarini saqlaydi. Ma’lumotlar faqat foydalanuvchi yaratgan korpusdan olinadi. Dastur bo‘sh baza bilan boshlanadi; hech qanday soxta qidiruv natijasi qo‘shilmagan.

## macOS / Linux da ishga tushirish

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000   # 1-terminal
cd frontend && npm install && npm run dev                                # 2-terminal -> http://localhost:5173
```

Rivojlantirish rejasi: [docs/ROADMAP.md](docs/ROADMAP.md)

## Windows 10/11 da ishga tushirish

1. Python 3.11 yoki undan yangi versiya va Node.js 22 LTS yoki undan yangi versiyani o‘rnating. Python o‘rnatishda **Add Python to PATH** ni belgilang.
2. ZIP ni to‘liq oching. Masalan: `C:\UzCorpus_Manager`. ZIP ichidan BAT faylni bevosita ishga tushirmang.
3. `install_windows.bat` ni ikki marta bosing. Birinchi o‘rnatish uchun internet kerak. Kutubxonalar o‘rnatilib, frontend yig‘iladi.
4. `start_all.bat` ni ikki marta bosing. Backend va frontend uchun ikkita oyna ochiladi. Serverlar tayyor bo‘lgach, brauzer avtomatik ochiladi: **http://localhost:5173**.
5. Ish davomida ikkala server oynasi ochiq qolsin. To‘xtatish uchun har birida `Ctrl+C` bosing.

Alohida ishga tushirish: `start_backend.bat`, so‘ng `start_frontend.bat`.
API hujjatlari: http://127.0.0.1:8000/docs
Tekshiruvlar: `run_tests_windows.bat`.

BAT skriptlar ushbu Linux muhitida Windows orqali bajarilmadi. Ularning haqiqiy Windows sinovi foydalanuvchi kompyuterida bajariladi.

## Birinchi foydalanish

1. **Korpuslar** → korpus nomi va tavsifini yozing → **Saqlash**.
2. **Hujjatlar** → korpusni tanlang → TXT/DOCX/PDF fayl tanlang → **Yuklash**. Yoki **Matn qo‘shish** orqali sarlavha va matn kiriting. Muallif, yil va janrni ham kiritish mumkin.
3. **Korpus qidiruvi** → kerakli korpusni tanlang → so‘z yozing → **Qidirish**.
4. Tahlil turini tanlang: **KWIC**, **Kollokatsiya**, **Chastota**, **N-gram**, **Kontekst**. Parametrlarni yoki tabni o‘zgartirgach **Qidirish** ni yana bosing.
5. KWIC da manba nomini bosing: asl hujjat ochiladi, topilgan qism ajratiladi, joylashuv belgilar bo‘yicha ko‘rsatiladi.
6. Hujjatni tahrirlash va o‘chirish amallari **Hujjatlar** bo‘limida; korpusni qayta nomlash **Korpuslar** bo‘limida.

Korpusni o‘chirish uning barcha hujjatlarini ham o‘chiradi. Dastur amal oldidan tasdiq so‘raydi. Qayta tiklash uchun oldindan bazaning nusxasini oling.

## Qidiruv va tahlil qoidalari

- **Aniq so‘z** — bitta to‘liq token; `til` so‘rovi `tili` yoki `tilni` ni topmaydi.
- **Aniq ibora** — bir gap ichidagi ketma-ket tokenlar. Tinish belgilari token hisoblanmaydi.
- **AND / OR / NOT** — so‘zlarni bo‘shliq bilan ajrating va amalni menyudan tanlang. Operatorlarni matnga yozish shart emas. Shartlar **butun hujjat** bo‘yicha tekshiriladi. NOT uchun `til avtomobil` birinchi so‘z bor, ikkinchisi yo‘q hujjatlarni tanlaydi. Bir so‘zli NOT mos so‘z yo‘q hujjatlarni eski `/api/search` API orqali topadi; ularda ajratiladigan so‘z bo‘lmagani sabab tahlil jadvali bo‘sh bo‘ladi.
- Apostrof turlari va Unicode NFC normallashtiriladi; odatda katta-kichik harf farqlanmaydi. Kengaytirilgan qidiruvda harflar farqini yoqish mumkin.
- Lotin/kirill tanlovi gapning yozuvini filtrlaydi. Aralash yozuvda kirill belgisi mavjud gap kirill hisoblanadi. Avtomatik transliteratsiya qilinmaydi.
- «Matndagi mavzu so‘zi» hujjat matnidagi oddiy qismiy moslik filtri; alohida mavzu metama’lumotlari eski sxemada yo‘q.
- KWIC oynasi ikki tomondagi token sonini belgilaydi; gap chegarasidan tashqariga chiqmaydi. Jadval sahifasi 20 qator. Chap/o‘ng kontekst yoki manba nomi bo‘yicha saralash mavjud.
- Kontekstda oldingi/keyingi 0–3 ta gapni qo‘shib ko‘rish mumkin.
- Kollokatsiya gap ichidagi ±1–30 token oynasida hisoblanadi. Jadval qo‘shni **so‘z** soni va PMI ni ko‘rsatadi. PMI: `log2(birga_uchrash * jami_token / (tayanch_uchrash * qo‘shni_so‘z_chastotasi))`. Bu oynali ko‘rsatkich; kam chastotali so‘zlar yuqori PMI olishi mumkin. Bu grammatik birikma yoki lemma aniqlagich emas.
- N-gram 1–5 tokenli ketma-ketliklarni hisoblaydi; gap chegarasidan o‘tmaydi. So‘rov bo‘sh bo‘lsa barcha N-gramlar, yozilgan bo‘lsa so‘rov tokenlaridan biri qatnashganlari olinadi.
- Chastota: token soni, uchrashlar, hujjat soni, 1 mln tokenga nisbiy chastota. Maxraj tanlangan korpus va metama’lumot filtrlariga mos tokenlar soni; AND/NOT natijasiga kirgan hujjatlar bilangina cheklanmaydi.
- Bosh sahifadagi diagrammalar haqiqiy saqlangan ma’lumotlardan olinadi. Eng ko‘p qidirilgan so‘zlar serverda sanaladi; oxirgi 10 ta so‘rov ushbu brauzerda alohida saqlanadi.
- **Eksport** joriy sahifa natijalari va hisoblarini JSON qiladi. **Hisobotlar** umumiy statistika JSON faylini beradi. Butun korpus eksporti sifatida ko‘rsatilmaydi.
- Lemma, grammatik qolip va avtomatik transliteratsiya modullari ulanmagan. Lemma va grammatik boshqaruvlar o‘chiq.

## Fayl turlari

TXT — UTF-8 yoki UTF-8 BOM. DOCX — asosiy paragraflar. PDF — ajratiladigan matnli sahifalar. DOCX jadvallari va izohlar hozircha import qilinmaydi. Skanerlangan PDF uchun OCR alohida bajarilishi kerak. Fayl chegarasi **5 MB**. Yuklangan matn gap va tokenlarga ajratilib, SQLite da saqlanadi.

## Oldingi bazani saqlash

Eski jadvallar va `/api/corpora`, `/api/documents`, `/api/search`, `/api/concordance`, `/api/statistics` endpointlari saqlandi. Yangi imkoniyatlar `backend/app/extensions.py` da qo‘shildi. Modelga faqat yangi `search_logs` jadvali qo‘shildi; eski ustunlar o‘zgartirilmadi.

Arxivdagi oldingi loyihada haqiqiy `.db` fayli bo‘lmagan. Yangi paket ham bo‘sh boshlanadi. Agar kompyuteringizda oldindan baza mavjud bo‘lsa:

1. Eski va yangi serverlarni to‘xtating.
2. Eski `data\uzcorpus.db` faylining zaxira nusxasini oling.
3. Uni yangi loyihadagi xuddi shu `data\uzcorpus.db` joyiga nusxalang. Yangi ma’lumot kiritilgan bazaning ustiga yozmang.
4. Yangi backendni ishga tushiring. Qo‘shimcha jadval, FTS5 indeks va triggerlar avtomatik yaratiladi.

Standart baza: `data/uzcorpus.db`. Boshqa joy ishlatish uchun backendni ishga tushirishdan oldin `DATABASE_URL` muhit o‘zgaruvchisini o‘rnating. Migratsiyadan oldin nusxa olish majburiy amaliy tavsiya.

## Texnik tuzilish

```text
UzCorpus_Manager/
  backend/app/          FastAPI, eski API, qo‘shimcha tahlil API
  backend/tests/        12 ta backend testi
  backend/requirements.txt
  frontend/src/         React, TypeScript, Tailwind, Recharts, Lucide
  frontend/dist/        Oldindan yig‘ilgan frontend
  frontend/package-lock.json
  data/samples/         Oldingi namunaviy matn; avtomatik yuklanmaydi
  install_windows.bat
  start_backend.bat
  start_frontend.bat
  start_all.bat
  run_tests_windows.bat
```

Frontend bir xil `/api` manzilidan Fetch orqali so‘rov yuboradi. Vite proksi uni `127.0.0.1:8000` ga yo‘naltiradi. Shuning uchun alohida CORS ruxsati kerak emas. Dastur hozir mahalliy ishlatish uchun, serverlar faqat loopback manziliga bog‘lanadi.

SQLite da tokenlar va tashqi kalitlar indekslangan. Qo‘shimcha FTS5 tashqi kontent indeksi va insert/update/delete triggerlari mavjud; `/api/fulltext?q=...` orqali ishlatiladi. Asosiy lingvistik tahlil apostroflarga mos normalizatsiyalangan token indeksidan foydalanadi. Server ishga tushganda FTS indeks qayta quriladi. Hujjat tahririda gap/token indekslari qayta yoziladi; o‘chirishda kaskad tozalanadi. Bu sinxron mahalliy versiya: millionlab hujjatlar uchun import navbati, vazifalarni fonda bajarish, limitlangan hujjat ro‘yxati va tahlil hisoblarini keshlash hali kerak. Katta hajm uchun yuklama testi o‘tkazilmagan.

## Asosiy yangi API

- `GET /api/analysis` — q, kind, mode, corpus_id, author, year, genre, topic, script, case_sensitive, window, n, context, page, page_size, sort.
- `PUT /api/corpora/{id}` — nom/tavsifni yangilash.
- `PUT /api/documents/{id}` — matn/metama’lumotni yangilash va qayta indekslash.
- `GET /api/dashboard` — diagrammalar va qidiruvlar statistikasi.
- `GET /api/capabilities` — NLP modullari holati.
- `GET /api/fulltext` — qo‘shimcha FTS5 qidiruvi.

## Sinov natijasi

Linux/Python 3.12 muhitida `pytest -q`: **12 passed**. Mavjud 5 ta test saqlandi; 7 ta yangi test qo‘shildi. Qamrov: CRUD, TXT/DOCX/PDF, tokenlash, AND/OR/NOT, ibora, harf farqi, KWIC pozitsiyasi va sahifalash, filtrlar, kontekst, N-gram, chastota, kollokatsiya, qayta indekslash va FTS triggerlari. Kutubxonalardan 2 ta deprecation ogohlantirishi keladi.

`npm test`: **4 passed**. API yo‘llari, filtr parametrlarining kodlanishi, fayl yuklash sarlavhalari va xato xabarlari tekshirildi.

`npm run build`: muvaffaqiyatli. TypeScript tekshiruvi va Vite yig‘ilishi bajarildi. Vite `/api` proksi → FastAPI → vaqtinchalik SQLite integratsiyasi haqiqiy HTTP so‘rovlari bilan alohida tekshirildi: korpus/hujjat yaratish, beshta tahlil turi va bosh sahifa statistikasi.

Brauzer orqali vizual va interaktiv tekshiruv ushbu muhitdagi mahalliy serverga ulanish cheklovi sabab yakunlanmadi. Windows BAT fayllari Windows tizimida hali bajarilmagan. Shu cheklovlar yashirilmagan; Windowsda `run_tests_windows.bat` va quyidagi qo‘lda tekshiruvni bajaring.

Qo‘lda tekshiruv: korpus yaratish → hujjat yuklash → so‘zni qidirish → 5 ta tabni tekshirish → manbani ochish → hujjatni tahrirlash → qayta qidirish → mobil o‘lchamda menyu va jadvalni tekshirish.

## Xatolarni tuzatish

- **Python/py topilmadi:** Python ni PATH bilan o‘rnating; CMD ni qayta oching.
- **npm topilmadi:** Node.js LTS ni o‘rnating va CMD ni qayta oching.
- **ModuleNotFoundError:** `install_windows.bat` ni qayta bajaring; backend aynan `.venv\Scripts\python.exe` bilan ochilsin.
- **Serverga ulanib bo‘lmadi:** backend oynasidagi xatoni o‘qing; http://127.0.0.1:8000/api/health manzilini tekshiring.
- **Port band:** oldingi UzCorpus oynalarini `Ctrl+C` bilan to‘xtating; 8000 va 5173 portlar bo‘sh bo‘lsin. Vite boshqa portga yashirin o‘tmaydi.
- **Fayl o‘qilmadi:** UTF-8 TXT yoki matnli PDF bilan sinang. Kengaytmani almashtirish fayl formatini o‘zgartirmaydi.
- **Natija topilmadi:** hujjat kiritilganini, tanlangan korpus/filtrlarni va so‘zning to‘liq shaklini tekshiring.
- **no such module: fts5:** FTS5 mavjud zamonaviy rasmiy Python distributividan foydalaning.
- **Bazani zaxiralash:** ikkala serverni to‘xtatib, `data` papkasini nusxalang.

## Linux/macOS (dasturchilar uchun)

Backend papkasida: `python3 -m pip install -r requirements.txt`, so‘ng `python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
Frontend papkasida: `npm ci`, so‘ng `npm run dev`.
