from pathlib import Path
import sys
from typing import Literal

from loguru import logger

LogEnvironment = Literal["dev", "prod"]


def setup_logging(environment: LogEnvironment, level: str) -> None:
    if environment not in ("dev", "prod"):
        raise ValueError(f"Unsupported APP_ENV: {environment}")

    level = level.upper()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    Path("logs").mkdir(parents=True, exist_ok=True)
    logger.remove()

    if environment == "prod":
        logger.add(
            sys.stdout,
            level=level,
            serialize=True,
            enqueue=True,
            diagnose=False,
        )
        logger.add(
            "logs/app.log",
            level=level,
            serialize=True,
            rotation="10 MB",
            retention="7 days",
            compression="zip",
            enqueue=True,
            diagnose=False,
        )
    else:
        log_format = (
            "<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | "
            "<cyan>{name}:{function}</cyan> - <level>{message}</level> | {extra}"
        )
        logger.add(
            sys.stdout,
            level=level,
            format=log_format,
            colorize=True,
            enqueue=True,
            diagnose=False,
        )
        logger.add(
            "logs/app.log",
            level=level,
            format=log_format,
            colorize=False,
            rotation="10 MB",
            retention="7 days",
            compression="zip",
            enqueue=True,
            diagnose=False,
        )

    logger.info("Logging configured", app_env=environment, log_level=level)
