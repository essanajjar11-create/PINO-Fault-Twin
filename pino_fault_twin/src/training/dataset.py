# -*- coding: utf-8 -*-
"""
PyTorch Dataset and DataLoader for Transmission Line Fault Transients.
Wraps dimensionless (and optional raw) 8-channel feature matrices and physical
targets for PINO and baseline training/evaluation.
"""

from __future__ import annotations

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset


class PINOFaultDataset(Dataset):
    """
    PyTorch Dataset wrapping transient sample dictionaries produced by
    ``FaultDatasetGenerator.generate_sample()``.

    Supports:
      - 8-channel dimensionless features ``features_star`` (default: ``(8, N)``
        ordered ``[va*, vb*, vc*, v0*, ia*, ib*, ic*, i0*]``)
      - Optional raw waveforms ``x_raw`` when ``features_raw`` is present
      - Optional channel subset selection (e.g., 6-channel no-zero-sequence ablation)
      - Explicit ``is_hif`` boolean flag for high-impedance fault arc physics loss
      - Optional dimensionless time vector ``tau`` for exact Telegrapher ``dtau`` scaling
    """

    def __init__(
        self,
        samples: list[dict],
        feature_key: str = "features_star",
        channel_indices: list[int] | None = None,
    ):
        """
        Args:
            samples: List of dicts returned by ``FaultDatasetGenerator.generate_sample()``.
            feature_key: Key to load into ``"x"`` (default ``"features_star"``; can be
                set to ``"features_raw"`` when training raw-domain baselines).
            channel_indices: Optional list of channel indices to slice along axis 0
                (e.g., ``[0, 1, 2, 4, 5, 6]`` for 6-channel ablation).
        """
        self.samples = samples
        self.feature_key = feature_key
        self.channel_indices = list(channel_indices) if channel_indices is not None else None

    def __len__(self) -> int:
        return len(self.samples)

    def _to_feature_tensor(self, arr: np.ndarray) -> torch.Tensor:
        if self.channel_indices is not None:
            arr = arr[self.channel_indices]
        return torch.as_tensor(np.ascontiguousarray(arr), dtype=torch.float32)

    def __getitem__(self, idx: int) -> dict:
        item = self.samples[idx]
        x = self._to_feature_tensor(item[self.feature_key])  # (8, N) by default

        class_id_val = int(item["class_id"])
        r_f_ohm_val = float(item["r_f_ohm"])
        fault_type_str = str(item.get("fault_type", ""))

        if "is_hif" in item and item["is_hif"] is not None:
            is_hif_val = bool(item["is_hif"])
        else:
            is_hif_val = bool(
                class_id_val > 0 and (r_f_ohm_val >= 100.0 or "HIF" in fault_type_str.upper())
            )

        sample_dict = {
            "x": x,
            "class_id": torch.tensor(class_id_val, dtype=torch.long),
            "xi_f": torch.tensor(float(item["xi_f"]), dtype=torch.float32),
            "rho_f": torch.tensor(float(item["rho_f"]), dtype=torch.float32),
            "is_hif": torch.tensor(is_hif_val, dtype=torch.bool),
            "x_f_km": torch.tensor(float(item["x_f_km"]), dtype=torch.float32),
            "r_f_ohm": torch.tensor(r_f_ohm_val, dtype=torch.float32),
            "line_name": item["line_name"],
            "fault_type": fault_type_str,
        }

        if "features_raw" in item and item["features_raw"] is not None:
            sample_dict["x_raw"] = self._to_feature_tensor(item["features_raw"])

        if "tau" in item and item["tau"] is not None:
            sample_dict["tau"] = torch.as_tensor(
                np.ascontiguousarray(item["tau"]), dtype=torch.float32
            )

        if "post_fault_start" in item and item["post_fault_start"] is not None:
            sample_dict["post_fault_start"] = torch.tensor(
                int(item["post_fault_start"]), dtype=torch.long
            )

        return sample_dict


def create_dataloader(
    samples: list[dict],
    batch_size: int = 32,
    shuffle: bool = True,
    feature_key: str = "features_star",
    channel_indices: list[int] | None = None,
) -> DataLoader:
    """Create a PyTorch DataLoader over ``PINOFaultDataset``."""
    dataset = PINOFaultDataset(
        samples,
        feature_key=feature_key,
        channel_indices=channel_indices,
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, drop_last=False)
