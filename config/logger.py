"""Centralized logging configuration for ETL, NLP, and dashboard modules."""

import logging
import sys
from pathlib import Path

from config.settings import LOG_LEVEL, LOGS_DIR


def get_logger(name: str, log_file: str = "app.log") -> logging.Logger:
    """Create or retrieve a configured logger writing to console and a log file."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    level = getattr(logging, LOG_LEVEL, logging.INFO)
    logger.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    file_path = Path(LOGS_DIR) / log_file
    file_handler = logging.FileHandler(file_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.propagate = False
    return logger
