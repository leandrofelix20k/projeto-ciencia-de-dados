"""Resultado do classificador no TESTE (2026).

    python -m ai.training.ver_teste                 # resumo + São Paulo
    python -m ai.training.ver_teste Goiânia         # outra capital

Mostra: baseline x RF, matriz de confusão, resultado por capital,
efeito das capitais com clima estimado e semana a semana de uma capital (+ gráfico).
"""

import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (confusion_matrix, precision_score, recall_score,
                             roc_auc_score)

from ai.training.treinar_classificador_surto import (ANO_TESTE, ARQ_DATASET,
                                                     PASTA_MODELOS, PASTA_PREVISOES,
                                                     montar_base)

CLIMA_ESTIMADO = ["Aracaju", "Boa Vista", "Fortaleza", "Porto Velho"]


def metricas(nome, y, prob, limiar):
    pred = (prob >= limiar).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"": nome, "recall": recall_score(y, pred, zero_division=0),
            "precisao": precision_score(y, pred, zero_division=0),
            "AUC": roc_auc_score(y, prob) if y.nunique() > 1 else np.nan,
            "surtos": tp + fn, "pegou": tp, "perdeu": fn, "alarme falso": fp}


def main(capital="São Paulo"):
    pacote = joblib.load(PASTA_MODELOS / "rf_classificador_surto.joblib")
    modelo, feats, limiar = pacote["modelo"], pacote["features"], pacote["limiar_decisao"]
    base, _ = montar_base(pd.read_csv(ARQ_DATASET),
                          limiares_por_capital=pacote["limiar_surto_por_capital"])
    te = base[base["ano_alvo"] == ANO_TESTE].copy()
    if te.empty:
        print(f"Sem dados de {ANO_TESTE} no dataset."); return
    te["prob"] = modelo.predict_proba(te[feats])[:, 1]
    te["baseline"] = (te["inc_lag1"].to_numpy() >= te["limiar_cap"].to_numpy()).astype(float)
    te["previu"] = (te["prob"] >= limiar).astype(int)

    print(f"TESTE {ANO_TESTE}: {len(te)} linhas | semanas-alvo "
          f"{int(te['semana_alvo'].min())}-{int(te['semana_alvo'].max())} | "
          f"limiar de decisão {limiar:.2f}\n")

    print("=== 1. Baseline x Random Forest ===")
    r = pd.DataFrame([metricas("Baseline (semana anterior)", te["surto"], te["baseline"], 0.5),
                      metricas("Random Forest", te["surto"], te["prob"], limiar)])
    print(r.round(2).to_string(index=False))

    print("\n=== 2. Matriz de confusão (RF) ===")
    cm = confusion_matrix(te["surto"], te["previu"], labels=[0, 1])
    print(pd.DataFrame(cm, index=["real: normal", "real: surto"],
                       columns=["previu: normal", "previu: surto"]).to_string())

    print("\n=== 3. Por capital (RF) ===")
    por_cap = te.groupby("capital").apply(lambda d: pd.Series({
        "surtos": int(d["surto"].sum()),
        "pegou": int(((d["surto"] == 1) & (d["previu"] == 1)).sum()),
        "perdeu": int(((d["surto"] == 1) & (d["previu"] == 0)).sum()),
        "alarme falso": int(((d["surto"] == 0) & (d["previu"] == 1)).sum()),
    }), include_groups=False).sort_values("surtos", ascending=False)
    print(por_cap.to_string())

    print("\n=== 4. Capitais com clima 100% estimado afetam? ===")
    sem = te[~te["capital"].isin(CLIMA_ESTIMADO)]
    r4 = pd.DataFrame([metricas("Todas", te["surto"], te["prob"], limiar),
                       metricas("Sem as 4 de clima estimado", sem["surto"], sem["prob"], limiar)])
    print(r4.round(2).to_string(index=False))

    print(f"\n=== 5. {capital} em {ANO_TESTE}: semana a semana ===")
    cap = te[te["capital"] == capital].sort_values("semana_alvo")
    if cap.empty:
        print("Capital não encontrada. Opções:", sorted(te["capital"].unique())); return
    for _, x in cap.iterrows():
        barra = "#" * int(x["prob"] * 20)
        real = "SURTO" if x["surto"] else ""
        erro = " <- perdeu" if x["surto"] and not x["previu"] else (
               " <- alarme falso" if x["previu"] and not x["surto"] else "")
        print(f"sem {int(x['semana_alvo']):>2} | prob {x['prob']:.2f} {barra:<20} | "
              f"incid {x['inc_alvo']:7.1f} {real}{erro}")

    try:
        import matplotlib.pyplot as plt
        fig, ax1 = plt.subplots(figsize=(11, 4))
        ax1.bar(cap["semana_alvo"], cap["inc_alvo"], color="lightgray", label="incidência real")
        ax1.axhline(cap["limiar_cap"].iloc[0], color="gray", ls="--", label="limiar de surto (P80)")
        ax1.set_xlabel("semana epidemiológica"); ax1.set_ylabel("casos / 100 mil hab.")
        ax2 = ax1.twinx()
        ax2.plot(cap["semana_alvo"], cap["prob"], color="crimson", marker="o", ms=3,
                 label="prob. de surto")
        ax2.axhline(limiar, color="crimson", ls=":", lw=1)
        ax2.set_ylim(0, 1); ax2.set_ylabel("probabilidade")
        fig.legend(loc="upper right"); ax1.set_title(f"{capital} – teste {ANO_TESTE}")
        saida = PASTA_PREVISOES / f"teste_{capital.replace(' ', '_')}_{ANO_TESTE}.png"
        fig.tight_layout(); fig.savefig(saida, dpi=120)
        print(f"\nGráfico salvo: ai/predictions/{saida.name}")
    except ImportError:
        print("\n(gráfico: pip install matplotlib)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "São Paulo")
