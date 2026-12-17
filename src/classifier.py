"""Olay kaydı açıklamasından kategori tahmini yapan makine öğrenmesi modeli.

Amaç: Service desk'in ilk atamada yaptığı yanlış yönlendirmeleri (ve bunun
yarattığı yeniden atama gecikmesini) otomatik sınıflandırma ile azaltmak.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC


def build_model() -> Pipeline:
    # Kelime + karakter n-gram birleşimi: yazım hataları ve Türkçe karakter
    # bozulmalarına (ş->s, ı->i) karşı karakter n-gramlar dayanıklılık sağlar.
    features = FeatureUnion([
        ("kelime", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("karakter", TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)),
    ])
    return Pipeline([("ozellikler", features), ("model", LinearSVC(C=0.8, class_weight="balanced"))])


@dataclass
class EvalResult:
    model: Pipeline
    test_df: pd.DataFrame
    accuracy: float
    macro_f1: float
    manual_accuracy: float
    report: pd.DataFrame
    labels: list[str]
    confusion: np.ndarray


def train_and_evaluate(df: pd.DataFrame, seed: int = 42) -> EvalResult:
    train, test = train_test_split(df, test_size=0.2, random_state=seed, stratify=df["kategori"])
    model = build_model().fit(train["aciklama"], train["kategori"])
    pred = model.predict(test["aciklama"])
    test = test.assign(model_tahmini=pred)

    labels = sorted(df["kategori"].unique())
    rep = pd.DataFrame(classification_report(test["kategori"], pred, labels=labels, output_dict=True, zero_division=0)).T
    rep = rep.loc[labels, ["precision", "recall", "f1-score", "support"]].rename(columns={
        "precision": "kesinlik", "recall": "duyarlilik", "f1-score": "f1", "support": "test_kayit"})

    return EvalResult(
        model=model,
        test_df=test,
        accuracy=accuracy_score(test["kategori"], pred),
        macro_f1=f1_score(test["kategori"], pred, average="macro"),
        manual_accuracy=float((test["ilk_atanan_kategori"] == test["kategori"]).mean()),
        report=rep.round(3),
        labels=labels,
        confusion=confusion_matrix(test["kategori"], pred, labels=labels),
    )
