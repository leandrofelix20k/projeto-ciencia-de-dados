"""Classificador de SURTO de dengue nas capitais (probabilidade de 0 a 1).

Plano do grupo:
  - Surto = incidência acima do percentil 80 por capital (calculado só no TREINO)
  - RandomForestClassifier + predict_proba -> probabilidade de surto (0 a 1)
  - Baseline ingênuo: "se a última semana conhecida foi surto, vai ser surto"
  - Divisão temporal: treino 2022-2024 | validação 2025 | teste 2026 (se existir)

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
BETA = 1                  # F1: equilibra recall e precisão (reduz alarmes falsos)
SEED = 42

FEATURES = [
    "inc_lag1", "inc_lag2",                   # casos recentes (por 100 mil hab.)
    "inc_rel_lag1", "inc_rel_lag2",           # razão em relação ao P80 da capital
    "temp_media_3s", "chuva_media_3s",        # clima das últimas 3 semanas
    "sem_sin", "sem_cos",                     # época do ano
    "renda_per_capita", "acesso_rede_geral_agua_pct", "moradores_favelas_pct",
]

BASE_FEATURES = [f for f in FEATURES if f not in ("inc_rel_lag1", "inc_rel_lag2")]


# ------------------------------------------------------------------ base
def montar_base(df, limiares_por_capital=None):
    cols_num = [
        "incidencia_100k", "temp_media", "chuva_mm", "populacao",
        "renda_per_capita", "acesso_rede_geral_agua_pct", "moradores_favelas_pct",
    ]
    for c in cols_num:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "."), errors="coerce")

    df = df.drop_duplicates(subset=["codigo_ibge", "ano", "semana"]).copy()
    df = df.sort_values(["codigo_ibge", "ano", "semana"]).copy()
    g = df.groupby("codigo_ibge")

    # o que o usuário sabe hoje (semana t): casos de t-1 e t-2, clima de t-1..t-3
    df["inc_lag1"] = g["incidencia_100k"].shift(1)
    df["inc_lag2"] = g["incidencia_100k"].shift(2)
    for col, novo in [("temp_media", "temp_media_3s"), ("chuva_mm", "chuva_media_3s")]:
        df[novo] = g[col].transform(lambda s: s.shift(1).rolling(3).mean())
    df["sem_sin"] = np.sin(2 * np.pi * df["semana"] / 52)
    df["sem_cos"] = np.cos(2 * np.pi * df["semana"] / 52)

    # alvo: incidência, ano e semana na janela t+1 (2 semanas depois do último caso conhecido)
    df["inc_alvo"] = pd.to_numeric(g["incidencia_100k"].shift(-1), errors="coerce")
    df["ano_alvo"] = g["ano"].shift(-1)
    df["semana_alvo"] = g["semana"].shift(-1)

    df = df.dropna(subset=BASE_FEATURES + ["inc_alvo", "semana_alvo"]).copy()

    # calcula P80 por capital estritamente no treino se não for passado pronto
    if limiares_por_capital is None:
        treino_mask = df["ano_alvo"].isin(ANOS_TREINO)
        limiares_por_capital = (
            df.loc[treino_mask].groupby("capital")["inc_alvo"]
              .quantile(PERCENTIL_SURTO / 100.0)
              .to_dict()
        )

    df["limiar_cap"] = pd.to_numeric(df["capital"].map(limiares_por_capital), errors="coerce")
    limiar_seguro = df["limiar_cap"].replace(0, np.nan)
    df["inc_rel_lag1"] = (df["inc_lag1"] / limiar_seguro).fillna(0.0)
    df["inc_rel_lag2"] = (df["inc_lag2"] / limiar_seguro).fillna(0.0)
    df["surto"] = (df["inc_alvo"].to_numpy() >= df["limiar_cap"].to_numpy()).astype(int)

    return df.dropna(subset=FEATURES + ["limiar_cap"]), limiares_por_capital

def avaliar(nome, y, prob, limiar):
    pred = (prob >= limiar).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "modelo": nome, "limiar": round(limiar, 2),
        "recall": recall_score(y, pred, zero_division=0),
        "precisao": precision_score(y, pred, zero_division=0),
        "f1": f1_score(y, pred, zero_division=0),
        "f2": fbeta_score(y, pred, beta=2, zero_division=0),
        "AUC": roc_auc_score(y, prob) if len(set(y)) > 1 else np.nan,
        "VP": tp, "FN (surto perdido)": fn, "FP (alarme falso)": fp, "VN": tn,
    }


def escolher_limiar(y, prob):
    """Limiar que maximiza o F-beta (BETA=1 equilibra precisão e recall)."""
    limiares = np.arange(0.05, 0.96, 0.01)
    scores = [fbeta_score(y, (prob >= l).astype(int), beta=BETA, zero_division=0) for l in limiares]
    return float(limiares[int(np.argmax(scores))])


# ------------------------------------------------------------------ treino
def main():
    df = pd.read_csv(ARQ_DATASET)
    base, limiares_por_capital = montar_base(df)

    treino = base[base["ano_alvo"].isin(ANOS_TREINO)].copy()
    valid = base[base["ano_alvo"] == ANO_VALIDACAO].copy()
    teste = base[base["ano_alvo"] == ANO_TESTE].copy()

    rf = RandomForestClassifier(n_estimators=400, min_samples_leaf=3,
                                class_weight=None, random_state=SEED, n_jobs=-1)
    rf.fit(treino[FEATURES], treino["surto"])

    prob_val = rf.predict_proba(valid[FEATURES])[:, 1]
    limiar = escolher_limiar(valid["surto"], prob_val)

    # baseline: última semana conhecida (t-1) acima do P80 daquela capital -> surto
    base_val = (valid["inc_lag1"].to_numpy() >= valid["limiar_cap"].to_numpy()).astype(float)

    linhas = [
        avaliar("Baseline (semana anterior)", valid["surto"], base_val, 0.5),
        avaliar("RF limiar 0.5", valid["surto"], prob_val, 0.5),
        avaliar(f"RF limiar ótimo (F{BETA})", valid["surto"], prob_val, limiar),
    ]
    if len(teste):
        prob_te = rf.predict_proba(teste[FEATURES])[:, 1]
        base_te = (teste["inc_lag1"].to_numpy() >= teste["limiar_cap"].to_numpy()).astype(float)
        linhas += [avaliar(f"TESTE {ANO_TESTE} baseline", teste["surto"], base_te, 0.5),
                   avaliar(f"TESTE {ANO_TESTE} RF", teste["surto"], prob_te, limiar)]
    else:
        print(f"[aviso] sem dados de {ANO_TESTE} no dataset, não é teste final. ")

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
                 "limiar_surto_por_capital": limiares_por_capital,
                 "capitais": fixos},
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
    pop = float(cap["populacao"])
    limiar_cap = float(pacote["limiar_surto_por_capital"][capital])

    inc_lag1 = casos_semana_passada / pop * 100_000
    inc_lag2 = casos_2_semanas_atras / pop * 100_000

    entrada = pd.DataFrame([{
        "inc_lag1": inc_lag1,
        "inc_lag2": inc_lag2,
        "inc_rel_lag1": inc_lag1 / limiar_cap if limiar_cap > 0 else 0.0,
        "inc_rel_lag2": inc_lag2 / limiar_cap if limiar_cap > 0 else 0.0,
        "temp_media_3s": temp_media_3s,
        "chuva_media_3s": chuva_media_3s,
        "sem_sin": np.sin(2 * np.pi * semana / 52),
        "sem_cos": np.cos(2 * np.pi * semana / 52),
        "renda_per_capita": float(cap["renda_per_capita"]),
        "acesso_rede_geral_agua_pct": float(cap["acesso_rede_geral_agua_pct"]),
        "moradores_favelas_pct": float(cap["moradores_favelas_pct"]),
    }])[pacote["features"]]
    prob = float(pacote["modelo"].predict_proba(entrada)[0, 1])
    return {"capital": capital, "prob_surto": round(prob, 3),
            "alerta_surto": prob >= pacote["limiar_decisao"]}


if __name__ == "__main__":
    main()