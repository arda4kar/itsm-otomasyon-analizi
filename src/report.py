"""Grafikler, Excel raporu ve tek dosyalık HTML dashboard üretimi."""
from __future__ import annotations

import base64
import html
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402
from openpyxl.utils.dataframe import dataframe_to_rows  # noqa: E402

ACCENT = "#2a6f97"
MUTED = "#a9c5d6"
WARN = "#c8553d"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 10})


def _save(fig, path: Path) -> Path:
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def charts(out: Path, kat: pd.DataFrame, auto: pd.DataFrame, trend: pd.DataFrame,
           yogunluk: pd.DataFrame, ev) -> dict[str, Path]:
    p = {}

    a = auto.sort_values("otomasyon_puani")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    colors = [ACCENT if o.startswith("1") else (MUTED if o.startswith("2") else "#d9d9d9") for o in a["oncelik"]]
    ax.barh(a.index, a["otomasyon_puani"], color=colors)
    for y, (v, s) in enumerate(zip(a["otomasyon_puani"], a["yillik_tasarruf_saat"])):
        ax.text(v + 1, y, f"{v:.0f}  (~{s:,.0f} sa/yıl)", va="center", fontsize=8)
    ax.set_xlim(0, 125)
    ax.set_xlabel("Otomasyon puanı (0-100)")
    ax.set_title("Otomasyon fırsatları - koyu: hızlı kazanım")
    p["otomasyon"] = _save(fig, out / "grafik_otomasyon_puani.png")

    k = kat.sort_values("toplam_efor_saat")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.barh(k["kategori"], k["toplam_efor_saat"], color=ACCENT)
    ax.set_xlabel("Toplam efor (saat)")
    ax.set_title("Ekip eforu en çok nereye gidiyor?")
    p["efor"] = _save(fig, out / "grafik_kategori_efor.png")

    fig, ax1 = plt.subplots(figsize=(7, 3))
    ax1.bar(trend["ay"], trend["kayit_sayisi"], color=MUTED, label="Kayıt sayısı")
    ax1.set_ylabel("Kayıt sayısı")
    ax2 = ax1.twinx()
    ax2.plot(trend["ay"], trend["sla_ihlal_yuzde"], color=WARN, marker="o", label="SLA ihlali %")
    ax2.set_ylabel("SLA ihlali (%)")
    ax2.spines["top"].set_visible(False)
    ax1.tick_params(axis="x", rotation=45)
    ax1.set_title("Aylık kayıt hacmi ve SLA ihlali")
    p["trend"] = _save(fig, out / "grafik_aylik_trend.png")

    gunler = ["Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt"]
    sifre = yogunluk[yogunluk["kategori"].str.startswith("Şifre")]
    piv = sifre.pivot_table(index="gun_no", columns="saat", values="kayit_sayisi", aggfunc="sum", fill_value=0)
    piv = piv.reindex(index=[1, 2, 3, 4, 5, 6, 0], fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 2.6))
    im = ax.imshow(piv.values, aspect="auto", cmap="Blues")
    ax.set_yticks(range(len(piv.index)), [gunler[i] for i in piv.index])
    ax.set_xticks(range(len(piv.columns)), piv.columns)
    ax.set_xlabel("Saat")
    ax.set_title("Şifre sıfırlama talepleri: Pazartesi sabahı yığılması")
    fig.colorbar(im, ax=ax, shrink=0.8)
    p["yogunluk"] = _save(fig, out / "grafik_sifre_yogunluk.png")

    fig, ax = plt.subplots(figsize=(4.2, 3))
    vals = [ev.manual_accuracy * 100, ev.accuracy * 100]
    ax.bar(["Manuel ilk atama", "ML modeli"], vals, color=[MUTED, ACCENT])
    for i, v in enumerate(vals):
        ax.text(i, v + 1, f"%{v:.1f}", ha="center", fontweight="bold")
    ax.set_ylim(0, 118)
    ax.set_ylabel("Doğru kategori (%)")
    ax.set_title("Doğru yönlendirme oranı (test seti)")
    p["model"] = _save(fig, out / "grafik_model_karsilastirma.png")
    return p


# ---------------------------------------------------------------- Excel
HEADER_FILL = PatternFill("solid", fgColor="2A6F97")
INPUT_FONT = Font(color="0000FF")


def _write_df(ws, df: pd.DataFrame, start_row: int = 1) -> None:
    for r_i, row in enumerate(dataframe_to_rows(df, index=False, header=True)):
        for c_i, v in enumerate(row, start=1):
            cell = ws.cell(row=start_row + r_i, column=c_i, value=v)
            if r_i == 0:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = HEADER_FILL
                cell.alignment = Alignment(wrap_text=True, vertical="center")
    for c_i, col in enumerate(df.columns, start=1):
        width = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) if len(df) else len(str(col))
        ws.column_dimensions[get_column_letter(c_i)].width = min(max(10, width + 2), 60)
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)


