"""Uçtan uca analiz akışı.

  CSV -> SQLite -> SQL süreç analizleri -> ML sınıflandırma -> otomasyon puanlama
      -> outputs/ (Excel raporu, HTML dashboard, grafikler, özet JSON)

Çalıştırma:  python -m src.pipeline
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

from src import automation, classifier, report

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "tickets.csv"
SQL = ROOT / "sql" / "analiz_sorgulari.sql"
OUT = ROOT / "outputs"


def load_queries(path: Path = SQL) -> dict[str, str]:
    """'-- name: x' bloklarına ayrılmış SQL dosyasını {ad: sorgu} sözlüğüne çevirir."""
    parts = re.split(r"^-- name:\s*(\w+)\s*$", path.read_text(encoding="utf-8"), flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def to_sqlite(df: pd.DataFrame) -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    df.to_sql("tickets", con, index=False)
    return con


def run() -> dict:
    if not DATA.exists():
        from data.generate_tickets import main as gen
        gen()
    OUT.mkdir(exist_ok=True)
    df = pd.read_csv(DATA, encoding="utf-8-sig")

    con = to_sqlite(df)
    q = {name: pd.read_sql_query(sql, con) for name, sql in load_queries().items()}

    opened = pd.to_datetime(df["acilis_zamani"])
    months = (opened.max() - opened.min()).days / 30.44

    ev = classifier.train_and_evaluate(df)
    auto = automation.score(df, months)

    imgs = report.charts(OUT, q["kategori_ozet"], auto, q["aylik_trend"], q["gun_saat_yogunlugu"], ev)
    report.excel(OUT / "ITSM_Otomasyon_Analizi.xlsx", q["genel_kpi"], q["kategori_ozet"],
                 q["yanlis_yonlendirme_etkisi"], auto, ev, df, months)
    report.dashboard(OUT / "dashboard.html", q["genel_kpi"].iloc[0], auto, q["yanlis_yonlendirme_etkisi"], ev, imgs)

    yonl = q["yanlis_yonlendirme_etkisi"].set_index("durum")
    # Yuvarlanmamış değerlerden toplam (Excel'deki formüllerle aynı sonucu verir)
    saving = float((auto["toplam_efor_saat"] * auto["kapsama_orani"]).sum() * 12 / months)
    summary = {
        **{k: float(v) for k, v in q["genel_kpi"].iloc[0].items()},
        "kapsanan_ay": round(months, 1),
        "ml_dogruluk": round(ev.accuracy, 3),
        "ml_macro_f1": round(ev.macro_f1, 3),
        "manuel_ilk_atama_dogruluk": round(ev.manual_accuracy, 3),
        "yanlis_yonlendirme_ek_gecikme_saat": round(
            yonl.loc["Yanlış yönlendirildi", "ort_cozum_saat"] - yonl.loc["Doğru yönlendirildi", "ort_cozum_saat"], 1),
        "yillik_tasarruf_saat": round(saving),
        "yillik_tasarruf_fte": round(saving / automation.WORK_HOURS_PER_FTE_YEAR, 2),
        "hizli_kazanimlar": auto.index[auto["oncelik"].str.startswith("1")].tolist(),
    }
    (OUT / "ozet.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
