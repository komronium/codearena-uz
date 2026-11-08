# Pog‘onalar: Codeforces darajalari o‘rniga o‘zimizning tizim

Sana: 2026-11-07. Holat: egasi tasdiqladi (“hammasini qil”), lokal qurildi; Apple qatlami bilan birga chiqadi.

## Nima va nega

Hozir reyting darajalari Codeforces’dan ko‘chirilgan: nomlari (Newbie … Legendary Grandmaster), ranglari va
“legendary” yozuvi. Sayt egasi o‘zimizga xos, noyob tizim istaydi. Ikki talab aytildi:

1. **Hech kimni kamsitmasin.** Pastki darajalarni “qum, shag‘al” kabi arzimas nomlar bilan atash — talabani
   yerga urish. Codewars’ning kyu tizimi bu muammoni yechadi: raqam — ustalikkacha qolgan masofa, “8 kyu”
   haqorat emas, yo‘lning boshi.
2. **Kichik o‘lchamda ham bir-biridan farq qilsin.** Ism yonidagi 14–16 px belgida ham daraja darhol
   o‘qilsin. Mayda detal emas, raqam va rang farq qiladi.

Tanlangan yo‘nalish (egasi tanladi): **R1 — pog‘ona**, profil tepasi uchun **B — belgi markazda**.

## Maqsadlar

- 8 ta daraja “pog‘ona” deb ataladi: **8-pog‘ona** eng pastda, **1-pog‘ona** eng yuqorida (egasi raqamlarni
  shu tartibda qoldirdi, “1 — yuqori” ekani bilan).
- Chegaralar (2026-11-08 da qayta o‘lchandi, pastdagi bo‘limga qarang): 8 → 0–599, 7 → 600–749, 6 → 750–899,
  5 → 900–1024, 4 → 1025–1149, 3 → 1150–1249, 2 → 1250–1349, 1 → 1350+.
- Ranglar Codewars’dagidek **juftlab**: 8–7 kulrang, 6–5 sariq, 4–3 ko‘k, 2–1 binafsha. Juftning yuqori pog‘onasi
  (7, 5, 3, 1) belgisi **to‘la bo‘yalgan**, raqami kesib olingandek; pastkisi (8, 6, 4, 2) — konturli.
- **Belgi**: olti burchak, ichida pog‘ona raqami, pog‘ona rangida. Ism ko‘rsatiladigan hamma joyda ism yonida.
- **Profil tepasi (B)**: o‘ngda katta pog‘ona belgisi (nozik nur bilan), ostida pog‘ona nomi va keyingi
  pog‘onagacha chiziq (“1-pog‘onagacha 155”); orqada juda xira olti burchakli naqsh. Avatar, ism, maktab,
  guruh, statistikalar o‘z joyida qoladi.
- **Usta**: 1-pog‘onadan yuqorisi uchun nom sifatida band qilinadi, hozir yo‘q (chegarasi keyin belgilanadi).

## Maqsad emas

- Reyting matematikasi, chegaralar, bo‘linmalar (Div. 1–5) o‘zgarmaydi.
- Duel reytingi, nishonlar (badges: bronza/kumush/oltin) o‘zgarmaydi — ular boshqa tizim.
- “Usta” darajasini hozir qo‘shish.

## Anti-maqsadlar (bo‘lsa — muvaffaqiyatsizlik)

- Biror joyda Codeforces nomi (Newbie, Pupil, … Grandmaster) yoki “Bir chevron/Dafna/Toj” kabi eski belgi
  nomi qolib ketsa.
- Belgi kichikda o‘qilmasa yoki yorug‘ rejimda sariq raqam ko‘rinmay qolsa (matn 4.5:1, chiziq 3:1).
- Saqlangan ma’lumot buzilsa: kimdir qayta “Tabriklaymiz” oynasini ko‘rsa yoki ko‘rmay qolsa.

## Cheklovlar

- `users.seen_tier` Codeforces nomlarini saqlaydi (accounts 0012); daraja ko‘tarilish oynasi shunga tayanadi.
- API (`apps/api/serializers.py`) `tier` va `tier_color` qaytaradi — tashqi iste’molchilar bo‘lishi mumkin.
- Sayt faqat o‘zbekcha; `tier_label` hozir faqat `get_language() == "uz"` bo‘lsa tarjima qiladi va amalda
  inglizcha nom chiqaradi (productionda ham shunday ko‘rindi).
