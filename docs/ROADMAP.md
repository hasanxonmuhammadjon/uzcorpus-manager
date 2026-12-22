# UzCorpus Manager — rivojlantirish rejasi

Hozirgi holat (v0.3): FastAPI + SQLite backend (~400 qator), React/TS frontend, KWIC, kollokatsiya, chastota, N-gram, kontekst. 12 backend testi o'tadi. Quyidagi reja ustuvorlik bo'yicha tartiblangan; har bosqichda «tayyor» mezoni berilgan.

## 0-bosqich. Poydevor (1–2 kun)
- [ ] CI: GitHub Actions — pytest, `npm run build`, Vitest. *Mezon: har PR'da yashil galochka.*
- [ ] macOS/Linux ishga tushirish: `Makefile` yoki `run.sh` (hozir faqat `.bat`). *Mezon: `make dev` bilan ikkala server ko'tariladi.*
- [ ] `Dockerfile` + `docker-compose.yml` (bitta buyruq bilan ishga tushirish).
- [ ] Alembic migratsiyalari (hozir sxema qo'lda yaratiladi), `.env` orqali sozlash, CORS cheklash.
- [ ] Lisenziya tanlash (kod uchun), `CONTRIBUTING.md`.

## 1-bosqich. O'zbek tili uchun matn sifati (eng katta ta'sir)
- [ ] **Tokenizer/gap ajratgich:** `3,2 GHz`, `G'.`, qisqartmalar (`AQSH`, `mln.`, `v.b.`) gapni noto'g'ri bo'ladi — qisqartmalar lug'ati va raqam qoidalari. Test korpusida aniqlikni o'lchash.
- [ ] **Apostrof birxilligi:** `o‘ g‘ ’ ʼ '` — saqlashda bitta shaklga keltirish (korpus ichida «o‘zgarmaydi» va «o'zgarmaydi» bir so'z sanalishi), asl matnni ham saqlash.
- [ ] **Lotin ↔ kirill transliteratsiya** (2023-yil rasmiy alifbo qoidalari bo'yicha) va qidiruvda ikkala yozuv.
- [ ] **Lemmatizatsiya/morfologiya:** `til`, `tili`, `tilni` bitta lemma. Variantlar: qoidaga asoslangan qo'shimcha kesgich → keyin mavjud o'zbek morfologik analizatorlari bilan integratsiya. Qidiruvda «lemma bo'yicha» rejimi.
- [ ] **Matnni tozalash moduli** (hozir qo'lda): reklama/menyu qoldiqlari, buzuq harflar (`ş ç ö ğ`), takroriy bo'shliq, tugallanmagan abzaslarni aniqlash — import vaqtida «oldindan ko'rish va tasdiqlash» oynasi, o'zgarishlar hisoboti bilan.
- [ ] Stop-so'zlar ro'yxati (chastota va kollokatsiya uchun).

## 2-bosqich. Tahlil sifati
- [ ] Kollokatsiya: PMI bilan birga **log-likelihood, t-score, Dice**; minimal chastota filtri (kam uchraydigan so'zlar PMI'ni shishirib yuboradi).
- [ ] KWIC: regex va wildcard (`o'zgar*`), POS emas — hozircha so'z shakli bo'yicha; natijani **CSV/XLSX/TXT** ga eksport (hozir faqat JSON).
- [ ] Korpuslarni solishtirish (raw va tahrirlangan, yil yoki janr bo'yicha): keyness (log-likelihood), neologizm kandidatlarini topish uchun «yangi so'zlar» hisoboti.
- [ ] Vaqt bo'yicha chastota grafigi (yil/oy kesimida).
- [ ] Ixtiyoriy: n-gram va kollokatsiya uchun so'z bulutini emas, tarmoq grafigi.

## 3-bosqich. Ma'lumot kiritish
- [ ] **ZIP/papka bo'yicha ommaviy import** + metama'lumotni CSV'dan o'qish (`manifests/*.csv` allaqachon shu formatda).
- [ ] Yig'ish jurnali (Yig‘ish_jurnali.xlsx) bilan integratsiya: manba, URL, ruxsat holati, nashr sanasi, izoh — hujjat sahifasida ko'rinadi va filtrlanadi.
- [ ] Dublikat aniqlash (matn xeshi / yaqinlik), ruxsat holati bo'yicha «eksportga kiritilmasin» belgisi.
- [ ] Yuklash chegarasini oshirish va katta fayllarni fonda indekslash.
- [ ] Ixtiyoriy: URL'dan import (robots.txt va ruxsatni hurmat qilgan holda).

## 4-bosqich. Unumdorlik va ishonchlilik
- [ ] 1 mln+ token bilan yuk testi; hozirgi tahlillar (Python tsiklida) uchun SQL agregatsiyalar va indekslar.
- [ ] SQLite FTS5 indeksidan keng foydalanish; tahlil natijalarini keshlash.
- [ ] Sahifalash serverda (hozir bir qism natijalar brauzerda).
- [ ] Testlar: tokenizer uchun «oltin» misollar, API uchun to'liq integratsion testlar, frontend uchun Playwright E2E.
- [ ] Xatoliklarni jurnalga yozish, baza zaxira nusxasi (`export/import .db`).

## 5-bosqich. Foydalanuvchi tajribasi
- [ ] Hujjat tahrirlash oynasida **farq ko'rinishi** (raw ↔ tahrirlangan) va qaytarish.
- [ ] Tungi rejim, mobil moslik, klaviatura yorliqlari, `Uz`/`En` interfeys.
- [ ] Qidiruv tarixi serverda, saqlangan so'rovlar, natijani havola sifatida ulashish.
- [ ] Ko'p foydalanuvchi: kirish, rollar (muharrir/ko'ruvchi), tahrir tarixi (audit jurnali).

## 6-bosqich. Joylashtirish
- [ ] Docker image → bepul hosting (Fly.io/Render) yoki universitet serveri; demo uchun faqat ruxsat etilgan ochiq matnlar bilan korpus.
- [ ] GitHub Pages'da hujjatlar sayti; relizlar (`v0.4`, `v0.5`) va `CHANGELOG.md`.

## Tavsiya etilgan tartib
1. 0-bosqich (CI + Docker) → 2. Tokenizer va apostrof birxilligi (1-bosqich) → 3. Ommaviy import + matn tozalash → 4. Kollokatsiya statistikalari va CSV eksport → 5. Lemmatizatsiya → qolganlari.

## Mualliflik huquqi haqida
Yig'ilgan matnlar (masalan, kun.uz maqolalari) ommaviy omborga qo'yilmaydi — faqat metama'lumot. Matnni tarqatishdan oldin manba ruxsatini tekshiring.
