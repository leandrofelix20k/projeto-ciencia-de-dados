"""Classificador de SURTO de dengue nas capitais (probabilidade de 0 a 1).

Plano do grupo:
  - Surto = incidência acima do percentil 80 (limiar calculado só no TREINO)
  - RandomForestClassifier + predict_proba -> probabilidade de surto (0 a 1)
  - Prioridade: RECALL (não deixar surto passar = poucos falsos negativos)
  - Baseline ingênuo: "se a última semana conhecida foi surto, vai ser surto"
  - Divisão temporal: treino 2022-2024 | validação 2025 | teste 2026 (se existir)

Entradas que o usuário final informa (mesmas usadas no treino):
  capital, semana do ano, temperatura média e chuva das últimas 3 semanas,
  casos da semana passada e de 2 semanas atrás.
  Os dados fixos da capital (população, renda, rede geral, favelas) vêm da base.

Previsão: surto 2 semanas depois da última semana com casos conhecidos
(sabendo t-1 e t-2, prevê a semana t+1).

Rodar na raiz do projeto:
    python -m ai.training.treinar_classificador_surto
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (confusion_matrix, f1_score, fbeta_score,
                             precision_score, recall_score, roc_auc_score)

RAIZ = Path(__file__).resolve().parents[2]
ARQ_DATASET = RAIZ / "arquivos" / "tb_dataset_modelo.csv"
PASTA_MODELOS = RAIZ / "ai" / "models"
PASTA_PREVISOES = RAIZ / "ai" / "predictions"

ANOS_TREINO = [2022, 2023, 2024]
ANO_VALIDACAO = 2025
ANO_TESTE = 2026
PERCENTIL_SURTO = 80
BETA = 2                  # F2: recall pesa 2x mais que precisão na escolha do limiar
SEED = 42

FEATURES = [
    "inc_lag1", "inc_lag2",                   # casos recentes (por 100 mil hab.)
    "temp_media_3s", "chuva_media_3s",        # clima das últimas 3 semanas
    "sem_sin", "sem_cos",                     # época do ano
    "renda_per_capita", "acesso_rede_geral_agua_pct", "moradores_favelas_pct",
]


# ------------------------------------------------------------------ base
def montar_base(df):
    df = df.sort_values(["codigo_ibge", "ano", "semana"]).copy()
    g = df.groupby("codigo_ibge")

    # o que o usuário sabe hoje (semana t): casos de t-1 e t-2, clima de t-1..t-3
    df["inc_lag1"] = g["incidencia_100k"].shift(1)
    df["inc_lag2"] = g["incidencia_100k"].shift(2)
    for col, novo in [("temp_media", "temp_media_3s"), ("chuva_mm", "chuva_media_3s")]:
        df[novo] = g[col].transform(lambda s: s.shift(1).rolling(3).mean())
    df["sem_sin"] = np.sin(2 * np.pi * df["semana"] / 52)
    df["sem_cos"] = np.cos(2 * np.pi * df["semana"] / 52)

    # alvo: incidência na semana t+1 (2 semanas depois do último caso conhecido)
    df["inc_alvo"] = g["incidencia_100k"].shift(-1)
    df["ano_alvo"] = g["ano"].shift(-1)
    return df.dropna(subset=FEATURES + ["inc_alvo"])


def avaliar(nome, y, prob, limiar):
    pred = (prob >= limiar).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "modelo": nome, "limiar": round(limiar, 2),
        "recall": recall_score(y, pred, zero_division=0),
        "precisao": precision_score(y, pred, zero_division=0),
        "f1": f1_score(y, pred, zero_division=0),
        "f2": fbeta_score(y, pred, beta=BETA, zero_division=0),
        "AUC": roc_auc_score(y, prob) if len(set(y)) > 1 else np.nan,
        "VP": tp, "FN (surto perdido)": fn, "FP (alarme falso)": fp, "VN": tn,
    }


def escolher_limiar(y, prob):
    """Limiar que maximiza o F2 (prioriza recall = deixar passar poucos surtos)."""
    limiares = np.arange(0.05, 0.96, 0.01)
    f2 = [fbeta_score(y, (prob >= l).astype(int), beta=BETA, zero_division=0) for l in limiares]
    return float(limiares[int(np.argmax(f2))])


# ------------------------------------------------------------------ treino
def main():
    df = pd.read_csv(ARQ_DATASET)
    base = montar_base(df)

    treino = base[base["ano_alvo"].isin(ANOS_TREINO)].copy()
    valid = base[base["ano_alvo"] == ANO_VALIDACAO].copy()
    teste = base[base["ano_alvo"] == ANO_TESTE].copy()

    limiar_surto = np.percentile(treino["inc_alvo"], PERCENTIL_SURTO)
    for parte in (treino, valid, teste):
        parte["surto"] = (parte["inc_alvo"] >= limiar_surto).astype(int)
    print(f"[surto] incidência >= {limiar_surto:.2f} casos/100 mil hab. na semana "
          f"(P{PERCENTIL_SURTO} do treino)")
    print(f"[base] treino {ANOS_TREINO}: {len(treino)} ({treino['surto'].mean():.0%} surto) | "
          f"validação {ANO_VALIDACAO}: {len(valid)} ({valid['surto'].mean():.0%} surto) | "
          f"teste {ANO_TESTE}: {len(teste)}")

    # class_weight="balanced": erro em surto pesa mais -> melhora recall
    rf = RandomForestClassifier(n_estimators=400, min_samples_leaf=3,
                                class_weight="balanced", random_state=SEED, n_jobs=-1)
    rf.fit(treino[FEATURES], treino["surto"])

    prob_val = rf.predict_proba(valid[FEATURES])[:, 1]
    limiar = escolher_limiar(valid["surto"], prob_val)

    # baseline: última semana conhecida (t-1) acima do limiar -> surto
    base_val = (valid["inc_lag1"] >= limiar_surto).astype(float)

    linhas = [
        avaliar("Baseline (semana anterior)", valid["surto"], base_val, 0.5),
        avaliar("RF limiar 0.5", valid["surto"], prob_val, 0.5),
        avaliar("RF limiar ótimo (F2)", valid["surto"], prob_val, limiar),
    ]
    if len(teste):
        prob_te = rf.predict_proba(teste[FEATURES])[:, 1]
        base_te = (teste["inc_lag1"] >= limiar_surto).astype(float)
        linhas += [avaliar(f"TESTE {ANO_TESTE} baseline", teste["surto"], base_te, 0.5),
                   avaliar(f"TESTE {ANO_TESTE} RF", teste["surto"], prob_te, limiar)]
    else:
        print(f"[aviso] sem dados de {ANO_TESTE} no dataset -> sem teste final. "
              "O limiar foi escolhido na validação, então os números da validação são otimistas.")

    res = pd.DataFrame(linhas).set_index("modelo")
    print("\n=== Resultados ===")
    print(res.round(2).to_string())

    imp = pd.Series(rf.feature_importances_, index=FEATURES).sort_values(ascending=False)
    print("\n=== Importância das variáveis ===")
    print(imp.round(3).to_string())

    # dados fixos por capital p/ a previsão do usuário final
    fixos = (df.sort_values("ano").groupby("capital")
               [["codigo_ibge", "populacao", "renda_per_capita",
                 "acesso_rede_geral_agua_pct", "moradores_favelas_pct"]].last())

    PASTA_MODELOS.mkdir(parents=True, exist_ok=True)
    PASTA_PREVISOES.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modelo": rf, "features": FEATURES, "limiar_decisao": limiar,
                 "limiar_surto_incidencia": limiar_surto, "capitais": fixos},
                PASTA_MODELOS / "rf_classificador_surto.joblib")
    res.to_csv(PASTA_PREVISOES / "metricas_classificador.csv")
    valid.assign(prob_surto=prob_val.round(3)) \
         [["capital", "ano", "semana", "inc_alvo", "surto", "prob_surto"]] \
         .to_csv(PASTA_PREVISOES / "previsoes_surto_validacao.csv", index=False)
    print("\nSalvo: ai/models/rf_classificador_surto.joblib")

    print("\n=== Exemplo de uso (usuário final) ===")
    print(prever_surto("Natal", semana=10, temp_media_3s=28.0, chuva_media_3s=120,
                       casos_semana_passada=150, casos_2_semanas_atras=120))


# ------------------------------------------------------------------ uso final
def prever_surto(capital, semana, temp_media_3s, chuva_media_3s,
                 casos_semana_passada, casos_2_semanas_atras,
                 arq_modelo=PASTA_MODELOS / "rf_classificador_surto.joblib"):
    """Probabilidade de surto (0 a 1) na capital, 2 semanas após o último caso informado."""
    pacote = joblib.load(arq_modelo)
    cap = pacote["capitais"].loc[capital]
    pop = cap["populacao"]
    entrada = pd.DataFrame([{
        "inc_lag1": casos_semana_passada / pop * 100_000,
        "inc_lag2": casos_2_semanas_atras / pop * 100_000,
        "temp_media_3s": temp_media_3s,
        "chuva_media_3s": chuva_media_3s,
        "sem_sin": np.sin(2 * np.pi * semana / 52),
        "sem_cos": np.cos(2 * np.pi * semana / 52),
        "renda_per_capita": cap["renda_per_capita"],
        "acesso_rede_geral_agua_pct": cap["acesso_rede_geral_agua_pct"],
        "moradores_favelas_pct": cap["moradores_favelas_pct"],
    }])[pacote["features"]]
    prob = float(pacote["modelo"].predict_proba(entrada)[0, 1])
    return {"capital": capital, "prob_surto": round(prob, 3),
            "alerta_surto": prob >= pacote["limiar_decisao"]}


if __name__ == "__main__":
    main()
