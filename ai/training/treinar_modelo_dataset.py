"""Modelo preditivo de incidência de dengue usando a tabela tb_dataset_modelo.

Pergunta: com casos recentes, clima (chuva/temperatura do mês anterior) e indicadores
socioeconômicos, dá para prever a incidência de dengue de cada capital daqui a 2 semanas?
E o clima melhora a previsão?

Entrada: CSV exportado da tabela tb_dataset_modelo (DBeaver -> Exportar dados -> CSV),
salvo em arquivos/tb_dataset_modelo.csv

Divisão temporal: treino 2022-2024, teste 2025.

Rodar na raiz do projeto:
    python -m ai.training.treinar_modelo_dataset
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RAIZ = Path(__file__).resolve().parents[2]
ARQ_DATASET = RAIZ / "arquivos" / "tb_dataset_modelo.csv"
PASTA_MODELOS = RAIZ / "ai" / "models"
PASTA_PREVISOES = RAIZ / "ai" / "predictions"

HORIZONTE = 2       # semanas à frente
ANO_TESTE = 2025
SEED = 42

F_CASOS = ["inc_lag0", "incidencia_lag_1sem", "incidencia_lag_2sem", "inc_lag3",
           "inc_media_4s", "crescimento", "sem_sin", "sem_cos"]
F_CLIMA = ["chuva_lag_1mes", "temp_lag_1mes", "chuva_lag_2mes", "temp_lag_2mes"]
F_SOCIO = ["acesso_rede_geral_agua_pct", "moradores_favelas_pct", "renda_per_capita"]


def montar_base(df):
    df = df.sort_values(["codigo_ibge", "ano", "semana"]).copy()
    g = df.groupby("codigo_ibge")
    df["inc_lag0"] = df["incidencia_100k"]
    df["inc_lag3"] = g["incidencia_100k"].shift(3)
    df["inc_media_4s"] = df[["inc_lag0", "incidencia_lag_1sem",
                             "incidencia_lag_2sem", "inc_lag3"]].mean(axis=1)
    df["crescimento"] = df["inc_lag0"] - df["incidencia_lag_1sem"]
    df["sem_sin"] = np.sin(2 * np.pi * df["semana"] / 52)   # sazonalidade
    df["sem_cos"] = np.cos(2 * np.pi * df["semana"] / 52)

    # clima de 2 meses atrás (ciclo ovo -> mosquito -> caso leva semanas)
    mensal = (df.groupby(["codigo_ibge", "ano", "mes"])[["chuva_mm", "temp_media"]]
                .first().reset_index().sort_values(["codigo_ibge", "ano", "mes"]))
    mensal["chuva_lag_2mes"] = mensal.groupby("codigo_ibge")["chuva_mm"].shift(2)
    mensal["temp_lag_2mes"] = mensal.groupby("codigo_ibge")["temp_media"].shift(2)
    df = df.merge(mensal[["codigo_ibge", "ano", "mes", "chuva_lag_2mes", "temp_lag_2mes"]],
                  on=["codigo_ibge", "ano", "mes"], how="left")

    df["alvo"] = df.groupby("codigo_ibge")["incidencia_100k"].shift(-HORIZONTE)
    df["ano_alvo"] = df.groupby("codigo_ibge")["ano"].shift(-HORIZONTE)
    return df.dropna(subset=["alvo"] + F_CASOS + F_CLIMA)


def metricas(nome, y, p):
    return {"modelo": nome, "MAE": mean_absolute_error(y, p),
            "RMSE": mean_squared_error(y, p) ** 0.5, "R2": r2_score(y, p)}


def top_k(teste, col, k=5):
    acertos = []
    for _, s in teste.groupby(["ano", "semana"]):
        acertos.append(len(set(s.nlargest(k, "alvo")["capital"]) &
                           set(s.nlargest(k, col)["capital"])) / k)
    return np.mean(acertos) * 100


def treinar(treino, teste, features):
    rf = RandomForestRegressor(n_estimators=400, min_samples_leaf=3,
                               random_state=SEED, n_jobs=-1)
    # alvo = variação em escala log (incidência é muito assimétrica)
    y = np.log1p(treino["alvo"]) - np.log1p(treino["inc_lag0"])
    rf.fit(treino[features], y)
    prev = np.expm1(rf.predict(teste[features]) + np.log1p(teste["inc_lag0"])).clip(0)
    return rf, prev


def main():
    df = pd.read_csv(ARQ_DATASET)
    print(f"[dataset] {len(df)} linhas | {df['capital'].nunique()} capitais | "
          f"anos {sorted(df['ano'].unique())}")
    base = montar_base(df)
    treino = base[base["ano_alvo"] < ANO_TESTE]
    teste = base[base["ano_alvo"] == ANO_TESTE].copy()
    print(f"[base] treino: {len(treino)} | teste ({ANO_TESTE}): {len(teste)}")

    cenarios = {
        "RF só casos": F_CASOS,
        "RF casos + socio": F_CASOS + F_SOCIO,
        "RF casos + clima": F_CASOS + F_CLIMA,
        "RF completo": F_CASOS + F_CLIMA + F_SOCIO,
    }
    teste["prev_baseline"] = teste["inc_lag0"]
    linhas = [metricas("Baseline (repete atual)", teste["alvo"], teste["inc_lag0"])
              | {"Top5 %": top_k(teste, "prev_baseline")}]
    modelos = {}
    for nome, feats in cenarios.items():
        rf, prev = treinar(treino, teste, feats)
        col = "prev_" + nome.replace(" ", "_").replace("+", "").lower()
        teste[col] = prev
        modelos[nome] = (rf, feats)
        linhas.append(metricas(nome, teste["alvo"], prev) | {"Top5 %": top_k(teste, col)})

    res = pd.DataFrame(linhas).set_index("modelo").round(2)
    print(f"\n=== Teste {ANO_TESTE}: incidência/100 mil hab., {HORIZONTE} semanas à frente ===")
    print(res.to_string())

    rf, feats = modelos["RF completo"]
    y_te = np.log1p(teste["alvo"]) - np.log1p(teste["inc_lag0"])
    imp = permutation_importance(rf, teste[feats], y_te, n_repeats=10,
                                 random_state=SEED, n_jobs=-1)
    imp = pd.Series(imp.importances_mean, index=feats).sort_values(ascending=False)
    print("\n=== Importância das variáveis (RF completo) ===")
    print(imp.round(4).to_string())

    PASTA_MODELOS.mkdir(parents=True, exist_ok=True)
    PASTA_PREVISOES.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modelo": rf, "features": feats, "horizonte": HORIZONTE},
                PASTA_MODELOS / "rf_dataset_completo.joblib")
    res.to_csv(PASTA_PREVISOES / "metricas_dataset.csv")
    imp.rename("importancia").to_csv(PASTA_PREVISOES / "importancia_dataset.csv")
    cols = ["capital", "ano", "semana", "alvo"] + [c for c in teste.columns if c.startswith("prev_")]
    teste[cols].rename(columns={"alvo": "incidencia_real_t+2"}).round(2) \
        .to_csv(PASTA_PREVISOES / "previsoes_dataset_2025.csv", index=False)
    print("\nSalvo em ai/models/ e ai/predictions/")


if __name__ == "__main__":
    main()