- `tests/test_frontend.py::test_tier_colours_are_not_used_raw_as_text`: daraja rangi matnga to‘g‘ridan-to‘g‘ri
  emas, `.ca-tier-ink` orqali beriladi (u allaqachon ikki shablonda buzilgan — tuzatilishi kerak).
- Apple uslubidagi qatlam (`frontend/src/apple.css`, branch `feature/apple-design`, commit qilinmagan) bilan
  bir ishchi daraxtda. Sinov (spike) o‘zgarishlari ham shu yerda, “SPIKE” deb belgilangan.

## Egasi qaror qilganlar

- R1: pog‘ona, 8 → 1, keyin Usta (keyinroq). Raqam tartibi shunday qoladi.
- Juft ranglar (Codewars kabi).
- Ism yonida olti burchakli raqamli belgi.
- Profil tepasi: B.

## Mening qarorlarim (tekshiring)

1. **Ma’lumot migratsiyasi yo‘q.** Ichki kalitlar (`RATING_TIERS` dagi nomlar, `seen_tier`) o‘zgarmaydi;
   faqat ko‘rinadigan nom (`tier_label`) va rang almashadi. `tier_label` til kodidan qat’i nazar pog‘ona
   nomini qaytaradi.
2. **API**: `tier` (eski kalit) va `tier_color` (yangi rang) qoladi, qo‘shiladi: `tier_label` (“3-pog‘ona”)
   va `pogona` (3). Eski maydon o‘chirilmaydi.
3. **Eski belgilar olib tashlanadi**: `TIER_BANNERS` (chiziq, chevronlar, planka, dafna, toj), `.ca-banner-*`,
   `.ca-art-*` rasmlari, “legendary” yozuvi (`|lg`, `.ca-lg`). Harfli avatar oddiy pog‘ona rangi tusida qoladi.
4. **Daraja ko‘tarilish oynasi**: “8-pog‘ona → 7-pog‘ona”, katta pog‘ona belgisi (profildagi kabi),
   “Tabriklaymiz! Siz endi 7-pog‘onadasiz”. Rasm nomi (“Bir chevron”) gapi olib tashlanadi.
5. **Ranglar** (ikkala rejim uchun bitta qiymat, matnda `.ca-tier-ink` siyohga tortadi):
   kulrang `#8E8E93`, sariq `#D9A400`, ko‘k `#0A84FF`, binafsha `#AF52DE`. Spike’da yorug‘ va qorong‘i
   rejimda o‘qilishi ko‘rildi; kontrast testlari bilan tasdiqlanadi.
6. **Belgi bitta komponent**: `{% pogona_badge rating size %}` (yoki include) — olti burchak + raqam, SVG,
   `aria-label="3-pog‘ona"`. Ism yonida 1.05em, profil tepasida ~118 px (nur bilan), oynada katta.
7. **Profil tepasi foni**: `.ca-hud` grafit (ikkala rejimda to‘q) + xira olti burchakli naqsh (SVG pattern,
   ~4.5% oq), chap tomonda fon tekis (o‘qilishi uchun gradient bilan so‘nadi). Tasmaning pog‘ona rangiga
   bo‘yalishi (`ca7-ptier-band`, `color-mix(--tier …)`) olib tashlanadi.
8. **Keyingi pog‘onagacha**: `next_tier()` dan; 1-pog‘onada (eng yuqori) chiziq o‘rniga “Eng yuqori pog‘ona”.

## Tegadigan joylar

- `apps/accounts/tiers.py` — ranglar, `TIER_UZ` → pog‘ona nomlari, `tier_label`, `TIER_BANNERS` o‘chadi,
  `pogona(rating)` funksiyasi.
- `apps/accounts/templatetags/tiers.py` — `pogona`, belgi tegi; `lg`, `tier_slug` o‘chadi.
- `apps/accounts/context_processors.py` — tier-up oynasi ma’lumoti (rasm nomisiz, pog‘ona raqamlari bilan).
- `apps/accounts/charts.py`, `views.py` (reyting sahifasi taqsimot kartasi, profil), `apps/home/views.py`,
  `apps/moderation/rating_stats.py` — nomlar `tier_label` orqali.
- `apps/api/serializers.py` — yangi maydonlar.
- Shablonlar: `accounts/_u7.html`, `accounts/_user.html` (`ca-user-tier` matni), `accounts/profile.html`
  (tepa, “…gacha”), `accounts/rating.html`, `accounts/profile_edit.html`, `_user_menu.html`,
  `classroom/_duel_status.html`, `contests/detail.html`, `base.html` (tier-up oynasi).
