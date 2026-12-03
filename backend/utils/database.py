"""Módulo utilitário de conexão com o PostgreSQL via variáveis do .env."""

import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ_PROJETO / ".env")


def _resolver_host_postgres() -> str:
    """Usa 'localhost' fora do Docker caso POSTGRES_HOST esteja como 'db'."""
    host = os.getenv("POSTGRES_HOST", "localhost")
    rodando_em_docker = Path("/.dockerenv").exists()
    if host == "db" and not rodando_em_docker:
        return "localhost"
    return host


def get_conexao_postgres():
    """Abre e retorna uma conexão psycopg2 com o banco PostgreSQL do projeto."""
    return psycopg2.connect(
        host=_resolver_host_postgres(),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "db_etl"),
        user=os.getenv("POSTGRES_USER", "user_pg"),
        password=os.getenv("POSTGRES_PASSWORD", "pass_pg"),
    )