def excel(path: Path, kpi: pd.DataFrame, kat: pd.DataFrame, yonl: pd.DataFrame, auto: pd.DataFrame,
          ev, raw: pd.DataFrame, months: float) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Özet"
    ws["A1"] = "ITSM Süreç Analizi ve Otomasyon Fırsatları"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Kapsanan dönem: {months:.1f} ay | Veri: sentetik (gerçek iş akışı yapısı taklit edildi)"
    r = 4
    labels = {"toplam_kayit": "Toplam kayıt", "ort_cozum_saat": "Ortalama çözüm süresi (saat)",
              "sla_ihlal_orani_yuzde": "SLA ihlal oranı (%)", "yeniden_acilma_orani_yuzde": "Yeniden açılma oranı (%)",
              "yanlis_yonlendirme_orani_yuzde": "Yanlış yönlendirme oranı (%)", "toplam_efor_saat": "Toplam efor (saat)"}
    for k, v in kpi.iloc[0].items():
        ws.cell(row=r, column=1, value=labels.get(k, k)).font = Font(bold=True)
        ws.cell(row=r, column=2, value=float(v))
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Model doğruluğu (ML)").font = Font(bold=True)
    ws.cell(row=r, column=2, value=round(ev.accuracy, 3)).number_format = "0.0%"
    ws.cell(row=r + 1, column=1, value="Manuel ilk atama doğruluğu").font = Font(bold=True)
    ws.cell(row=r + 1, column=2, value=round(ev.manual_accuracy, 3)).number_format = "0.0%"
    ws.cell(row=r + 3, column=1, value="Toplam yıllık tasarruf (saat)").font = Font(bold=True)
    total_row = len(auto) + 2  # Otomasyon Fırsatları sayfasındaki TOPLAM satırı
    ws.cell(row=r + 3, column=2, value=f"='Otomasyon Fırsatları'!F{total_row}").number_format = "#,##0"
    ws.cell(row=r + 4, column=1, value="Toplam yıllık tasarruf (FTE)").font = Font(bold=True)
    ws.cell(row=r + 4, column=2, value=f"='Otomasyon Fırsatları'!G{total_row}").number_format = "0.00"
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 16

    ws = wb.create_sheet("Kategori Analizi")
    _write_df(ws, kat)
    ws = wb.create_sheet("Yanlış Yönlendirme")
    _write_df(ws, yonl)

    # Otomasyon: tasarruf sütunları formül; kapsama oranı mavi = değiştirilebilir varsayım
    ws = wb.create_sheet("Otomasyon Fırsatları")
    cols = ["kategori", "otomasyon_puani", "oncelik", "toplam_efor_saat", "kapsama_orani",
            "yillik_tasarruf_saat", "yillik_tasarruf_fte", "onerilen_cozum"]
    a = auto.reset_index()[cols]
    _write_df(ws, a)
    n = len(a)
    ws.cell(row=n + 3, column=1, value="Kapsanan ay sayısı").font = Font(bold=True)
    ws.cell(row=n + 3, column=2, value=months).font = INPUT_FONT
    ws.cell(row=n + 4, column=1, value="FTE başına yıllık çalışma saati").font = Font(bold=True)
    ws.cell(row=n + 4, column=2, value=1650).font = INPUT_FONT
    ws.cell(row=n + 5, column=1, value="Mavi hücreler varsayımdır; değiştirildiğinde tasarruf yeniden hesaplanır.")
    for i in range(2, n + 2):
        ws[f"E{i}"].font = INPUT_FONT
        ws[f"E{i}"].number_format = "0%"
        ws[f"F{i}"] = f"=D{i}*E{i}*12/$B${n + 3}"
        ws[f"F{i}"].number_format = "#,##0"
        ws[f"G{i}"] = f"=F{i}/$B${n + 4}"
        ws[f"G{i}"].number_format = "0.00"
    ws.cell(row=n + 2, column=1, value="TOPLAM").font = Font(bold=True)
    ws.cell(row=n + 2, column=6, value=f"=SUM(F2:F{n + 1})").number_format = "#,##0"
    ws.cell(row=n + 2, column=7, value=f"=SUM(G2:G{n + 1})").number_format = "0.00"

    ws = wb.create_sheet("Model Performansı")
    _write_df(ws, ev.report.reset_index().rename(columns={"index": "kategori"}))

    ws = wb.create_sheet("Ham Veri")
    _write_df(ws, raw)
    wb.save(path)


