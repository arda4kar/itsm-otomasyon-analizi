"""Otomasyon fırsatı puanlama modeli.

Her kategori 4 kritere göre 0-100 arası puanlanır:
  1. Hacim        (ne kadar sık tekrarlanıyor?)                              ağırlık 0.30
  2. Toplam efor  (ekibin ne kadar zamanını yiyor? = otomasyonun değeri)     ağırlık 0.20
  3. Standartlık  (efor ne kadar tutarlı? düşük değişkenlik = kural tabanlı, betiklenebilir iş)  0.25
  4. Basitlik     (kayıt başı efor düşük ve el değiştirme az mı?)            ağırlık 0.25

Not: Takvim çözüm süresi yerine efor (dokunma süresi) kullanılır; çünkü takvim süresi
kuyrukta bekleme ve onay sürelerini de içerir, işin kendisinin standart olup olmadığını göstermez.

Tahmini tasarruf = toplam efor x otomasyon kapsama oranı (iş varsayımı, aşağıda;
Excel raporunda hücreden değiştirilebilir).
"""
from __future__ import annotations

import pandas as pd

WEIGHTS = {"hacim": 0.30, "efor": 0.20, "standartlik": 0.25, "basitlik": 0.25}

# Varsayım: otomasyonun kategorideki işlerin yüzde kaçını insansız çözebileceği
# ve önerilen çözüm. Sektör uygulamalarına dayalı muhafazakâr tahminlerdir.
SOLUTIONS = {
    "Şifre Sıfırlama & Hesap Kilidi": (0.80, "Self-servis şifre sıfırlama (SSPR) + MFA; chatbot ile kilit açma"),
    "Yetki & Erişim Talebi": (0.55, "Onay akışlı erişim talep formu; rol şablonları ile otomatik yetki atama"),
    "Yazılım Kurulum Talebi": (0.65, "Self-servis yazılım kataloğu (Intune/SCCM) ile onaylı otomatik kurulum"),
    "E-posta & Outlook": (0.30, "AI asistanlı bilgi bankası önerileri + profil onarım betiği"),
    "VPN & Ağ Bağlantısı": (0.30, "Tanı betiği + sertifika yenileme otomasyonu, AI ile çözüm adımı önerisi"),
    "Yazıcı Sorunu": (0.25, "Uzaktan kuyruk temizleme betiği; toner seviyesine göre otomatik sipariş"),
    "SAP İşlem Hatası": (0.15, "AI ile hata mesajından bilgi bankası makalesi önerisi (yarı otomasyon)"),
    "Donanım Arızası": (0.05, "Otomasyon uygun değil; stok/garanti takibi dijitalleştirilebilir"),
    "Üretim Terminali / MES": (0.10, "Uzaktan izleme + otomatik alarm; kritik olduğu için insan kontrolü şart"),
}

DEFAULT_SOLUTION = (0.10, "Değerlendirilmeli")
WORK_HOURS_PER_FTE_YEAR = 1650


def _minmax(s: pd.Series) -> pd.Series:
    rng = s.max() - s.min()
    return (s - s.min()) / rng if rng else s * 0 + 1.0


def score(df: pd.DataFrame, months_covered: float) -> pd.DataFrame:
    g = df.groupby("kategori")
    t = pd.DataFrame({
        "kayit_sayisi": g.size(),
        "toplam_efor_saat": g["efor_dk"].sum() / 60,
        "ort_efor_dk": g["efor_dk"].mean(),
        "efor_cv": g["efor_dk"].std() / g["efor_dk"].mean(),
        "yeniden_atama_orani": g["yeniden_atama_sayisi"].apply(lambda x: (x > 0).mean()),
    })
    t["hacim_puan"] = _minmax(t["kayit_sayisi"])
    t["efor_puan"] = _minmax(t["toplam_efor_saat"])
    t["standartlik_puan"] = 1 - _minmax(t["efor_cv"])
    t["basitlik_puan"] = 0.7 * (1 - _minmax(t["ort_efor_dk"])) + 0.3 * (1 - _minmax(t["yeniden_atama_orani"]))
    t["otomasyon_puani"] = 100 * (
        WEIGHTS["hacim"] * t["hacim_puan"] + WEIGHTS["efor"] * t["efor_puan"]
        + WEIGHTS["standartlik"] * t["standartlik_puan"] + WEIGHTS["basitlik"] * t["basitlik_puan"])

    t["kapsama_orani"] = [SOLUTIONS.get(c, DEFAULT_SOLUTION)[0] for c in t.index]
    t["onerilen_cozum"] = [SOLUTIONS.get(c, DEFAULT_SOLUTION)[1] for c in t.index]
    annual = 12 / months_covered
    t["yillik_tasarruf_saat"] = t["toplam_efor_saat"] * t["kapsama_orani"] * annual
    t["yillik_tasarruf_fte"] = t["yillik_tasarruf_saat"] / WORK_HOURS_PER_FTE_YEAR

    def oncelik(r):
        if r.otomasyon_puani >= 50 and r.kapsama_orani >= 0.5:
            return "1 - Hızlı kazanım"
        if r.otomasyon_puani >= 40:
            return "2 - Planla"
        return "3 - İzle"

    t["oncelik"] = t.apply(oncelik, axis=1)
    return t.sort_values("otomasyon_puani", ascending=False).round(
        {"toplam_efor_saat": 1, "ort_efor_dk": 1, "efor_cv": 2, "yeniden_atama_orani": 3, "hacim_puan": 3,
         "efor_puan": 3, "standartlik_puan": 3, "basitlik_puan": 3, "otomasyon_puani": 1,
         "yillik_tasarruf_saat": 1, "yillik_tasarruf_fte": 3})
