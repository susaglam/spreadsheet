# Devam noktası — panoların klon20'de gözden geçirilmesi

updated: 2026-12-08 · branch: `20.0` · durum: **iş bitti, iki karar sahibde**

Bu dosya ÇATAL deposunda, çünkü iş bu deponun kodu ve bu depo push edilebiliyor; planın
kendisi `E:/cs-odoo-modules/plans/cross-cutting/odoo-20/plan.md` içinde (madde
**T2.14.16**, alt madde **T2.14.16a**) ve `cs-odoo-modules` şu an BAŞKA bir oturumun
henüz yayınlanmamış commit'ini taşıdığı için oraya push edilmedi.

**State (2026-12-08):**

- Çatalın `20.0` dalı: `origin/20.0` = **`1dd7383`** — yerel ile eşit, hepsi push
  edildi.
- 12 pano modülü klon20'ye kuruldu: servis `badvogel-odoo-20-klon`
  (`anuot5lyq8tnorc8czhioqm1`), veritabanı `badvogel_db_2026_klon20`, adres
  https://klon20.badvogel.nl — pano kayıtları **id 20–31** (modül sırasıyla: sale, crm,
  hr, stock, ecommerce, purchase, purchase_stock, campaign_roi, customer_segmentation,
  quote_conversion, stock_sales_correlation, vendor_scorecard). Doğrudan açmak için
  `/odoo/dashboards?dashboard_id=<id>`.
- **12 panonun 12'si tarayıcıda gözden geçirildi.** Gerçek veriyle çalışanlar: 20 satış
  (261 sipariş, 32.600€), 23 stok (5204 hareket), 24 e-ticaret (46 sipariş), 29
  teklif→sipariş (%91,7), 26 satınalma alımları, 28 segmentasyon, 30 stok+satış, 31
  tedarikçi puanı. Yapısı doğru ama bu kopyada verisi olmayanlar: 21 crm, 27 kampanya.
  Panolara ait konsol hatası **sıfır** (tek uyarı `cs_advanced_search`'ten, başka bir
  kulvar, kendi yedek yoluna düşüyor).
