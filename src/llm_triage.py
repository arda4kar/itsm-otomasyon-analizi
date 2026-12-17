"""Claude ile olay kaydı ön-değerlendirmesi (triage) - opsiyonel modül.

Klasik ML modeli kategoriyi tahmin eder; LLM ise metni "anlayarak" bir adım öteye gider:
kategori + öncelik önerisi + otomasyona uygunluk + kullanıcıya ilk yanıt taslağı üretir.
Çıktı JSON şemasıyla sınırlandırıldığı için doğrudan sisteme yazılabilir.

Kurulum:   pip install anthropic
Kimlik:    ant auth login   # veya ANTHROPIC_API_KEY ortam değişkeni
Çalıştırma: python -m src.llm_triage --n 20
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src.automation import SOLUTIONS

ROOT = Path(__file__).resolve().parents[1]
MODEL = "claude-opus-5-5"
CATEGORIES = list(SOLUTIONS)

SYSTEM = (
    "Bir üretim şirketinin BT service desk'inde kıdemli bir analistsin. Sana bir kullanıcının "
    "olay kaydı açıklaması verilecek. Kaydı listelenen kategorilerden birine ata, P1 (üretim duruyor) "
    "ile P4 (bilgi/talep) arasında öncelik öner, kaydın insan müdahalesi olmadan otomasyonla "
    "çözülüp çözülemeyeceğini değerlendir ve kullanıcıya gönderilecek kısa, nazik bir ilk yanıt yaz. "
    "Kategoriler: " + "; ".join(CATEGORIES)
)

SCHEMA = {
    "type": "object",
    "properties": {
        "kategori": {"type": "string", "enum": CATEGORIES},
        "oncelik": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
        "otomasyona_uygun": {"type": "boolean"},
        "gerekce": {"type": "string"},
        "kullaniciya_ilk_yanit": {"type": "string"},
    },
    "required": ["kategori", "oncelik", "otomasyona_uygun", "gerekce", "kullaniciya_ilk_yanit"],
    "additionalProperties": False,
}


def triage(client, description: str) -> dict:
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Olay kaydı açıklaması:\n{description}"}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # güvenlik sınıflandırıcısı reddederse uygun modele otomatik geçiş
    )
    if response.stop_reason == "refusal":
        return {"hata": "model talebi reddetti"}
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def main() -> None:
    import anthropic  # opsiyonel bağımlılık

    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="örneklenecek kayıt sayısı")
    args = ap.parse_args()

    df = pd.read_csv(ROOT / "data" / "tickets.csv").sample(args.n, random_state=7)
    client = anthropic.Anthropic()
    rows = []
    for _, r in df.iterrows():
        out = triage(client, r["aciklama"])
        rows.append({"kayit_no": r["kayit_no"], "aciklama": r["aciklama"], "gercek_kategori": r["kategori"],
                     **{f"llm_{k}": v for k, v in out.items()}})
        print(r["kayit_no"], "->", out.get("kategori"), out.get("oncelik"))

    res = pd.DataFrame(rows)
    if "llm_kategori" in res:
        print(f"LLM kategori doğruluğu: {(res['llm_kategori'] == res['gercek_kategori']).mean():.1%}")
    res.to_csv(ROOT / "outputs" / "llm_triage_ornekleri.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
