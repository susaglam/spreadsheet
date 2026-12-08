# Devam noktası — panoların klon20'de gözden geçirilmesi

updated: 2026-12-08 · branch: `20.0` · written: before auto-compact

Bu dosya ÇATAL deposunda, çünkü iş bu deponun kodu ve bu depo push edilebiliyor; planın
kendisi `E:/cs-odoo-modules/plans/cross-cutting/odoo-20/plan.md` içinde (madde
**T2.14.16**, alt madde **T2.14.16a**) ve `cs-odoo-modules` şu an BAŞKA bir oturumun
henüz yayınlanmamış commit'ini taşıdığı için oraya push edilmedi.

**State (2026-12-08):**

- Çatalın `20.0` dalı: `origin/20.0` = `968968b`; yerelde bir commit ileride, `7defd3f`
  — **push edilmedi**.
- 12 pano modülü klon20'ye kuruldu ve sürümleri güncel: servis `badvogel-odoo-20-klon`
  (`anuot5lyq8tnorc8czhioqm1`), veritabanı `badvogel_db_2026_klon20`, adres
  https://klon20.badvogel.nl — pano kayıtları **id 20–31** (modül sırasıyla: sale, crm,
  hr, stock, ecommerce, purchase, purchase_stock, campaign_roi, customer_segmentation,
  quote_conversion, stock_sales_correlation, vendor_scorecard). Doğrudan açmak için
  `/odoo/dashboards?dashboard_id=<id>`.
- `ops/odoo20/klon_push.sh` artık `KLON_PUSH_REPO` ile başka bir addons deposundan modül
  alabiliyor (cs-odoo-modules `612a6ff9b`) — çatal kendi ağacında durduğu için bu
  olmadan bir klona hiç gönderilemiyordu.
- **12 panonun 12'si tarayıcıda gözden geçirildi** (2026-12-08). Gerçek veriyle
  çalışanlar: 20 satış (261 sipariş, 32.600€), 23 stok (5204 hareket), 24 e-ticaret (46
  sipariş), 29 teklif→sipariş (%91,7 dönüşüm, iki tablo da dolu), 26 satınalma alımları,
  28 segmentasyon, 30 stok+satış, 31 tedarikçi puanı. Yapısı doğru ama bu kopyada verisi
  olmayanlar: 21 crm, 27 kampanya. Konsolda panolara ait **sıfır hata** (iki uyarı
  `cs_advanced_search`'ten, başka bir kulvar).
- Kapı yeşil (WSL'de 24 hook), `tools/` içindeki dört denetim temiz.

**In progress:** panoların geri kalanı — **id 24, 25, 26, 27, 28, 29, 30, 31** — henüz
tarayıcıda açılmadı. Her biri için bakılacaklar: `#ERROR` hücresi var mı, grafik
çiziliyor mu, tablonun 10 satırı dolu mu, başlıklar Türkçe mi, konsolda hata var mı.

**Next single step:** `https://klon20.badvogel.nl/odoo/dashboards?dashboard_id=24`
(e-ticaret) ile devam et, sonra 25'ten 31'e sırayla.

**Open owner decisions:**

- `spreadsheet_loyalty_dashboard_oca` klon20'ye KURULMADI: `loyalty` uygulaması orada
  kurulu değil ve üretim kopyasına yeni bir uygulama kurmak sahibin kararı. Kurulsun mu?
- T2.14.16a — bir "rehber" listesi dönem filtresine bağlanmalı mı? `hr` panosunun
  "Çalışan Rehberi" listesi `create_date` ile filtreye bağlı, bu yüzden 6 çalışan varken
  tablo boş. Satış panosundaki "Son Siparişler" için filtre doğru, rehber için değil.
  Aynı soru `stock_sales_correlation`'ın ürün listesi için de geçerli.

**Traps met this session:**

- Modüller arası `tests.common` import'u: pano modüllerini klona gönderdim ama
  sözleşmeyi taşıyan `spreadsheet_dashboard_oca`'yı göndermedim (orada
  20.0.1.0.1'de kalmıştı, o dosya daha yoktu), ve her test koşusu registry
  yüklenirken `ModuleNotFoundError` ile düştü — tek bir assertion koşmadan.
  klon20'de **dört** modül geriydi, tracebacke adı geçen bir tanesi değil.
  İkisi de yapıldı: beş modül depoyla eşitlendi, ve on içe aktarıcının hepsi
  artık sebebi yazan bir skip'e düşüyor (`8ec2366`). Field manual kaydı:
  ~/.claude `465b6a5`. **Klona modül gönderirken: içe aktardıkları modülü de
  gönder.**

- Bir figür piksel, hücre satır koordinatında: grafik kendi tablosunun üstüne
  çizilebiliyor ve hiçbir test görmüyor. Field manual: "A spreadsheet dashboard's chart
  is drawn ON TOP of its own table" (~/.claude `bee628a`). Denetimi
  `tools/check_figure_overlap.py`, kapıda.
- `validate_data.odoo_chart()` 19.3+ iş kitabında üst düzey Odoo grafiğini hiç görmüyor
  (matrix, ~/.claude `2e6597a`); `tools/check_against_core.py` bu yüzden kendi
  yürütücülerimizi de birleştiriyor.
- Kapı Windows'ta asla yeşile dönmez; WSL'de koşulacak (depo README'sinde).

**Don't touch:**

- `E:/cs-odoo-modules` çalışma ağacında başka bir oturumun `cs_advanced_search`
  değişiklikleri duruyor ve dalda yayınlanmamış bir handoff commit'i var — o depoya
  `git add -A` yapma, commit'leri yol belirterek al, push etme.
- klon20 canlı değil ama tek kopya: `ops/odoo20/klon_push.sh` host kilidi kullanıyor,
  paralel push yapma.

**Where things are:**

- Kod: `E:/odoo-modules/spreadsheet`, dal `20.0`.
- Plan: `E:/cs-odoo-modules/plans/cross-cutting/odoo-20/plan.md`, T2.14.16.
- Denetimler: `tools/check_workbooks.py`, `tools/check_figure_overlap.py`,
  `tools/check_against_core.py` (kapıda) ve `tools/check_functions.mjs`,
  `tools/migrate_workbooks.mjs` (elle, çekirdek sabiti taşındığında).
- Çekirdek karşılaştırması:
  `docs/reviews/2026-12-07-odoo20-core-bump-c6306830-dd797414.md`.

**Bridges touched:** yok — bu iş planın Faz 2 spreadsheet bloğunun içinde kaldı,
`plans/KOPRULER.md` satırlarına dokunulmadı.
