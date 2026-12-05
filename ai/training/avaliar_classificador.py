"""Checagens do classificador de surto (rodar DEPOIS de treinar_classificador_surto).

    python -m ai.training.avaliar_classificador
    python -m ai.training.avaliar_classificador Natal     # gráfico de outra capital

1. Ganha do baseline?
2. Treino x validação (overfitting?)
3. Matriz de confusão (quantos surtos perdeu / alarmes falsos)
4. Sanity check: importância das variáveis + gráfico de uma capital
"""

import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (confusion_matrix, precision_score, recall_score,
                             roc_auc_score)

from ai.training.treinar_classificador_surto import (ANO_VALIDACAO, ANOS_TREINO,
                                                     ARQ_DATASET, PASTA_MODELOS,
                                                     PASTA_PREVISOES, montar_base)


def linha(nome, y, prob, limiar):
    pred = (prob >= limiar).astype(int)
    return {"conjunto": nome,
            "recall": recall_score(y, pred, zero_division=0),
            "precisao": precision_score(y, pred, zero_division=0),
            "AUC": roc_auc_score(y, prob)}


def main(capital="São Paulo"):
    pacote = joblib.load(PASTA_MODELOS / "rf_classificador_surto.joblib")
    modelo, feats = pacote["modelo"], pacote["features"]
    limiar = pacote["limiar_decisao"]
    limiares_cap = pacote["limiar_surto_por_capital"]

    base, _ = montar_base(pd.read_csv(ARQ_DATASET), limiares_por_capital=limiares_cap)

    treino = base[base["ano_alvo"].isin(ANOS_TREINO)].copy()
    valid = base[base["ano_alvo"] == ANO_VALIDACAO].copy()
    treino["prob"] = modelo.predict_proba(treino[feats])[:, 1]
    valid["prob"] = modelo.predict_proba(valid[feats])[:, 1]
    baseline = (valid["inc_lag1"].to_numpy() >= valid["limiar_cap"].to_numpy()).astype(float)

    limiar_capital_atual = limiares_cap.get(capital, np.nan)
    print(f"Surto = P80 por capital ({capital}: >= {limiar_capital_atual:.1f}/100 mil) "
          f"| limiar de decisão = {limiar:.2f}\n")

    print("=== 1. Ganha do baseline? (validação) ===")
    r1 = pd.DataFrame([linha("Baseline (semana anterior)", valid["surto"], baseline, 0.5),
                       linha("Random Forest", valid["surto"], valid["prob"], limiar)])
    print(r1.round(3).to_string(index=False))
    ok1 = r1.loc[1, "recall"] >= r1.loc[0, "recall"]
    print("->", "OK: RF pega mais surtos" if ok1 else "ATENÇÃO: RF não supera o baseline")

    print("\n=== 2. Treino x Validação (overfitting?) ===")
    r2 = pd.DataFrame([linha("Treino", treino["surto"], treino["prob"], limiar),
                       linha("Validação", valid["surto"], valid["prob"], limiar)])
    print(r2.round(3).to_string(index=False))
    queda = r2.loc[0, "recall"] - r2.loc[1, "recall"]
    print("->", f"OK: queda de recall {queda:.2f} (pequena)" if queda < 0.15
          else f"ATENÇÃO: queda de recall {queda:.2f} -> possível overfitting")

    print("\n=== 3. Matriz de confusão (validação) ===")
    pred = (valid["prob"] >= limiar).astype(int)
    cm = confusion_matrix(valid["surto"], pred, labels=[0, 1])
    print(pd.DataFrame(cm, index=["real: normal", "real: surto"],
                       columns=["previu: normal", "previu: surto"]).to_string())
    print(f"-> {cm[1, 0]} surtos perdidos (falso negativo) | {cm[0, 1]} alarmes falsos")

    print("\n=== 4a. Importância das variáveis ===")
    imp = pd.Series(modelo.feature_importances_, index=feats).sort_values(ascending=False)
    print((imp * 100).round(1).astype(str).add(" %").to_string())

    print(f"\n=== 4b. {capital} em {ANO_VALIDACAO}: probabilidade x real ===")
    cap = valid[valid["capital"] == capital].sort_values(["ano", "semana"]).reset_index(drop=True)
    if cap.empty:
        print("Capital não encontrada. Opções:", sorted(valid["capital"].unique()))
        return

    cap["sem_plot"] = np.arange(1, len(cap) + 1)

    for _, r in cap.iterrows():
        barra = "#" * int(r["prob"] * 20)
        real = "SURTO" if r["surto"] else ""
        print(f"sem {int(r['sem_plot']):>2} | prob {r['prob']:.2f} {barra:<20} | "
            f"incid {r['inc_alvo']:7.1f} {real}")

    try:
        import matplotlib.pyplot as plt
        fig, ax1 = plt.subplots(figsize=(11, 4))
        sem = cap["sem_plot"]
        ax1.bar(sem, cap["inc_alvo"], color="lightgray", label="incidência real")
        ax1.axhline(limiar_capital_atual, color="gray", ls="--",
                    label=f"limiar de surto {capital} (P80)")
        ax1.set_xlabel("semana epidemiológica"); ax1.set_ylabel("casos / 100 mil hab.")
        ax2 = ax1.twinx()
        ax2.plot(sem, cap["prob"], color="crimson", marker="o", ms=3, label="prob. de surto")
        ax2.axhline(limiar, color="crimson", ls=":", lw=1)
        ax2.set_ylim(0, 1); ax2.set_ylabel("probabilidade")
        fig.legend(loc="upper right"); ax1.set_title(f"{capital} – {ANO_VALIDACAO}")
        saida = PASTA_PREVISOES / f"grafico_{capital.replace(' ', '_')}_{ANO_VALIDACAO}.png"
        fig.tight_layout(); fig.savefig(saida, dpi=120)
        print(f"\nGráfico salvo: {saida.relative_to(PASTA_PREVISOES.parents[1])}")
    except ImportError:
        print("\n(gráfico: instale matplotlib -> pip install matplotlib)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "São Paulo")