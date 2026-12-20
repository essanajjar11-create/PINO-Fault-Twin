# -*- coding: utf-8 -*-
"""
Dual-Head Physics-Informed Neural Operator (PINO) Digital Twin Architecture
Processes 8-channel dimensionless transient waveforms (v_a*, v_b*, v_c*, v_0*,
i_a*, i_b*, i_c*, i_0*) to simultaneously:
  1. Classify fault type across 11 distinct classes (Normal + 10 Fault Types)
  2. Estimate continuous dimensionless fault location xi_f in [0, 1]
  3. Estimate dimensionless fault resistance rho_f >= 0
  4. Predict continuous reconstructed voltage/current fields for PDE and HIF residual enforcement.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from .spectral_conv import FNOBlock1d

class PINOFaultTwin(nn.Module):
    def __init__(
        self,
        in_channels: int = 8,        # 3-phase v*, i* + v0*, i0* (8 channels; 6 for ablation)
        hidden_channels: int = 64,   # Spectral feature dimension d_v
        modes: int = 16,             # Number of Fourier modes retained
        num_layers: int = 4,         # Stacked FNO layers
        num_classes: int = 11,       # Normal + 10 Fault Types (AG, BG, CG, AB, BC, CA, ABG, BCG, CAG, LLL)
        dropout: float = 0.05
    ):
        super().__init__()
        self.in_channels = in_channels
        self.hidden_channels = hidden_channels
        self.modes = modes
        self.num_classes = num_classes

        # 1. Lift Projection Layer: R^{in_channels} -> R^{hidden_channels}
        self.lift = nn.Sequential(
            nn.Conv1d(in_channels, hidden_channels, kernel_size=1),
            nn.GELU()
        )

        # 2. Stack of Fourier Neural Operator Blocks
        self.fno_layers = nn.ModuleList([
            FNOBlock1d(hidden_channels, modes, dropout=dropout)
            for _ in range(num_layers)
        ])

        # 3. Continuous Field Reconstruction Head (for Telegrapher PDE & HIF Loss)
        # Reconstructs filtered continuous (v*, i*) fields: (B, in_channels, N)
        recon_hidden = max(1, hidden_channels // 2)
        self.field_reconstruction = nn.Sequential(
            nn.Conv1d(hidden_channels, recon_hidden, kernel_size=1),
            nn.GELU(),
            nn.Conv1d(recon_hidden, in_channels, kernel_size=1)
        )

        # 4. Global Temporal Aggregator
        # Concatenates global mean and max pooling to capture both steady-state and transient peaks
        self.pool_dim = hidden_channels * 2

        # 5. Dual Task-Specific Heads
        # Head A: 11-Class Fault Classifier (Normal + 10 Fault Types)
        self.classifier_head = nn.Sequential(
            nn.Linear(self.pool_dim, 64),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(64, num_classes)
        )

        # Head B: Continuous Fault Locator & Normalized Resistance Estimator
        # Raw outputs mapped via sigmoid -> xi_f in [0, 1] and softplus -> rho_f >= 0
        self.locator_head = nn.Sequential(
            nn.Linear(self.pool_dim, 64),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(64, 32),
            nn.GELU(),
            nn.Linear(32, 2)
        )

    def forward(self, x: torch.Tensor) -> dict:
        """
        Input x: (Batch, in_channels, Time_samples), default 8 channels
                 [va*, vb*, vc*, v0*, ia*, ib*, ic*, i0*].
        Returns:
            dict with:
              'logits': (Batch, num_classes), default 11 classes,
              'xi_f': (Batch,), predicted dimensionless location in [0, 1],
              'rho_f': (Batch,), predicted dimensionless fault resistance >= 0,
              'reconstructed_fields': (Batch, in_channels, Time_samples)
        """
        # Step 1: Lift projection
        h = self.lift(x)

        # Step 2: FNO Spectral propagation
        for layer in self.fno_layers:
            h = layer(h)

        # Step 3: Reconstructed continuous fields for PDE physics residual
        reconstructed = self.field_reconstruction(h)

        # Step 4: Transient Pooling
        avg_pool = torch.mean(h, dim=-1)
        max_pool = torch.amax(h, dim=-1)
        pooled = torch.cat([avg_pool, max_pool], dim=-1) # (B, 2 * hidden_channels)

        # Step 5: Head A - Classification Logits
        logits = self.classifier_head(pooled)

        # Step 6: Head B - Location and Resistance
        loc_res = self.locator_head(pooled)
        # Sigmoid constrains xi_f strictly to [0, 1] of line length
        xi_pred = torch.sigmoid(loc_res[:, 0])
        # Softplus guarantees positive fault resistance rho_f >= 0
        rho_pred = F.softplus(loc_res[:, 1])

        return {
            "logits": logits,
            "xi_f": xi_pred,
            "rho_f": rho_pred,
            "reconstructed_fields": reconstructed
        }

    def predict_physical(
        self,
        x: torch.Tensor,
        target_line_length_km: float,
        target_z_c: float,
        target_z_line: float = None,
    ) -> dict:
        """
        Convenience inference method: maps predictions directly to physical engineering units.

        Args:
            x: Dimensionless input waveform tensor ``(B, C, N)``.
            target_line_length_km: Target corridor length in km.
            target_z_c: Surge impedance ``Z_c`` (or impedance scale if ``target_z_line`` is omitted).
            target_z_line: Optional total positive-sequence impedance magnitude ``|Z_1|`` in Ohm
                (recommended when ``rho_f = R_f / |Z_1|`` under electrical-length-invariant similitude).
        """
        self.eval()
        with torch.no_grad():
            out = self.forward(x)
            probs = F.softmax(out["logits"], dim=-1)
            pred_classes = torch.argmax(probs, dim=-1)
            
            xi_f = out["xi_f"].cpu().numpy()
            rho_f = out["rho_f"].cpu().numpy()

            z_scale = float(target_z_line) if target_z_line is not None else float(target_z_c)
            x_f_km = xi_f * target_line_length_km
            r_f_ohm = rho_f * z_scale

            return {
                "pred_class_id": pred_classes.cpu().numpy(),
                "probabilities": probs.cpu().numpy(),
                "xi_f": xi_f,
                "rho_f": rho_f,
                "x_f_km": x_f_km,
                "r_f_ohm": r_f_ohm
            }
