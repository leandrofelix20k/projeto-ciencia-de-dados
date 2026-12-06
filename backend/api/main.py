"""API FastAPI para previsão de surto de dengue nas capitais brasileiras."""

from datetime import date
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.utils.database import get_conexao_postgres

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
ARQ_MODELO = RAIZ_PROJETO / "ai" / "models" / "rf_classificador_surto.joblib"

app = FastAPI(
    title="API Previsão de Surto de Dengue",
    description="Consulta casos recentes no PostgreSQL e retorna probabilidade de surto (0 a 1).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def carregar_pacote_modelo():
    """Carrega o modelo .joblib uma única vez em memória."""
    return joblib.load(ARQ_MODELO)


def calcular_previsao(
    capital: str,
    semana: int,
    temp_media_3s: float,
    chuva_media_3s: float,
    casos_semana_passada: int,
    casos_2_semanas_atras: int,
) -> dict:
    """Executa a inferência usando o pacote do modelo em cache."""
    pacote = carregar_pacote_modelo()
    cap = pacote["capitais"].loc[capital]
    pop = float(cap["populacao"])
    limiar_cap = float(pacote["limiar_surto_por_capital"][capital])

    inc_lag1 = casos_semana_passada / pop * 100_000
    inc_lag2 = casos_2_semanas_atras / pop * 100_000

    entrada = pd.DataFrame(
        [
            {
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
            }
        ]
    )[pacote["features"]]

    prob = float(pacote["modelo"].predict_proba(entrada)[0, 1])
    return {
        "prob_surto": round(prob, 3),
        "alerta_surto": bool(prob >= pacote["limiar_decisao"]),
    }


class PrevisaoRequest(BaseModel):
    codigo_ibge: str = Field(..., min_length=6, max_length=6, examples=["240810"])
    temp_media_3s: float = Field(..., ge=-10, le=55, examples=[28.0])
    chuva_media_3s: float = Field(..., ge=0, le=2000, examples=[120.0])
    semana: int | None = Field(default=None, ge=1, le=53, examples=[10])
    casos_semana_passada: int | None = Field(default=None, ge=0)
    casos_2_semanas_atras: int | None = Field(default=None, ge=0)


@app.get("/health")
def health():
    return {"status": "ok", "modelo_disponivel": ARQ_MODELO.exists()}


@app.get("/capitais")
def listar_capitais():
    """Retorna as capitais cadastradas em core.tb_capital que possuem histórico de dengue."""
    conn = None
    cursor = None
    try:
        conn = get_conexao_postgres()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT c.codigo_ibge, c.nome, c.uf, c.regiao
            FROM core.tb_capital c
            WHERE EXISTS (
                SELECT 1
                FROM dominio.tb_dengue_semanal d
                WHERE d.codigo_ibge = c.codigo_ibge
                  AND d.total_casos > 0
            )
            ORDER BY c.nome
            """
        )
        return [
            {
                "codigo_ibge": c.strip(),
                "nome": nome,
                "uf": uf.strip(),
                "regiao": regiao,
            }
            for c, nome, uf, regiao in cursor.fetchall()
        ]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.post("/prever-surto")
def prever_surto_endpoint(payload: PrevisaoRequest):
    """
    1. Busca a capital e os 2 registros semanais anteriores de dengue no PostgreSQL.
    2. Roda o classificador RandomForest em cache (ai/models/rf_classificador_surto.joblib).
    3. Retorna probabilidade (0 a 1), alerta de surto e os casos recentes usados.
    """
    if not ARQ_MODELO.exists():
        raise HTTPException(
            status_code=503,
            detail=(
                "Modelo não encontrado em ai/models/rf_classificador_surto.joblib. "
                "Execute: python -m ai.training.treinar_classificador_surto"
            ),
        )

    conn = None
    cursor = None
    try:
        conn = get_conexao_postgres()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT nome, uf FROM core.tb_capital WHERE codigo_ibge = %s",
            (payload.codigo_ibge,),
        )
        capital_row = cursor.fetchone()
        if not capital_row:
            raise HTTPException(status_code=404, detail="Capital não encontrada.")
        nome_capital, uf = capital_row[0], capital_row[1].strip()

        semana_ref = payload.semana or date.today().isocalendar().week

        if payload.semana is not None:
            # Busca as 2 semanas anteriores tratando virada de ano (semanas 1 e 2)
            semanas_anteriores = [
                ((semana_ref - 2) % 52) + 1,
                ((semana_ref - 3) % 52) + 1,
            ]
            cursor.execute(
                """
                SELECT ano, semana, total_casos
                FROM dominio.tb_dengue_semanal
                WHERE codigo_ibge = %s
                  AND semana = ANY(%s)
                  AND total_casos > 0
                ORDER BY ano DESC,
                         CASE WHEN semana = %s THEN 1 ELSE 2 END
                LIMIT 2
                """,
                (payload.codigo_ibge, semanas_anteriores, semanas_anteriores[0]),
            )
        else:
            cursor.execute(
                """
                SELECT ano, semana, total_casos
                FROM dominio.tb_dengue_semanal
                WHERE codigo_ibge = %s
                  AND total_casos > 0
                ORDER BY ano DESC, semana DESC
                LIMIT 2
                """,
                (payload.codigo_ibge,),
            )

        ultimas_semanas = cursor.fetchall()
        if len(ultimas_semanas) < 2 and (
            payload.casos_semana_passada is None
            or payload.casos_2_semanas_atras is None
        ):
            raise HTTPException(
                status_code=400,
                detail="Histórico insuficiente de dengue (mínimo 2 semanas) para esta capital.",
            )

        casos_semana_passada = (
            payload.casos_semana_passada
            if payload.casos_semana_passada is not None
            else int(ultimas_semanas[0][2])
        )
        casos_2_semanas_atras = (
            payload.casos_2_semanas_atras
            if payload.casos_2_semanas_atras is not None
            else int(ultimas_semanas[1][2])
        )
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    resultado = calcular_previsao(
        capital=nome_capital,
        semana=semana_ref,
        temp_media_3s=payload.temp_media_3s,
        chuva_media_3s=payload.chuva_media_3s,
        casos_semana_passada=casos_semana_passada,
        casos_2_semanas_atras=casos_2_semanas_atras,
    )

    return {
        "codigo_ibge": payload.codigo_ibge,
        "capital": nome_capital,
        "uf": uf,
        "semana_referencia": semana_ref,
        "casos_semana_passada": casos_semana_passada,
        "casos_2_semanas_atras": casos_2_semanas_atras,
        "prob_surto": resultado["prob_surto"],
        "alerta_surto": resultado["alerta_surto"],
    }
