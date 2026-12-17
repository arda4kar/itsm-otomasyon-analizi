# Süreç Modeli: Mevcut Durum (As-Is) ve Hedef Durum (To-Be)

## 1. Mevcut durum (As-Is)

```mermaid
flowchart LR
    A([Kullanıcı sorunu yaşar]) --> B[E-posta / telefon / portal ile kayıt açar]
    B --> C[L1 açıklamayı okur, kategori ve ekip seçer]
    C --> D{Doğru ekip mi?}
    D -- Evet ~%84 --> E[Uzman ekip çözer]
    D -- Hayır ~%16 --> F[Kayıt geri gönderilir / yeniden atanır]
    F --> C
    E --> G{Çözüldü mü?}
    G -- Hayır ~%6 --> H[Kayıt yeniden açılır]
    H --> E
    G -- Evet --> I([Kapanış])
```

### Tespit edilen darboğazlar

| # | Darboğaz | Veriden kanıt | Kök neden |
|---|---|---|---|
| D1 | Manuel kategori seçimi | Kayıtların ~%16'sı yanlış yönlendiriliyor, her biri ~+6 saat gecikme | Belirsiz kullanıcı açıklamaları, L1'in uzmanlık alanı dışı konular |
| D2 | Tekrarlayan basit işler L1'de | Şifre/yetki/kurulum talepleri toplam hacmin ~%48'i | Self-servis kanal yok |
| D3 | Pazartesi sabahı kuyruk | Şifre taleplerinin ~%36'sı Pazartesi (beklenen ~%20), yoğunluk 08:00-12:00 arası | Hafta sonu şifre süresi dolması |
| D4 | Onay bekleyen erişim talepleri | Yetki taleplerinde takvim süresi efordan çok uzun | Onay e-postayla, takipsiz |

## 2. Hedef durum (To-Be)

```mermaid
flowchart LR
    A([Kullanıcı sorunu yaşar]) --> S{Self-servis ile çözülebilir mi?}
    S -- Şifre / kilit --> SS[Self-servis şifre sıfırlama + MFA]
    S -- Yazılım / erişim --> SK[Katalog formu + otomatik onay akışı]
    SS --> I([Kapanış])
    SK --> I
    S -- Diğer --> B[Portal üzerinden kayıt]
    B --> AI[AI triage: kategori + öncelik + ilk yanıt]
    AI --> K{Model güveni yüksek mi?}
    K -- Evet --> E[Doğrudan uzman ekibe atanır]
    K -- Hayır --> C[L1 kontrol eder ve atar]
    C --> E
    E --> I
```

### Beklenen iyileşmeler

| Metrik | As-Is | To-Be (hedef) |
|---|---|---|
| Doğru ilk yönlendirme | ~%85 | ≥ %95 |
| L1'e gelen tekrarlayan iş | ~%48 | ~%15 |
| Yıllık serbest kalan efor | — | ~1.000+ saat (~0,7 FTE) |
| Pazartesi sabahı kuyruk | Yüksek | Self-servis ile büyük ölçüde ortadan kalkar |

## 3. Uygulama yol haritası

| Faz | Süre | İçerik | Bağımlılık |
|---|---|---|---|
| 1 - Hızlı kazanım | 0-3 ay | Self-servis şifre sıfırlama, erişim talep formu + onay akışı | Kimlik yönetimi ekibi, MFA |
| 2 - Akıllı yönlendirme | 3-6 ay | Kategori modeli ITSM aracına entegre, düşük güvenli tahminler L1'e | Yazılım ekibi, API erişimi |
| 3 - AI asistan | 6-9 ay | LLM ile ilk yanıt taslağı ve bilgi bankası önerisi | Bilgi bankası içeriği, güvenlik onayı |
| 4 - Ölçüm | Sürekli | KPI takibi, kapsama varsayımlarının gerçek verilerle güncellenmesi | Dashboard |
