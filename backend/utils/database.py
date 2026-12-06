"""Módulo utilitário de conexão com o PostgreSQL via variáveis do .env."""

import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ_PROJETO / ".env")


def _resolver_host_postgres() -> str:
    """Usa '127.0.0.1' fora do Docker para evitar falha de IPv6 (::1) no Windows."""
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    rodando_em_docker = Path("/.dockerenv").exists()
    if host in ("db", "localhost") and not rodando_em_docker:
        return "127.0.0.1"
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
