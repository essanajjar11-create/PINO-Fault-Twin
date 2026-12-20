# -*- coding: utf-8 -*-
"""
Baseline Deep Learning Models for Fault Diagnostics Comparison:
  1. 1D-CNN (Standard Multi-Layer Convolutional Network)
  2. BiLSTM (Bidirectional Long Short-Term Memory Network)
  3. Standard Deep MLP

All baselines accept 8-channel transient waveforms [va, vb, vc, v0, ia, ib, ic, i0]
by default and output 11-class logits (Normal + 10 Fault Types) together with
continuous fault location (xi_f) and normalized resistance (rho_f) estimates.
Used to rigorously demonstrate the 'Calibration Bottleneck' and PINO's zero-shot superiority.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

class Baseline1DCNN(nn.Module):
    """8-channel, 11-class 1D Convolutional Network baseline for fault diagnostics."""

    def __init__(self, in_channels: int = 8, num_classes: int = 11):
        super().__init__()
        self.in_channels = in_channels
        self.num_classes = num_classes
        self.features = nn.Sequential(
            nn.Conv1d(in_channels, 32, kernel_size=7, stride=2, padding=3),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Conv1d(32, 64, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Conv1d(128, 128, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1)
        )
        self.fc_classifier = nn.Linear(128, num_classes)
        self.fc_locator = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 2)
        )

    def forward(self, x: torch.Tensor) -> dict:
        """
        Args:
            x: Input waveform tensor of shape (Batch, in_channels, Time_samples),
               default 8 channels.
        Returns:
            dict with 'logits' (B, 11), 'xi_f' (B,), and 'rho_f' (B,).
        """
        feat = self.features(x).squeeze(-1) # (B, 128)
        logits = self.fc_classifier(feat)
        loc = self.fc_locator(feat)
        xi_pred = torch.sigmoid(loc[:, 0])
        rho_pred = F.softplus(loc[:, 1])
        return {"logits": logits, "xi_f": xi_pred, "rho_f": rho_pred}


class BaselineBiLSTM(nn.Module):
    """8-channel, 11-class Bidirectional LSTM baseline for fault diagnostics."""

    def __init__(self, in_channels: int = 8, hidden_dim: int = 64, num_classes: int = 11):
        super().__init__()
        self.in_channels = in_channels
        self.hidden_dim = hidden_dim
        self.num_classes = num_classes
        self.lstm = nn.LSTM(
            input_size=in_channels,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            bidirectional=True
        )
        self.fc_classifier = nn.Linear(hidden_dim * 2, num_classes)
        self.fc_locator = nn.Sequential(
            nn.Linear(hidden_dim * 2, 64),
            nn.ReLU(),
            nn.Linear(64, 2)
        )

    def forward(self, x: torch.Tensor) -> dict:
        """
        Args:
            x: Input waveform tensor of shape (Batch, in_channels, Time_samples),
               default 8 channels.
        Returns:
            dict with 'logits' (B, 11), 'xi_f' (B,), and 'rho_f' (B,).
        """
        # x is (B, C, N) -> permute to (B, N, C) for PyTorch LSTM
        x_perm = x.permute(0, 2, 1)
        _, (h_n, _) = self.lstm(x_perm)
        # Concatenate forward and backward final hidden states
        h_last = torch.cat([h_n[-2, :, :], h_n[-1, :, :]], dim=-1)
        logits = self.fc_classifier(h_last)
        loc = self.fc_locator(h_last)
        xi_pred = torch.sigmoid(loc[:, 0])
        rho_pred = F.softplus(loc[:, 1])
        return {"logits": logits, "xi_f": xi_pred, "rho_f": rho_pred}


class BaselineMLP(nn.Module):
    """8-channel (8 * 256 flattened), 11-class Multi-Layer Perceptron baseline."""

    def __init__(self, input_dim: int = 8 * 256, num_classes: int = 11):
        super().__init__()
        self.input_dim = input_dim
        self.num_classes = num_classes
        self.net = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU()
        )
        self.fc_classifier = nn.Linear(64, num_classes)
        self.fc_locator = nn.Linear(64, 2)

    def forward(self, x: torch.Tensor) -> dict:
        """
        Args:
            x: Input waveform tensor of shape (Batch, in_channels, Time_samples),
               default (Batch, 8, 256).
        Returns:
            dict with 'logits' (B, 11), 'xi_f' (B,), and 'rho_f' (B,).
        """
        # Flatten (B, C, N) -> (B, C*N) (default 8 * 256 = 2048)
        flat = x.flatten(start_dim=1)
        feat = self.net(flat)
        logits = self.fc_classifier(feat)
        loc = self.fc_locator(feat)
        xi_pred = torch.sigmoid(loc[:, 0])
        rho_pred = F.softplus(loc[:, 1])
        return {"logits": logits, "xi_f": xi_pred, "rho_f": rho_pred}