- CSS: `.ca-banner-*`, `.ca-art-*` (21 qoida), `.ca-lg`, `ca7-ptier-band`; yangi `.ca-pg`, profil tepasi.
- Testlar: `apps/accounts/tests.py`, `apps/api/tests.py` dagi Codeforces nomlari; yangi testlar —
  pog‘ona nomi/raqami har chegarada, tier-up oynasi matni, belgi `aria-label`, API maydonlari,
  hech bir sahifada Codeforces nomi qolmagani.

## Quruvchiga qoldirilganlar

- SVG’ning aniq o‘lchamlari, nur kuchi, naqsh zichligi (spike va `gen_profile.py` maketi namuna).
- Belgi tegining shakli (inclusion tag yoki filter + include).
- Spike o‘zgarishlarini tashlab, toza qilib qayta yozish (spike — namuna, asos emas).

## Egasining javobi

- Apple uslubidagi qatlam bilan **birga** chiqadi (“hammasini bir qilib”).
- Reyting filtri havolasi endi pog‘ona raqami bilan: `?tier=3` (eski `?tier=Master` havolalar ham ishlaydi).

## Qayta o‘lchash (2026-11-08)

Egasi: "1-pog‘onaga eng kuchli bir hovuch (taxminan 5%) chiqsin".

**Ma’lumot (production, 38 reytingli):** formula reytingni 1000 atrofida ushlaydi (yashirin o‘rtacha 989), guruh
yoyilishi ~195. Eski shkala (200 lik, 1900 gacha) uchun 1900 o‘rtachadan 4,5 yoyilish yuqori: 1–2-pog‘ona bo‘sh,
3-pog‘onada 1 kishi, odamlarning 50% i kulrangda (8–7) edi. 18 raunddan keyin ham peshqadam ~1500 da turibdi.

**Hisob:** 5% ↔ o‘rtacha + 1,65 yoyilish ≈ 1350. Yangi boshlovchi rampasidan keyin (6-musobaqadan) bir natija
reytingni o‘rtacha ±51 ga siljitadi (p75 = 76): 100 lik pog‘onada har 5 natijadan biri pog‘ona tushiradi, 125 likda
6 tadan biri. Shuning uchun o‘rta pog‘onalar 125, eng yuqori ikkitasi 100 lik.

**Natija bugungi ma’lumotda:** 8:6, 7:4, 6:9, 5:7, 4:5, 3:3, 2:2, 1:2 kishi (1-pog‘ona — ruxwon, shoxruxradjabov).
Rampa tugagach: 1, 2, 9, 12, 6, 4, 2, 2 — o‘rta talaba 5–4-pog‘onada.

**Ko‘chirish:** hech kim pastga tushmaydi. `accounts.0038_pogona_rescale` hammaning `seen_tier`ini yangi pog‘onaga
yozadi — qayta o‘lchash uchun "Tabriklaymiz" oynasi ochilmaydi.

**Keyin:** ~100 reytingli bo‘lganda qayta tekshirish: guruh o‘sgan sari yoyilish kengayadi, chiziqlar yuqoriga
ko‘chishi mumkin (pog‘ona nomlari o‘zgarmaydi).

## Ranglar tadqiqoti (2026-11-08)

O‘lchov sahifadagi haqiqiy ranglarda (82% pog‘ona rangi + 18% siyoh), barcha juftlar, ikkala mavzu, dataviz
validatori (Machado 2009 rang ko‘rlik modeli) va WCAG bo‘yicha.

| Variant | Rang ko‘r (≥8) | Oddiy ko‘z (≥15) | "Yomon" qizildan |
|---|---|---|---|
| binafsha (avvalgi) | 5,1 ❌ ko‘k bilan qo‘shiladi | 15,3 | 21,7 |
| qizil | 10,3 | 17,2 | **4,5 ❌ xato/pasayish rangi bilan bir xil** |
| **siyoh (qora kamar)** | **9,4 (uchala tur)** | **17,2** | **32+** |

Tanlandi: kulrang #86868B → sariq #E0A800 → ko‘k #007AFF → siyoh (yorug‘da qora, qorong‘ida va qorong‘i
lentalarda oq) — karate kamarlari tartibi. Raqam matn hisoblanadi (WCAG 1.4.3, 4,5:1): konturli belgida raqam
konturdan ko‘ra siyohga ko‘proq tortiladi (sariq 2,66:1 edi), to‘la sariq belgida raqam qora. Harfli avatarlar
`--tier-av` oladi (yuqori juftda grafit, oq harf qorong‘ida ham o‘qiladi). API haqiqiy hex beradi (#1D1D1F).
