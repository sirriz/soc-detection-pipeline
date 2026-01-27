"""Logging utilities for SOC pipeline."""

import logging
from typing import Optional


def setup_logging(level: str = "INFO", verbose: bool = False) -> logging.Logger:
    """Set up logging for the pipeline.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        verbose: If True, enable DEBUG level

    Returns:
        Configured logger instance
    """
    if verbose:
        level = "DEBUG"

    logger = logging.getLogger("soc_pipeline")
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get a logger instance.

    Args:
        name: Logger name (defaults to module name)

    Returns:
        Logger instance
    """
    if name is None:
        name = "soc_pipeline"
    return logging.getLogger(name)
