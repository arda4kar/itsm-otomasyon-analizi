# ITSM Süreç Analizi ve Yapay Zekâ ile Otomasyon Fırsatı Tespiti

Bir üretim tesisinin BT service desk sürecini **veriyle analiz eden**, darboğazları bulan, olay kayıtlarını
**makine öğrenmesi ve Claude (LLM) ile sınıflandıran** ve hangi işlerin önce otomatikleştirilmesi gerektiğini
**puanlayarak yol haritası çıkaran** uçtan uca bir iş analizi projesi.

> Proje, OYAK Horse (Renault tesisi) BT stajımda ITSM ve SAP olay kayıtları üzerinde yaptığım analizden
> esinlenmiştir. Şirket verisi gizli olduğundan, gözlemlediğim iş akışı yapısını (kategoriler, atama grupları,
> SLA'lar, yanlış yönlendirme ve yeniden açılma davranışı) taklit eden **sentetik bir veri seti** kullanılmıştır.

![Otomasyon puanı](outputs/grafik_otomasyon_puani.png)

> **Hızlı bakış:** Yönetim panosunu görmek için [`outputs/dashboard.html`](outputs/dashboard.html) dosyasını indirip
> tarayıcıda açın; tüm tablo ve formüller [`outputs/ITSM_Otomasyon_Analizi.xlsx`](outputs/ITSM_Otomasyon_Analizi.xlsx) içinde.

## Sonuçlar (6.500 kayıt, ~11 ay)

| Bulgu | Değer |
|---|---|
| İlk atamada yanlış ekibe giden kayıt oranı | **%16** |
| Yanlış yönlendirilen kaydın ek gecikmesi | **+6,1 saat** |
| Manuel ilk atama doğruluğu → ML modeli doğruluğu | **%85,2 → %95,8** |
| SLA ihlal oranı | %21,8 |
| Şifre taleplerinin Pazartesi'ye düşen payı | %36 (beklenen ~%20) |
| Otomasyonla serbest kalabilecek yıllık efor | **~1.085 saat (~0,66 FTE)** |
| Hızlı kazanımlar | Yetki & erişim talepleri, şifre sıfırlama, yazılım kurulumu |

## İlandaki iş tanımıyla eşleşme

| Yapılan iş | Proje çıktısı |
|---|---|
| İş ihtiyaçlarını analiz edip dokümante etmek | [`docs/01_is_gereksinimleri.md`](docs/01_is_gereksinimleri.md): problem tanımı, KPI'lar, paydaş analizi, FR/NFR, kullanıcı hikâyeleri, kabul kriterleri, riskler |
| Süreçleri modelleyip iyileştirme önermek | [`docs/02_surec_modeli.md`](docs/02_surec_modeli.md): As-Is / To-Be akışları, veriyle kanıtlanmış darboğazlar, fazlı yol haritası |
| Yapay zekâ ve otomasyon fırsatlarını keşfetmek | `src/automation.py` (şeffaf puanlama modeli), `src/classifier.py` (ML), `src/llm_triage.py` (Claude API) |
| Geliştirme ve test süreçlerine destek | [`docs/03_test_plani.md`](docs/03_test_plani.md) (birim, entegrasyon, UAT senaryoları), `tests/` (9 otomatik test) |
| Excel / SQL / Python / Power BI | `sql/analiz_sorgulari.sql`, formüllü Excel raporu, HTML dashboard |

## Mimari

```
data/tickets.csv ──► SQLite ──► SQL süreç analizleri ─┐
                                                       ├─► outputs/ITSM_Otomasyon_Analizi.xlsx  (formüllü, varsayımlar değiştirilebilir)
           ML sınıflandırıcı (TF-IDF + LinearSVC) ─────┤─► outputs/dashboard.html               (yönetim özeti)
           Otomasyon puanlama modeli ──────────────────┘─► outputs/ozet.json
           Claude triage (opsiyonel) ──────────────────► outputs/llm_triage_ornekleri.csv
```

### Otomasyon puanlama yöntemi

Her kategori dört kritere göre 0-100 puanlanır:

| Kriter | Ağırlık | Neden |
|---|---|---|
| Hacim | 0,30 | Sık tekrarlanan iş, otomasyonun geri dönüşünü artırır |
| Toplam efor | 0,20 | Ekibin zamanını en çok alan iş = en büyük değer |
| Standartlık (efor değişkenliği düşük) | 0,25 | Tutarlı efor = kural tabanlı, betiklenebilir iş |
| Basitlik (kayıt başı efor düşük, el değiştirme az) | 0,25 | Karmaşık işleri otomatikleştirmek riskli ve pahalıdır |

Takvim çözüm süresi yerine **efor** kullanılır; takvim süresi kuyruk ve onay beklemesini de içerdiği için işin
kendisinin standart olup olmadığını göstermez. Tasarruf = toplam efor × kapsama oranı (varsayım, Excel'den değiştirilebilir).

### Claude ile triage (opsiyonel)

`src/llm_triage.py` her kayıt için JSON şemasıyla sınırlandırılmış çıktı üretir: kategori, öncelik (P1-P4),
otomasyona uygunluk, gerekçe ve kullanıcıya ilk yanıt taslağı. Klasik model *nereye gideceğini* söyler; LLM bunun yanında
*kullanıcıya ne söyleneceğini* ve *otomasyonla çözülüp çözülemeyeceğini* de değerlendirir.

## Çalıştırma

```bash
pip install -r requirements.txt
python data/generate_tickets.py        # sentetik veri (tekrar üretilebilir, seed=42)
python -m src.pipeline                 # analiz + Excel + dashboard
python -m unittest discover -s tests   # testler

# Opsiyonel: Claude triage
pip install anthropic
ant auth login                         # veya ANTHROPIC_API_KEY ortam değişkeni
python -m src.llm_triage --n 20
```

## Klasör yapısı

```
data/       sentetik veri üretici ve veri seti
sql/        süreç analizi SQL sorguları
src/        pipeline, ML sınıflandırıcı, otomasyon puanlama, raporlama, Claude triage
docs/       iş gereksinimleri, süreç modeli, test planı
tests/      otomatik testler
outputs/    Excel raporu, dashboard, grafikler
```

## Kısıtlar ve sonraki adımlar

- Veri sentetiktir; yöntem gerçek ITSM dışa aktarımına (ServiceNow, Jira SM vb.) doğrudan uygulanabilir.
- Kapsama oranları varsayımdır; pilot uygulama sonrası gerçek verilerle güncellenmelidir.
- Sonraki adım: düşük güvenli tahminleri insana yönlendiren (human-in-the-loop) bir eşik ile modelin ITSM aracına entegrasyonu.

---
**Arda Akar** · Endüstri Mühendisliği, Dokuz Eylül Üniversitesi
