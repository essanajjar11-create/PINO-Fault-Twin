# -*- coding: utf-8 -*-
"""
Configuration Loader & Global Reproducibility Utilities.

Loads project hyperparameters from YAML configuration files (defaulting to
``pino_fault_twin/config/default_config.yaml``) and provides deterministic
seeding across Python, NumPy, and PyTorch (CPU & CUDA).
"""

from __future__ import annotations

import os
import random
from typing import Any

import numpy as np
import torch
import yaml


DEFAULT_CONFIG_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "config", "default_config.yaml")
)


def load_config(path: str | None = None) -> dict[str, Any]:
    """
    Load YAML configuration dictionary.

    Args:
        path: Optional path to a YAML configuration file. If ``None``, loads
            ``pino_fault_twin/config/default_config.yaml``.

    Returns:
        Parsed configuration dictionary.

    Raises:
        FileNotFoundError: If the target configuration file does not exist.
        ValueError: If the YAML root is not a mapping.
    """
    cfg_path = DEFAULT_CONFIG_PATH if path is None else os.path.abspath(path)
    if not os.path.exists(cfg_path):
        raise FileNotFoundError(f"Configuration file not found: {cfg_path}")

    with open(cfg_path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping at root of {cfg_path}, got {type(data).__name__}")
    return data


def set_global_seed(seed: int = 42) -> int:
    """
    Deterministically seed Python ``random``, NumPy, and PyTorch (CPU & CUDA).

    Args:
        seed: Integer random seed (default: 42).

    Returns:
        The integer seed that was applied.
    """
    seed = int(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)

    if hasattr(torch.backends, "cudnn"):
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False

    return seed