- Gözden geçirmeden çıkan üç düzeltme yapıldı ve kuruldu:
  - grafikler kendi tablolarının üstüne çiziliyordu (13 panonun 11'i) + sütun
    genişlikleri,
  - **`42f7961`** — rehber/sıralama listeleri dönem filtresinden çıkarıldı (hr "Çalışan
    Rehberi", crm "Top Opportunities", loyalty "Top Members", segmentation "Top
    Customers"); "Son ..." akışları ve vendor_scorecard filtrede KALDI; ürün listesi
    `name` → `display_name`,
  - **`1dd7383`** — o `display_name`'in sığacağı yer: A sütunu 260 → 400 px.
- Kapı yeşil (WSL'de 24 hook, exit 0), `tools/` içindeki dört denetim temiz (132 model/
  alan çifti). Kurulum kanıtı: `t20_132507_22045`, 6 test, 0 failed, 0 error.

**erp.badkamertien.nl — "e-tabloya ekle düğmesi çıkmıyor" (2026-12-09, KAPANDI):**

Şikâyet klon20 için değil erp içindi. `spreadsheet_oca` orada zaten KURULUYDU; sebep
eksik modül değil, şablon kopyası tuzağıydı: düğmemiz `web.ListView.Buttons`'ı extension
ile genişletiyor, `account` ise onun primary KOPYASINI çıkarıyor
(`FileuploadListView.Buttons` → `AccountMoveListView.Buttons` = her `account.move`
listesi) ve `templates.js` kopyayı, ebeveynin KOPYANIN kendi asset bloğundaki hâliyle
çözüyor. Modül sırası bizimkini sona koyduğu için kopyalara hiç ulaşmıyordu. Aynı tuzak:
crm, hr_expense, loyalty, project, sale_management, web_tour (liste); hr_holidays,
project (grafik). Düzeltme `490276c`: üç `*_controller.xml` manifest'te `("prepend", …)`
ile paketin ilk bloğuna alındı. Alan kılavuzu + matris düzeltildi (`~/.claude`
`45955e1`) — oradaki kayıt "JS DOM injection tercih edilir" diyordu.

Canlıya indirildi (2026-12-09, `ops/odoo20/safe_update_module.sh`, host'ta ayrık
koşturuldu): dört modül `spreadsheet_oca` 1.0.3→1.0.6, `spreadsheet_dashboard_oca`
1.0.1→1.0.3, `spreadsheet_help_oca` 1.0.4→1.0.6, `spreadsheet_pdf_report_oca`
1.0.2→1.0.3, `--i18n-overwrite` ile. Yedekler `/root/odoo20/runs/...-20261209-1050.dump`
(163M) ve `...-folders-...tar.gz`. Sonuç: 0 ERROR/CRITICAL, konteyner healthy, Facturen
listesinde düğme ekranda ("Toevoegen aan spreadsheet"). Canlı pakette sıra artık: bizim
extension 8.566.749 → taban şablon 8.992.033 → account'ın kopyaları 9.84M (önce bizimki
11.320.252'ydi).

- **erp'nin container adı/DB'si `ops/bv.sh`'nin varsayılanlarında ESKİ**: gerçek
  değerler `odoo-dvagpdjfj71ml61txpazitmi` ve `erp_badkamertien_o20_db`. Coolify servisi
  yeniden OLUŞTURULDUĞUNDA yeni uuid alıyor; domain→konteyner eşlemesini Traefik
  etiketinden çıkar. **Çözüldü 2026-12-09:** `ops/bv.sh`'deki üç eskimiş değer
  düzeltildi (`CONTAINER`, `DB` ve `BV_CHOWN` 999:999 → 101:101) ve `odoo` / `shell` /
  `deploy` artık olmayan konteyneri ve yanlış veritabanını işlemin kendi ssh oturumunda
  reddediyor (cs-odoo-modules `96057ac1f`, push edilmedi).
- `spreadsheet_help_oca`'nın rehber iş kitabı JSON'ları `noupdate="1"` kaydın altında,
  bu yüzden `-u` onları erp'de GÜNCELLEMEDİ; içerik değişikliği için migration gerek.
  **Çözüldü 2026-12-09:** `migrations/20.0.1.0.7/post-migrate.py` yazıldı ve erp'ye
  uygulandı — aşağıdaki bölüm.
- Yan gözlem (başka kulvar): `cs_ai`'nin "Create via AI" düğmesi de aynı şablonu
  extension ile genişletiyor ve pakette kopyalardan SONRA duruyor — ama ekranda
  görünüyor, çünkü çalışma anında kendi kaydını yapıyor. Bozuk değil; `prepend` o
  runtime makinesini gereksiz kılardı.
- Yerel test düzeneğinde (`:8169`) addons yolunda `/mnt/ss` YOK (kurulum komutunda var,
  sunucuda yok) — çatalın modülleri yerelde tarayıcıda hiç açılamıyor.
  `tools/port20/docker-compose.yml`'de gerçek bir eksik, cs-odoo-modules'ün işi.

**erp.badkamertien.nl — rehber iş kitapları migration'ı (2026-12-09, KAPANDI):**

`data/help_spreadsheets.xml` `noupdate="1"`, yani `-u` bir rehberin
`spreadsheet_binary_data`'sını asla yeniden yazmıyor: mevcut veritabanı kurulduğu iş
kitabını sonsuza kadar tutuyor. Bu bilinçli — rehberler kullanıcının değiştirebileceği
sıradan `spreadsheet.spreadsheet` kayıtları — ama 20.0.1.0.6'nın dört iş kitabını 19.5.1
veri sürümüne taşıması böylece sadece temiz kurulumlara ulaşmıştı. Ölçüm (2026-12-09,
erp): `guide_forecast` ve `guide_period` hâlâ saas~19.4.1.0.2'nin 19.3.10 iş kitabı, bit
bit aynı.

`migrations/20.0.1.0.7/post-migrate.py` bir rehberi iki koşul birlikte sağlanınca
dosyadan yeniden yüklüyor: (1) `spreadsheet.oca.revision` satırı yok, (2) saklanan iş
kitabının parmak izi bu modülün oraya koyduğu bilinen bir durum. Başka her şey birinin
kendi iş kitabı ve korunuyor — tekrar çalıştırmanın hiçbir şeyi değiştirmemesinin sebebi
de bu.

**Parmak izinin tek başına yeterli olması bariz değil.** Editör, kullanıcı e-tablodan
ÇIKARKEN iş kitabının TAMAMINI `spreadsheet_raw` üzerinden kaydediyor
(`spreadsheet_renderer.esm.js`, `useSetupAction({beforeLeave})`) ve
`spreadsheet.abstract.write()` bunu yaparken revizyon satırlarını siliyor — yani
düzenlenmiş bir rehberin de revizyonu olmuyor. Olmayan şey aynı parmak izi: `revisionId`
saklanan JSON'un parçası ve her düzenleme onu `START_REVISION`'dan kaydırıyor. Field
manual: "A spreadsheet with ZERO revision rows was not necessarily left alone"
(~/.claude).

erp'nin `guide_core` ve `guide_features`'ı tam bu yüzden revizyonsuz biçimde kendi
kendine 19.5.1'e geçmişti: gözden geçirme sırasında biri onları açtı, tarayıcı dosyanın
atladığı adımı koştu, sayfadan çıkmak sonucu kaydetti.

**Yan bulgu:** dört rehber, depodaki `chartOdooMenusReferences` taşıyan son iş
kitaplarıydı; Odoo'nun `"19.1.1"` adımı bu anahtarı `odooLinkReferences` yapıyor ama
daha yeni bir veri sürümü bildiren dosya o adımı atlıyor. On üç pano adımdan geçtiği
için temizdi. İkisi de boş olduğundan davranış değişmiyordu, ama
`addons/spreadsheet/utils/validate_data.py` eski adı okuyor. Dosyalarda düzeltildi.

**Kanıt:** Coolify host'unda tek kullanımlık veritabanında 43 test, 0 başarısız, 0 hata
(`ops/odoo20/module_tests/run_module_tests.sh`), yedisi yeni. Kapı WSL'de exit 0. erp'de
`safe_update_module.sh` ile 20.0.1.0.6 → 20.0.1.0.7, odoo-bin exit 0, konteyner healthy,
`/` ve `/web/login` 200. Migration üç rehberi yeniden yükledi (`guide_features` zaten
dosyayla aynıydı, atlandı) ve veritabanından geri okundu: dördü de
`MATCHES_SHIPPED_FILE`, `dataver=19.5.1`, `linkkey=odooLinkReferences`,
`revisionId=START_REVISION`, 0 revizyon, hücrelerin hepsi düz dize. Yedekler:
`/root/odoo20/runs/erp_badkamertien_o20_db-before-spreadsheet_help_oca-20261209-1303.dump`
(162M) ve eşlenik `…-folders-….tar.gz`. Commit `915c0c9`, `origin/20.0`'a push edildi.

**Sunucu tarafı hücre okuyucuları — hepsi tek okuyucuya bağlandı (2026-12-10,
KAPANDI):**

Depoda `sheet["cells"]` indeksleyen beş yer vardı ve hepsi bir kullanıcı e-tabloyu ilk
kez açtığı anda yanlış cevap vermeye başlıyordu: editör düz bir hücreyi ÇIPLAK DİZE
olarak saklıyor, benzer formül / ardışık sayı dizilerini de dizinin kendi anahtarı
altında offset nesnelerine (`{"N": "+1"}`, `{"S": [...]}`, `{"R": "+R1"}`) sıkıştırıyor.
Beşi de artık `spreadsheet_oca/tools/cell_data.py` üzerinden okuyor — kütüphanenin
`Unsquisher`'ının gerçek Python portu. Dördü bu turda (`9f353bd`'de kpi_alert,
`00693ff`'te kalan dördü), ve her biri BAŞKA türlü bozuktu:

- `spreadsheet_api_oca` `/api/spreadsheet/<id>/cells`: `c.get("content", "")` çıplak
  dize üzerinde `AttributeError`, yani uç nokta kaydedilmiş her iş kitabında **500**
  veriyordu. Yıllarca görünmemesinin sebebi: o uç noktanın 200 dönen tek bir testi
  yoktu, tek `/cells` testi 403 iddia ediyor. **Canlıda erişilebilir değildi** — modül
  erp'de `uninstalled`, klon20'de `ir_module_module`'de bile yok (2026-12-10 ölçümü).
- `spreadsheet_public_share_oca`: kendi çözücüsü sayı dizilerini kuruyordu ama dize
  offsetlerini kurmuyordu, yani sıkıştırılmış bir `=_t("...")` başlık dizisi PUBLIC
  sayfada em dash olarak çiziliyordu. Eski kod git'ten alınıp koşturularak kanıtlandı:
  `D2` → `{'display': '', 'computed': True}`, oysa etiket "South". Gösterim politikası
  aynı (sayfanın motoru yok, formül asla basılmaz); `resolve_cells` artık 26×100
  önizleme penceresinin köşesinde duruyor, bütün sayfayı açmıyor.
- `spreadsheet_portal_dashboard_oca`: dizinin tabanını kendi tamsayı regex'iyle
  sınıflıyordu ve o regex `"5.0"`'ı reddediyor — kütüphane ise onu sıkıştırıyor —
  dolayısıyla sonraki offsetleri düşürüp istemcinin hesaplayabileceği hücreleri boş
  bırakıyordu. Sıkıştırılmış kodlama hâlâ istemciye gidiyor (orada gerçek kütüphane
  koşuyor, sunucudan iyi açar); okuyucudan gelen şey yalnız maskeleme kararı.
- `tools/check_figure_overlap.py`: offset nesnesi `{}` diye okununca hücre BOŞ
  sayılıyor, `"B2:B9"` de harf+rakam ayrıştırmasıyla `BB29`'a gidiyordu — yani kapı,
  hücreleri gerçekten gizlenmiş bir iş kitabında yeşile dönebiliyordu. Sevk edilen 17 iş
  kitabının hepsi bugün düz dize (**ölçüldü**, varsayılmadı), yani bu mevcut bir yalan
  değil gelecekteki bir körlük. Betik artık kuramadığı sayfaları da bildiriyor.

**Bir ders iki kez ödendi:** diziyi offset'in kurulabilirliğine değil **TABANINA** göre
sınıflandır. Tersini yapınca okuyucunun reddettiği her offset düşüyor; portal'ın
çivilenmiş `test_sanitizer_squished_offsets` testi bunu `KeyError: B2` ile yakaladı,
çünkü fikstürdeki `"+1R"` squisher'ın yazdığı bir biçim değil. Tabanı formül olan böyle
bir hücre `"="` kalmalı, yoksa panodan görünmez olur. Kendi testi var.

**Kanıt:** Coolify host'unda tek kullanımlık veritabanında **172 test, 0 başarısız, 0
hata** (`/root/odoo20/runs/module-tests-wP1s/tests.log`, `odoo-bin exit 0`); on yeni
testin adı da logda birer kez doğrulandı. Kapı WSL'de yeşil. **Deploy edilmedi ve
gerekmiyor:** üç modül de hiçbir yerde kurulu değil, `spreadsheet_oca` canlıda
20.0.1.0.6 (depoda .7, yalnız bir dosya kazandı). Küresel kılavuz kaydı: `~/.claude`
`71420db`. Commit `00693ff`, `origin/20.0`'a push edildi.

**Open owner decisions (ikisi de soruldu, ikisi de cevapsız):**

- `loyalty` uygulaması klon20'ye kurulsun mu? Kurulu olmadığı için
  `spreadsheet_loyalty_dashboard_oca` oraya hiç kurulmadı ve tarayıcıda görülemedi.
  Üretim kopyasına yeni uygulama kurmak sahibin kararı.
- `spreadsheet_oca` klon20'ye kurulsun mu? **"Fatura modülünde e-tabloya aktar çıkmıyor"
  şikâyetinin sebebi bu**: Odoo 20 Community'de çekirdekte böyle bir düğme YOK, liste/
  pivot/grafik görünümlerine o düğmeyi ekleyen tek şey `spreadsheet_oca`'nın controller
  yamaları ve o modül klon20'de kurulu değil. Eksik olan bizim panolarımız değil.

**Fikir, sahibin kararına bırakıldı (yapılmadı):**

- Pano 30'un "Stoktaki Ürünler" listesi `name asc` sıralı, yani alfabetik ilk on ürünü
  gösteriyor — bu veride hepsi fiyatsız/satışsız BOM parçası, dolayısıyla "Satıldı" ve
  "Fiyat" sütunları on satır boyunca 0,00. Veri doğru (1862 stoklu üründen 111'inin
  fiyatı var), ama "stok ve satış" panosunda öğretici değil. `list_price desc` anlamlı
  olurdu; `qty_available` ve `sales_count` ile SIRALANAMAZ (ikisi de store=False,
  domain'de çalışır çünkü `search=` var, `order by`'da patlar — `display_name` ile aynı
  tuzak).
- Pano 28'in listesi "Top Customers" diyor ama `create_date desc` sıralı; pano 25'in
  (OCA'nın kendi iş kitabı) "En İyi Siparişler" tablosunda sütun başlıkları sıkışık.
  İkisine de dokunulmadı.

**Traps met this session:**

- `display_name` ayırt edici parçayı SONA koyuyor:
  `[BOM-754DB] ALMERE ALT TABLA / 180x379 Donkerbruin`. 260 px'lik sütunda sekiz
  varyantın sekizi de tam o renkte kesiliyordu — yani `name` → `display_name`
  değişikliği sütun genişliği olmadan yarımdır. Tarayıcıda ızgaranın kendi fontuyla
  ölçtüm: 315–394 px gerekiyordu. Figürler `col 0` + piksel `offset` ile çapalı, bu
  yüzden sütun genişletmek figürleri KAYDIRMAZ (içerik 710 px'de kalıyor, grafiğin
  açıklığının içinde).
- Modüller arası `tests.common` import'u: pano modüllerini klona gönderdim ama
  sözleşmeyi taşıyan `spreadsheet_dashboard_oca`'yı göndermedim, ve her test koşusu
  registry yüklenirken `ModuleNotFoundError` ile düştü — tek bir assertion koşmadan.
  klon20'de **dört** modül geriydi, tracebacke adı geçen bir tanesi değil. İkisi de
  yapıldı: beş modül depoyla eşitlendi, on içe aktarıcının hepsi artık sebebi yazan bir
  skip'e düşüyor (`8ec2366`). Field manual: ~/.claude `465b6a5`. **Klona modül
  gönderirken: içe aktardıkları modülü de gönder.**
- Bir figür piksel, hücre satır koordinatında: grafik kendi tablosunun üstüne
  çizilebiliyor ve hiçbir test görmüyor. Field manual: "A spreadsheet dashboard's chart
  is drawn ON TOP of its own table" (~/.claude `bee628a`). Denetim
  `tools/check_figure_overlap.py`, kapıda.
- `validate_data.odoo_chart()` 19.3+ iş kitabında üst düzey Odoo grafiğini hiç görmüyor
  (matrix, ~/.claude `2e6597a`); `tools/check_against_core.py` bu yüzden kendi
  yürütücülerimizi de birleştiriyor.
- Kapı Windows'ta asla yeşile dönmez; WSL'de koşulacak:
  `PATH=/root/.venvs/pre-commit/bin:$PATH pre-commit run --all-files`.

**Don't touch:**

- `E:/cs-odoo-modules` çalışma ağacında başka bir oturumun `cs_advanced_search`
  değişiklikleri duruyor ve dalda yayınlanmamış handoff commit'leri var — o depoya
  `git add -A` yapma, commit'leri yol belirterek al, push etme.
- klon20 canlı değil ama tek kopya: `ops/odoo20/klon_push.sh` host kilidi kullanıyor,
  paralel push yapma.

**Where things are:**

- Kod: `E:/odoo-modules/spreadsheet`, dal `20.0`.
- Plan: `E:/cs-odoo-modules/plans/cross-cutting/odoo-20/plan.md`, T2.14.16.
- Klona gönderim:
  `cd /e/cs-odoo-modules && KLON_PUSH_REPO=/e/odoo-modules/spreadsheet bash ops/odoo20/klon_push.sh <modül>`.
- Yerel kurulum kanıtı:
  `cd /e/cs-odoo-modules && TEST_TAGS=/<modül> bash tools/port20/test_install.sh <modül>`.
- Denetimler: `tools/check_workbooks.py`, `tools/check_figure_overlap.py`,
  `tools/check_against_core.py` (kapıda) ve `tools/check_functions.mjs`,
  `tools/migrate_workbooks.mjs` (elle, çekirdek sabiti taşındığında).
- Çekirdek karşılaştırması:
  `docs/reviews/2026-12-07-odoo20-core-bump-c6306830-dd797414.md`.

**Bridges touched:** yok — bu iş planın Faz 2 spreadsheet bloğunun içinde kaldı,
`plans/KOPRULER.md` satırlarına dokunulmadı.
