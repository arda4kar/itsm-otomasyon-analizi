"""Gerçekçi, SENTETİK bir BT olay kaydı (ITSM ticket) veri seti üretir.

Gerçek şirket verisi gizlilik nedeniyle paylaşılamayacağı için, staj sırasında
gözlemlenen iş akışı yapısını (kategoriler, öncelikler, atama grupları, SLA'lar,
yanlış yönlendirme ve yeniden açılma davranışları) taklit eden bir veri seti üretilir.

Çalıştırma:  python data/generate_tickets.py   ->  data/tickets.csv
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
N_TICKETS = 6500
START = datetime(2026, 1, 5)
END = datetime(2026, 11, 30)

DEPARTMENTS = ["Montaj", "Kalite", "Lojistik", "Satın Alma", "Finans", "İK", "Bakım", "Planlama", "Üretim"]
SAP_TX = ["MIGO", "VA01", "ME21N", "MM03", "CO11N", "MB52", "FB60", "IW31"]
PRINTERS = ["PRN-1F-01", "PRN-2F-03", "PRN-3F-02", "PRN-DEPO-01", "PRN-KALITE-02"]
APPS = ["AutoCAD", "Minitab", "Power BI Desktop", "Python", "Teams", "Adobe Reader", "7-Zip", "SAP GUI"]
HW = ["laptop", "monitör", "klavye", "docking station", "el terminali", "barkod okuyucu"]
LINES = ["Hat-1", "Hat-2", "Hat-3", "Boyahane", "Kaynak"]

# Kategori tanımları: ağırlık, efor (dk) ortalama/sapma, takvim çözüm süresi (saat), atama grubu,
# karıştırılmaya en açık olduğu kategoriler ve metin şablonları.
CATEGORIES = {
    "Şifre Sıfırlama & Hesap Kilidi": dict(
        w=0.22, effort=(9, 2.5), res=(1.5, 1.0), group="Service Desk L1", prio=[0.02, 0.18, 0.60, 0.20],
        confuse=["Yetki & Erişim Talebi", "E-posta & Outlook"],
        tpl=[
            "Windows şifremi unuttum, hesabım kilitlendi. {dept} biriminde çalışıyorum.",
            "SAP şifremi 3 kez yanlış girdim hesap kilitli, sıfırlanmasını rica ederim",
            "Şifremin süresi dolmuş giriş yapamıyorum acil yardım",
            "hesap kilitlendi açılması lazım, vardiya başlıyor",
            "Parola sıfırlama talebi - {dept} - kullanıcı sisteme giremiyor",
            "Outlook ve Windows şifresi uyuşmuyor, sürekli şifre soruyor kilitlendi",
        ]),
    "Yetki & Erişim Talebi": dict(
        w=0.16, effort=(18, 8), res=(20, 10), group="Kimlik & Erişim Yönetimi", prio=[0.0, 0.10, 0.55, 0.35],
        confuse=["Şifre Sıfırlama & Hesap Kilidi", "SAP İşlem Hatası"],
        tpl=[
            "{tx} işlemi için SAP yetkisi talep ediyorum, yöneticim onayladı",
            "{dept} ortak klasörüne erişim yetkisi verilmesini rica ederim",
            "Yeni başlayan personel için kullanıcı hesabı ve yetki açılması",
            "Power BI raporuna erişim izni gerekiyor - {dept}",
            "SAP'de {tx} ekranına girince yetkiniz yok hatası alıyorum, rol tanımlanmalı",
        ]),
    "Yazılım Kurulum Talebi": dict(
        w=0.10, effort=(25, 10), res=(16, 8), group="Masaüstü Destek", prio=[0.0, 0.05, 0.45, 0.50],
        confuse=["Yetki & Erişim Talebi"],
        tpl=[
            "{app} programının bilgisayarıma kurulmasını rica ederim",
            "{app} lisansı ve kurulumu gerekiyor, {dept} projesi için",
            "{app} güncellenmeli, eski sürüm açılmıyor",
            "Bilgisayara {app} yüklemek için yönetici yetkisi istiyor, kurulum yapılabilir mi",
        ]),
    "E-posta & Outlook": dict(
        w=0.10, effort=(15, 8), res=(4, 3), group="Service Desk L1", prio=[0.02, 0.20, 0.58, 0.20],
        confuse=["VPN & Ağ Bağlantısı", "Şifre Sıfırlama & Hesap Kilidi"],
        tpl=[
            "Outlook açılmıyor, profil yükleniyor ekranında kalıyor",
            "Posta kutum dolu mail gönderemiyorum",
            "Ortak takvim görünmüyor, {dept} paylaşımlı posta kutusu eklenmeli",
            "Dışarıdan gelen mailler spam klasörüne düşüyor",
            "Mail eki açılmıyor hata veriyor",
        ]),
    "VPN & Ağ Bağlantısı": dict(
        w=0.09, effort=(22, 12), res=(6, 4), group="Ağ Ekibi", prio=[0.05, 0.30, 0.50, 0.15],
        confuse=["E-posta & Outlook", "Üretim Terminali / MES"],
        tpl=[
            "Evden VPN bağlanamıyorum, sertifika hatası veriyor",
            "{dept} katında internet çok yavaş, kopmalar var",
            "Wi-Fi bağlanıyor ama ağ paylaşımlarına erişilemiyor",
            "VPN bağlı ama SAP açılmıyor, ağ sorunu olabilir",
            "Ethernet kablosu takılı ağ bulunamadı uyarısı",
        ]),
    "Yazıcı Sorunu": dict(
        w=0.09, effort=(20, 10), res=(8, 5), group="Masaüstü Destek", prio=[0.0, 0.15, 0.60, 0.25],
        confuse=["Donanım Arızası"],
        tpl=[
            "{printer} yazıcısı çıktı vermiyor, kuyrukta bekliyor",
            "{printer} kağıt sıkışması uyarısı veriyor ama kağıt yok",
            "Etiket yazıcısı barkodları bozuk basıyor - {dept}",
            "Yazıcı listede görünmüyor, {printer} eklenmeli",
            "Toner bitti uyarısı, {printer} {dept}",
        ]),
    "SAP İşlem Hatası": dict(
        w=0.12, effort=(55, 30), res=(30, 18), group="SAP Destek", prio=[0.05, 0.35, 0.50, 0.10],
        confuse=["Yetki & Erişim Talebi", "Üretim Terminali / MES"],
        tpl=[
            "{tx} işleminde mal girişi yaparken hata mesajı alıyorum, belge kaydedilmiyor",
            "SAP {tx} ekranında stok miktarı yanlış görünüyor",
            "{tx} ile sipariş oluştururken fiyat koşulu bulunamadı hatası",
            "Üretim siparişi teyidi {tx} ile yapılamıyor, kısa dump hatası",
            "SAP raporunda {dept} maliyet merkezi verileri eksik geliyor",
        ]),
    "Donanım Arızası": dict(
        w=0.07, effort=(60, 25), res=(48, 24), group="Masaüstü Destek", prio=[0.0, 0.20, 0.55, 0.25],
        confuse=["Yazıcı Sorunu", "Üretim Terminali / MES"],
        tpl=[
            "{hw} açılmıyor, şarj ışığı yanmıyor",
            "{hw} ekranında çizgiler var, değişim gerekiyor",
            "{dept} biriminde {hw} arızalı, yenisi talep ediliyor",
            "{hw} çok ısınıyor ve kendiliğinden kapanıyor",
        ]),
    "Üretim Terminali / MES": dict(
        w=0.05, effort=(70, 35), res=(10, 6), group="OT / MES Destek", prio=[0.30, 0.45, 0.20, 0.05],
        confuse=["Donanım Arızası", "SAP İşlem Hatası"],
        tpl=[
            "{line} operatör terminali donuyor, üretim kaydı girilemiyor",
            "MES ekranında iş emri görünmüyor {line}, hat bekliyor",
            "{line} barkod okutulunca MES parça bulunamadı diyor",
            "{line} istasyon bilgisayarı MES sunucusuna bağlanamıyor acil",
        ]),
}

# Gerçek hayattaki gibi birden fazla kategoriye uyabilen, belirsiz açıklamalar.
# Model ve service desk için zorlayıcı olan kısım budur.
AMBIGUOUS = {
    "Şifre Sıfırlama & Hesap Kilidi": ["Sisteme giriş yapamıyorum", "SAP açılmıyor giriş hatası veriyor",
                                       "Bilgisayara giremiyorum yardım"],
    "Yetki & Erişim Talebi": ["Sisteme giriş yapamıyorum", "Klasöre giremiyorum", "SAP'de ekran açılmıyor hata var"],
    "VPN & Ağ Bağlantısı": ["Sisteme giriş yapamıyorum evden", "SAP açılmıyor bağlantı hatası",
                            "Bilgisayar çok yavaş iş yapamıyorum"],
    "E-posta & Outlook": ["Mail gelmiyor", "Bilgisayar çok yavaş, Outlook donuyor"],
    "SAP İşlem Hatası": ["SAP'de ekran açılmıyor hata var", "SAP hata veriyor kayıt yapamıyorum"],
    "Donanım Arızası": ["Bilgisayar çok yavaş iş yapamıyorum", "Ekranda hata çıkıyor kapanıyor"],
    "Üretim Terminali / MES": ["Hatta ekran donuyor kayıt yapamıyorum", "Ekranda hata çıkıyor kapanıyor"],
    "Yazıcı Sorunu": ["Çıktı alamıyorum", "Etiket basılmıyor hata var"],
    "Yazılım Kurulum Talebi": ["Program açılmıyor yeniden kurulmalı", "Çıktı alamıyorum programdan"],
}
AMBIGUOUS_RATE = 0.22

NOISE_PREFIX = ["", "", "", "Merhaba, ", "İyi günler, ", "ACİL: ", "Rica etsem ", "Tekrar yazıyorum, "]
NOISE_SUFFIX = ["", "", "", " teşekkürler.", " Yardımcı olabilir misiniz?", " Dün de aynısı oldu.", " acil lütfen"]
PRIORITIES = ["P1", "P2", "P3", "P4"]
SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
CHANNELS = (["Portal"] * 4) + (["E-posta"] * 4) + (["Telefon"] * 2)


def _typo(text: str, rng: random.Random) -> str:
    """Kullanıcı metinlerindeki gibi küçük yazım bozulmaları ekler."""
    if rng.random() < 0.25:
        text = text.lower()
    if rng.random() < 0.15:
        tr = str.maketrans("şğıüöç", "sgiuoc")
        text = text.translate(tr)
    return text


def _opened_at(rng: random.Random, category: str) -> datetime:
    while True:
        day = START + timedelta(days=rng.randrange((END - START).days))
        if day.weekday() >= 5 and rng.random() < 0.85:  # hafta sonu az kayıt
            continue
        # Şifre sorunları pazartesi sabahı yığılır (hafta sonu sonrası şifre süresi dolması)
        if category.startswith("Şifre") and day.weekday() != 0 and rng.random() < 0.6:
            continue
        hour = int(min(max(rng.gauss(10.5, 2.5), 6), 21))
        return day.replace(hour=hour, minute=rng.randrange(60))


def generate(n: int = N_TICKETS, seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    names = list(CATEGORIES)
    weights = [CATEGORIES[c]["w"] for c in names]
    rows = []
    for i in range(n):
        cat = rng.choices(names, weights)[0]
        spec = CATEGORIES[cat]
        pool = AMBIGUOUS[cat] if rng.random() < AMBIGUOUS_RATE else spec["tpl"]
        text = rng.choice(pool).format(
            dept=rng.choice(DEPARTMENTS), tx=rng.choice(SAP_TX), printer=rng.choice(PRINTERS),
            app=rng.choice(APPS), hw=rng.choice(HW), line=rng.choice(LINES))
        text = _typo(rng.choice(NOISE_PREFIX) + text + rng.choice(NOISE_SUFFIX), rng)

        prio = rng.choices(PRIORITIES, spec["prio"])[0]
        opened = _opened_at(rng, cat)

        # Service desk'in ilk atadığı kategori: %16 oranında yanlış yönlendirme
        misrouted = rng.random() < 0.16
        first_cat = rng.choice(spec["confuse"]) if misrouted else cat
        reassign = (1 if misrouted else 0) + (1 if rng.random() < 0.06 else 0)

        effort = max(3.0, rng.gauss(*spec["effort"])) + 12 * reassign  # her el değiştirme ~12 dk ek efor
        res_h = max(0.2, rng.gauss(*spec["res"])) + reassign * rng.uniform(3, 9)
        if prio in ("P1", "P2"):
            res_h *= 0.55
        closed = opened + timedelta(hours=res_h)
        reopened = rng.random() < (0.11 if misrouted else 0.05)

        rows.append({
            "kayit_no": f"INC{2026_000000 + i + 1}",
            "acilis_zamani": opened.strftime("%Y-%m-%d %H:%M"),
            "kapanis_zamani": closed.strftime("%Y-%m-%d %H:%M"),
            "kanal": rng.choice(CHANNELS),
            "birim": rng.choice(DEPARTMENTS),
            "oncelik": prio,
            "aciklama": text,
            "ilk_atanan_kategori": first_cat,
            "kategori": cat,  # kapanışta doğrulanmış kategori
            "atama_grubu": spec["group"],
            "yeniden_atama_sayisi": reassign,
            "efor_dk": round(effort, 1),
            "cozum_suresi_saat": round(res_h, 2),
            "sla_hedef_saat": SLA_HOURS[prio],
            "sla_ihlali": int(res_h > SLA_HOURS[prio]),
            "yeniden_acildi": int(reopened),
        })
    rows.sort(key=lambda r: r["acilis_zamani"])
    return rows


def main() -> None:
    out = Path(__file__).with_name("tickets.csv")
    rows = generate()
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} kayıt yazıldı -> {out}")


if __name__ == "__main__":
    main()
