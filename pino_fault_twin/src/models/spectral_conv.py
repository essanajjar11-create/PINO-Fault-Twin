# -*- coding: utf-8 -*-
"""
1D Spectral Convolution Layer (Fourier Neural Operator core block)
Performs parameterized kernel convolution directly in the continuous Fourier frequency domain:
  (K(a) v)(x) = F^-1( R * F(v) )(x)
Guarantees mesh-independent learning and spatial/temporal scale-invariance.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

class SpectralConv1d(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, modes: int):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels
        self.modes = modes

        # Scale factor for Xavier-like initialization in complex domain
        scale = 1.0 / math.sqrt(in_channels * out_channels)
        # Learnable complex weights for lowest Fourier modes
        self.weights = nn.Parameter(
            scale * torch.randn(in_channels, out_channels, self.modes, dtype=torch.cfloat)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Input x: (Batch, in_channels, Time_samples)
        Output:  (Batch, out_channels, Time_samples)
        """
        batch_size = x.shape[0]
        length = x.shape[-1]

        # 1. Forward 1D Real FFT along time dimension: (B, C_in, N//2 + 1)
        x_ft = torch.fft.rfft(x, dim=-1)

        # 2. Multiply relevant Fourier modes with complex weights
        # Out shape in frequency domain: (B, C_out, N//2 + 1)
        out_ft = torch.zeros(
            batch_size,
            self.out_channels,
            x_ft.shape[-1],
            device=x.device,
            dtype=torch.cfloat
        )

        n_modes = min(self.modes, x_ft.shape[-1])
        # Einsum: b = batch, i = in_channels, o = out_channels, m = modes
        out_ft[:, :, :n_modes] = torch.einsum(
            "bim,iom->bom",
            x_ft[:, :, :n_modes],
            self.weights[:, :, :n_modes]
        )

        # 3. Inverse Real FFT back to temporal domain: (B, C_out, Time_samples)
        x_out = torch.fft.irfft(out_ft, n=length, dim=-1)
        return x_out


def _select_num_groups(channels: int, max_groups: int = 4) -> int:
    """Return the largest divisor of ``channels`` that is ``<= max_groups``."""
    for groups in range(min(max_groups, channels), 0, -1):
        if channels % groups == 0:
            return groups
    return 1


class FNOBlock1d(nn.Module):
    """
    Complete Fourier Neural Operator Block:
    SpectralConv1d + Residual Linear 1D Convolution + GroupNorm + GELU + Dropout
    """
    def __init__(self, channels: int, modes: int, dropout: float = 0.05):
        super().__init__()
        self.spectral_conv = SpectralConv1d(channels, channels, modes)
        self.bypass_conv = nn.Conv1d(channels, channels, kernel_size=1)
        self.num_groups = _select_num_groups(channels, max_groups=4)
        self.norm = nn.GroupNorm(num_groups=self.num_groups, num_channels=channels)
        self.act = nn.GELU()
        # Channel-wise Dropout1d preserves continuous temporal smoothness for PDE derivatives
        self.dropout = nn.Dropout1d(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Branch 1: Frequency domain convolution
        out_spec = self.spectral_conv(x)
        # Branch 2: Time domain local linear transform (residual bypass)
        out_pass = self.bypass_conv(x)
        
        # Merge, normalize, and activate
        out = self.norm(out_spec + out_pass)
        out = self.act(out)
        out = self.dropout(out)
        return out
