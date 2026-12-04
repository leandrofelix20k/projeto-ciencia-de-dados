"""Configuração padrão de logging para os scripts do projeto."""

import logging


def configurar_logging(nivel: int = logging.INFO) -> None:
    """Inicializa o formato padrão de logs no terminal."""
    logging.basicConfig(
        level=nivel,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
