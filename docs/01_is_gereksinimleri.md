# İş Gereksinimleri Dokümanı (BRD)

**Proje:** ITSM Olay Kaydı Analizi ve Otomasyon Fırsatı Değerlendirmesi
**Hazırlayan:** Arda Akar · **Sürüm:** 1.0 · **Tarih:** Aralık 2026

---

## 1. Problem tanımı

Üretim tesisinin BT service desk ekibi yılda ~7.000 olay kaydı işliyor. Yapılan ön görüşmeler ve kayıt
incelemesinde şu sorunlar tespit edildi:

| # | Gözlenen sorun | İş etkisi |
|---|---|---|
| P1 | Kayıtların ~%16'sı ilk atamada yanlış ekibe yönlendiriliyor | Kayıt başına ortalama +6 saat gecikme, SLA ihlali artışı |
| P2 | Şifre sıfırlama gibi tekrarlayan basit işler L1 ekibinin zamanının önemli kısmını alıyor | Uzmanlık gerektiren işlere kapasite kalmıyor |
| P3 | Pazartesi sabahları şifre talepleri yığılıyor | Kuyruk uzuyor, üretim vardiyası başlangıcında kullanıcılar bekliyor |
| P4 | Hangi işin otomasyona uygun olduğuna dair veriye dayalı bir önceliklendirme yok | Otomasyon yatırımları sezgiyle seçiliyor |

## 2. Amaç ve başarı ölçütleri

| Amaç | KPI | Mevcut | Hedef |
|---|---|---|---|
| Doğru ilk yönlendirme | Doğru kategori oranı | %85 | ≥ %95 |
| SLA uyumu | SLA ihlal oranı | %22 | ≤ %15 |
| L1 efor tasarrufu | Yıllık serbest kalan efor | 0 | ≥ 1.000 saat |
| Önceliklendirme | Puanlanmış otomasyon yol haritası | Yok | Tüm kategoriler puanlı |

## 3. Paydaşlar

| Paydaş | İlgi alanı | Beklenti |
|---|---|---|
| BT Müdürü | Kaynak verimliliği, yatırım önceliği | Tasarruf ve yol haritası |
| Service Desk L1 | Günlük iş yükü | Tekrarlayan işlerin azalması |
| Uzman ekipler (SAP, Ağ, MES) | Doğru kayıtların gelmesi | Yanlış yönlendirmenin bitmesi |
| Son kullanıcılar (üretim, ofis) | Hızlı çözüm | Self-servis, kısa bekleme |
| Yazılım ekibi | Uygulanabilir gereksinim | Net kabul kriterleri |

## 4. Kapsam

**Kapsam içi:** Olay kaydı verisinin analizi, süreç darboğazlarının tespiti, kategori tahmin modeli,
otomasyon puanlaması, raporlama (Excel + dashboard), AI destekli ön-değerlendirme (triage) prototipi.
**Kapsam dışı:** ITSM aracına canlı entegrasyon, self-servis portalının geliştirilmesi (bu çalışmanın çıktısıdır, sonraki faz).

## 5. Fonksiyonel gereksinimler

| ID | Gereksinim | Öncelik |
|---|---|---|
| FR-01 | Sistem olay kayıtlarını CSV'den okuyup ilişkisel bir veritabanına yüklemelidir | Must |
| FR-02 | Kategori bazında hacim, efor, çözüm süresi, SLA ihlali ve yeniden atama oranlarını hesaplamalıdır | Must |
| FR-03 | Yanlış yönlendirilen kayıtların gecikme etkisini ayrıca raporlamalıdır | Must |
| FR-04 | Kayıt açıklamasından kategori tahmin etmeli ve tahmin doğruluğunu manuel atamayla karşılaştırmalıdır | Must |
| FR-05 | Her kategori için şeffaf kriterlerle 0-100 otomasyon puanı ve yıllık tasarruf tahmini üretmelidir | Must |
| FR-06 | Tasarruf varsayımları (kapsama oranı, FTE saati) iş kullanıcısı tarafından Excel'den değiştirilebilmelidir | Should |
| FR-07 | Yönetime yönelik tek sayfalık dashboard üretmelidir | Should |
| FR-08 | LLM ile kategori, öncelik, otomasyon uygunluğu ve kullanıcıya ilk yanıt taslağı üretilebilmelidir | Could |

## 6. Fonksiyonel olmayan gereksinimler

| ID | Gereksinim |
|---|---|
| NFR-01 | Analiz tek komutla, 2 dakikanın altında çalışmalıdır |
| NFR-02 | Sonuçlar tekrar üretilebilir olmalıdır (sabit rastgelelik tohumu) |
| NFR-03 | Kişisel veri içermemelidir (kullanıcı adı, e-posta vb. tutulmaz) |
| NFR-04 | LLM çıktısı sabit JSON şemasına uymalı, sisteme doğrudan yazılabilir olmalıdır |

## 7. Kullanıcı hikâyeleri ve kabul kriterleri

**US-01 — BT Müdürü olarak**, hangi işi önce otomatikleştireceğimi veriyle görmek istiyorum ki yatırımı doğru yere yapayım.
- *Kabul:* Dashboard'da tüm kategoriler puana göre sıralı, öncelik etiketi (Hızlı kazanım / Planla / İzle) ve yıllık tasarruf saati görünür.

**US-02 — Service Desk L1 olarak**, kaydın hangi ekibe gideceğinin otomatik önerilmesini istiyorum ki yanlış atama yapmayayım.
- *Kabul:* Model test setinde doğruluk ≥ %95 ve manuel ilk atamadan yüksek.

**US-03 — Finans/Controlling olarak**, tasarruf hesabındaki varsayımları değiştirip sonucu görmek istiyorum.
- *Kabul:* Excel'de mavi varsayım hücresi değiştirildiğinde tasarruf ve FTE toplamı formülle yeniden hesaplanır.

## 8. Varsayımlar ve kısıtlar

- Gerçek kayıtlar gizlilik nedeniyle kullanılamadığından, gözlemlenen iş akışı yapısını taklit eden **sentetik veri** kullanılmıştır.
- Otomasyon kapsama oranları sektör uygulamalarına dayalı muhafazakâr varsayımlardır; pilot sonrası güncellenmelidir.
- FTE hesabında yıllık 1.650 net çalışma saati kabul edilmiştir.

## 9. Riskler

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| Model belirsiz açıklamalarda yanlış kategori önerir | Orta | Orta | Düşük güvenli tahminleri insana yönlendir (human-in-the-loop) |
| Self-servis şifre sıfırlama güvenlik açığı yaratır | Düşük | Yüksek | MFA zorunluluğu, denetim kaydı |
| MES/üretim kayıtlarında otomasyon hatası üretimi durdurur | Düşük | Çok yüksek | Bu kategori otomasyon dışı, yalnızca izleme |