# ---------------------------------------------------------------- HTML
def _img(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def dashboard(path: Path, kpi: pd.Series, auto: pd.DataFrame, yonl: pd.DataFrame, ev, imgs: dict[str, Path]) -> None:
    cards = [
        ("Toplam kayıt", f"{int(kpi['toplam_kayit']):,}"),
        ("Ort. çözüm süresi", f"{kpi['ort_cozum_saat']} sa"),
        ("SLA ihlali", f"%{kpi['sla_ihlal_orani_yuzde']}"),
        ("Yanlış yönlendirme", f"%{kpi['yanlis_yonlendirme_orani_yuzde']}"),
        ("Yıllık tasarruf potansiyeli", f"{auto['yillik_tasarruf_saat'].sum():,.0f} sa"),
        ("ML doğru yönlendirme", f"%{ev.accuracy * 100:.1f}"),
    ]
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{r.otomasyon_puani:.0f}</td><td>{html.escape(r.oncelik)}</td>"
        f"<td>{r.yillik_tasarruf_saat:,.0f}</td><td>{html.escape(r.onerilen_cozum)}</td></tr>"
        for k, r in auto.iterrows())
    dogru = yonl.set_index("durum")
    gecikme = dogru.loc["Yanlış yönlendirildi", "ort_cozum_saat"] - dogru.loc["Doğru yönlendirildi", "ort_cozum_saat"]
    doc = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ITSM Otomasyon Fırsatı Analizi</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f5f7f9;color:#1d2a33}}
header{{background:#2a6f97;color:#fff;padding:20px 32px}} header h1{{margin:0;font-size:22px}}
header p{{margin:4px 0 0;opacity:.85;font-size:13px}}
main{{max-width:1100px;margin:auto;padding:24px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}}
.card{{background:#fff;border-radius:8px;padding:14px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.card b{{display:block;font-size:22px;margin-top:4px}} .card span{{font-size:12px;color:#5b6b75}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}}
.panel{{background:#fff;border-radius:8px;padding:12px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.panel img{{width:100%}} .full{{grid-column:1/-1}}
table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{padding:6px 8px;border-bottom:1px solid #e3e8ec;text-align:left}}
th{{background:#eef3f6}} .insight{{background:#fff8e6;border-left:4px solid #e0a100;padding:10px 14px;margin-top:16px;font-size:14px}}
@media(max-width:800px){{.grid{{grid-template-columns:1fr}}}}
</style></head><body>
<header><h1>ITSM Süreç Analizi ve Otomasyon Fırsatları</h1>
<p>Python · SQL · scikit-learn · Claude API — veri seti sentetiktir, gerçek bir üretim tesisinin iş akışı yapısını taklit eder.</p></header>
<main>
<div class="cards">{''.join(f'<div class="card"><span>{k}</span><b>{v}</b></div>' for k, v in cards)}</div>
<div class="insight"><b>Ana bulgu:</b> Yanlış yönlendirilen kayıtlar ortalama <b>{gecikme:.1f} saat</b> daha geç çözülüyor.
Açıklama metninden kategori tahmin eden model, ilk atama doğruluğunu <b>%{ev.manual_accuracy * 100:.1f}</b>'den
<b>%{ev.accuracy * 100:.1f}</b>'e çıkarıyor. Hızlı kazanımlar: <b>{html.escape(", ".join(auto.index[auto["oncelik"].str.startswith("1")]))}</b>
— toplam yıllık ~{auto["yillik_tasarruf_saat"].sum():,.0f} saat ({auto["yillik_tasarruf_fte"].sum():.2f} FTE) efor serbest kalıyor.</div>
<div class="grid">
<div class="panel full"><img src="{_img(imgs['otomasyon'])}" alt="Otomasyon puanı"></div>
<div class="panel"><img src="{_img(imgs['efor'])}" alt="Kategori eforu"></div>
<div class="panel"><img src="{_img(imgs['model'])}" alt="Model karşılaştırma"></div>
<div class="panel"><img src="{_img(imgs['trend'])}" alt="Aylık trend"></div>
<div class="panel"><img src="{_img(imgs['yogunluk'])}" alt="Şifre yoğunluğu"></div>
<div class="panel full"><h3>Önceliklendirilmiş otomasyon yol haritası</h3>
<table><tr><th>Kategori</th><th>Puan</th><th>Öncelik</th><th>Yıllık tasarruf (sa)</th><th>Önerilen çözüm</th></tr>{rows}</table></div>
</div></main></body></html>"""
    path.write_text(doc, encoding="utf-8")
