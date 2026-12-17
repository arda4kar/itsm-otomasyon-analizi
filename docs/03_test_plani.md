# Test Planı

## 1. Amaç

Analiz akışının doğru, tekrar üretilebilir ve iş gereksinimlerini (bkz. `01_is_gereksinimleri.md`)
karşılar durumda olduğunu doğrulamak.

## 2. Test seviyeleri

| Seviye | Ne test edilir | Nasıl |
|---|---|---|
| Birim | SQL sorgu ayrıştırma, puanlama formülü, veri üretimi | `tests/` altındaki otomatik testler |
| Entegrasyon | CSV → SQLite → analiz → çıktı dosyaları | Uçtan uca akış testi |
| Kabul (UAT) | İş kullanıcısının senaryoları | Aşağıdaki manuel senaryolar |

## 3. Otomatik test senaryoları

| ID | Senaryo | Beklenen sonuç | Gereksinim |
|---|---|---|---|
| TC-01 | Veri üretici aynı tohumla iki kez çalıştırılır | Birebir aynı veri | NFR-02 |
| TC-02 | Üretilen veride zorunlu alanlar ve geçerli öncelik değerleri | Eksik/geçersiz değer yok | FR-01 |
| TC-03 | Kapanış zamanı açılıştan önce olamaz | Tüm kayıtlarda kapanış ≥ açılış | FR-01 |
| TC-04 | SQL dosyasındaki tüm sorgular ayrıştırılır ve hatasız çalışır | Her sorgu sonuç döndürür | FR-02 |
| TC-05 | Genel KPI'daki kayıt sayısı veri satır sayısına eşit | Eşit | FR-02 |
| TC-06 | Otomasyon puanı 0-100 aralığında | Tüm kategoriler aralıkta | FR-05 |
| TC-07 | Kapsama oranı 0 olan kategoride tasarruf 0 | 0 | FR-05 |
| TC-08 | Model doğruluğu manuel ilk atamadan yüksek ve ≥ %90 | Sağlanır | FR-04, US-02 |
| TC-09 | Uçtan uca akış Excel, dashboard ve özet dosyalarını üretir | Dosyalar mevcut, boş değil | FR-06, FR-07 |
| TC-10 | Excel'de tasarruf hücreleri formül içerir | `=` ile başlayan formüller | FR-06, US-03 |
| TC-11 | LLM çıktı şeması tüm alanları zorunlu tutar ve ek alanı reddeder | `required` tam, `additionalProperties: false` | NFR-04 |

## 4. Kullanıcı kabul testi (UAT) senaryoları

| ID | Kullanıcı | Adımlar | Kabul kriteri |
|---|---|---|---|
| UAT-01 | BT Müdürü | Dashboard'u aç, yol haritası tablosunu incele | Kategoriler puana göre sıralı, öncelik ve tasarruf görünür |
| UAT-02 | Controlling | Excel → "Otomasyon Fırsatları" → bir kapsama oranını değiştir | Toplam tasarruf ve FTE anında güncellenir |
| UAT-03 | L1 Takım Lideri | "Yanlış Yönlendirme" sayfasını incele | Doğru/yanlış yönlendirme gecikme farkı açıkça görülür |
| UAT-04 | Uzman ekip | "Model Performansı" sayfasında kendi kategorisini kontrol et | Kesinlik/duyarlılık değerleri anlaşılır |

## 5. Çalıştırma

```bash
python -m unittest discover -s tests -v
```

## 6. Çıkış kriteri

Tüm otomatik testler başarılı, UAT senaryolarında kritik hata yok.
