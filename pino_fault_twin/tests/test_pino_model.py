# -*- coding: utf-8 -*-
"""Comprehensive unit tests for PINO model architecture, baselines, Kalman adapter, and multiphysics losses."""

import os
import sys
import torch
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.models.spectral_conv import SpectralConv1d, FNOBlock1d
from src.models.pino_fault_twin import PINOFaultTwin
from src.models.baselines import Baseline1DCNN, BaselineBiLSTM, BaselineMLP
from src.models.kalman_adapter import InContextKalmanAdapter
from src.training.losses import MultiphysicsPINOLoss
from src.utils.config_loader import load_config, set_global_seed


def test_spectral_conv_and_groupnorm_guard():
    for c in [6, 10, 16, 32]:
        b, n = 2, 128
        x = torch.randn(b, c, n)
        s_conv = SpectralConv1d(in_channels=c, out_channels=c, modes=8)
        y = s_conv(x)
        assert y.shape == (b, c, n)

        fno_block = FNOBlock1d(channels=c, modes=8)
        y_block = fno_block(x)
        assert y_block.shape == (b, c, n)


def test_pino_dual_head_and_baselines():
    b, in_c, n = 4, 8, 256
    x = torch.randn(b, in_c, n)

    pino = PINOFaultTwin(in_channels=in_c, hidden_channels=32, modes=8, num_layers=2, num_classes=11)
    out = pino(x)
    assert out["logits"].shape == (b, 11)
    assert out["xi_f"].shape == (b,)
    assert out["rho_f"].shape == (b,)
    assert out["reconstructed_fields"].shape == (b, 8, n)
    assert torch.all(out["xi_f"] >= 0.0) and torch.all(out["xi_f"] <= 1.0)
    assert torch.all(out["rho_f"] >= 0.0)

    # Also test 6-channel ablation instantiation
    pino_6ch = PINOFaultTwin(in_channels=6, hidden_channels=16, modes=8, num_layers=2, num_classes=11)
    out_6 = pino_6ch(torch.randn(b, 6, n))
    assert out_6["reconstructed_fields"].shape == (b, 6, n)

    # Baselines forward contract
    for model in [
        Baseline1DCNN(in_channels=in_c, num_classes=11),
        BaselineBiLSTM(in_channels=in_c, hidden_dim=32, num_classes=11),
        BaselineMLP(input_dim=in_c * n, num_classes=11),
    ]:
        bout = model(x)
        assert bout["logits"].shape == (b, 11)
        assert bout["xi_f"].shape == (b,)
        assert bout["rho_f"].shape == (b,)


def test_smoothl1_fault_masked_averaging():
    """Verify SmoothL1Loss(reduction='none') computes exact fault-masked average without double division."""
    criterion = MultiphysicsPINOLoss(
        lambda_class=0.0, lambda_loc=1.0, lambda_res=0.0,
        lambda_pde=0.0, lambda_bc=0.0, lambda_hif=0.0, lambda_recon=0.0,
        huber_beta=0.02,
    )
    b = 32
    class_id = torch.ones(b, dtype=torch.long)
    class_id[:3] = 0  # 3 NORMAL + 29 fault samples
    true_xi = torch.full((b,), 0.40)
    pred_xi = torch.full((b,), 0.60, requires_grad=True)  # |err| = 0.20 >> beta=0.02

    outputs = {
        "logits": torch.zeros(b, 11),
        "xi_f": pred_xi,
        "rho_f": torch.zeros(b),
    }
    targets = {
        "class_id": class_id,
        "xi_f": true_xi,
        "rho_f": torch.zeros(b),
    }

    losses = criterion(outputs, targets)
    # Exact Huber value for |e|=0.20, beta=0.02 is |e| - 0.5*beta = 0.19
    assert abs(losses["loss_loc"].item() - 0.19) < 1e-5

    losses["total_loss"].backward()
    # NORMAL samples must receive 0 gradient; each of 29 fault samples receives exactly 1/29
    assert torch.allclose(pred_xi.grad[:3], torch.zeros(3), atol=1e-7)
    assert torch.allclose(pred_xi.grad[3:], torch.full((29,), 1.0 / 29.0), atol=1e-6)


def test_loss_recon_prevents_field_collapse():
    """Verify L_recon penalizes zeroed reconstructed_fields so model cannot cheat L_pde."""
    criterion = MultiphysicsPINOLoss(
        lambda_class=0.0, lambda_loc=0.0, lambda_res=0.0,
        lambda_pde=0.15, lambda_bc=0.0, lambda_hif=0.0, lambda_recon=0.50,
    )
    t = torch.linspace(0, 0.0256, 256)
    va = torch.sin(2 * np.pi * 50 * t)
    vb = torch.sin(2 * np.pi * 50 * t - 2 * np.pi / 3)
    vc = torch.sin(2 * np.pi * 50 * t + 2 * np.pi / 3)
    v0 = (va + vb + vc) / 3.0
    x = torch.stack([va, vb, vc, v0, va, vb, vc, v0], dim=0).unsqueeze(0)  # (1, 8, 256)

    targets = {
        "class_id": torch.tensor([1], dtype=torch.long),
        "xi_f": torch.tensor([0.5]),
        "rho_f": torch.tensor([0.05]),
        "x": x,
    }
    out_true = {
        "logits": torch.zeros(1, 11),
        "xi_f": torch.tensor([0.5]),
        "rho_f": torch.tensor([0.05]),
        "reconstructed_fields": x.clone(),
    }
    out_zero = {
        "logits": torch.zeros(1, 11),
        "xi_f": torch.tensor([0.5]),
        "rho_f": torch.tensor([0.05]),
        "reconstructed_fields": torch.zeros_like(x),
    }

    l_true = criterion(out_true, targets)
    l_zero = criterion(out_zero, targets)
    assert l_true["loss_recon"].item() < 1e-6
    assert l_zero["loss_recon"].item() > 0.25
    assert l_zero["total_loss"].item() > l_true["total_loss"].item()


def test_loss_hif_and_bc_and_pde():
    """Verify L_hif is strictly positive on HIF samples, zero on metallic/normal, and L_bc is fault-masked."""
    criterion = MultiphysicsPINOLoss()
    b, n = 4, 256
    t = torch.linspace(0, 0.0256, n)
    va = torch.sin(2 * np.pi * 50 * t)
    vb = torch.sin(2 * np.pi * 50 * t - 2 * np.pi / 3)
    vc = torch.sin(2 * np.pi * 50 * t + 2 * np.pi / 3)
    ia = 0.8 * va + 0.15 * torch.sin(6 * np.pi * 50 * t)
    ib = 0.2 * vb
    ic = 0.2 * vc
    v0 = (va + vb + vc) / 3.0
    i0 = (ia + ib + ic) / 3.0
    sample_x = torch.stack([va, vb, vc, v0, ia, ib, ic, i0], dim=0)
    x = sample_x.unsqueeze(0).repeat(b, 1, 1)

    fields = (x + 0.05 * torch.randn_like(x)).detach().requires_grad_(True)
    outputs = {
        "logits": torch.randn(b, 11, requires_grad=True),
        "xi_f": torch.tensor([0.3, 0.5, 0.7, 0.1], requires_grad=True),
        "rho_f": torch.tensor([0.8, 0.05, 1.1, 0.0], requires_grad=True),
        "reconstructed_fields": fields,
    }
    targets_hif = {
        "class_id": torch.tensor([1, 2, 3, 0], dtype=torch.long),
        "xi_f": torch.tensor([0.3, 0.5, 0.7, 0.0]),
        "rho_f": torch.tensor([0.8, 0.05, 1.1, 0.0]),
        "is_hif": torch.tensor([True, False, True, False]),
        "x": x,
    }

    res_hif = criterion(outputs, targets_hif)
    assert res_hif["loss_hif"].item() > 0.0
    assert res_hif["loss_pde"].item() > 0.0
    assert res_hif["loss_bc"].item() >= 0.0
    assert not torch.isnan(res_hif["total_loss"])
    res_hif["total_loss"].backward()
    assert fields.grad is not None and torch.isfinite(fields.grad).all()

    # All-NORMAL batch -> L_bc == 0 and L_hif == 0
    targets_norm = {
        "class_id": torch.zeros(b, dtype=torch.long),
        "xi_f": torch.zeros(b),
        "rho_f": torch.zeros(b),
        "is_hif": torch.zeros(b, dtype=torch.bool),
        "x": x,
    }
    res_norm = criterion({k: v.detach() for k, v in outputs.items()}, targets_norm)
    assert res_norm["loss_bc"].item() == 0.0
    assert res_norm["loss_hif"].item() == 0.0


def test_kalman_adapter_and_config_loader():
    cfg = load_config()
    assert "system" in cfg and "model" in cfg and "training" in cfg

    set_global_seed(123)
    a1 = np.random.randn(5)
    t1 = torch.randn(5)
    set_global_seed(123)
    a2 = np.random.randn(5)
    t2 = torch.randn(5)
    assert np.allclose(a1, a2)
    assert torch.allclose(t1, t2)

    kf = InContextKalmanAdapter(process_noise_cov=1e-4, measurement_noise_cov=1e-2)
    for _ in range(40):
        kf.update(pino_prediction=0.50, measured_reference=0.54)
    state_before = kf.get_state()
    pred = kf.predict_with_bias(0.60)
    state_after = kf.get_state()
    assert abs(pred - 0.64) < 0.01
    assert state_before == state_after


if __name__ == "__main__":
    test_spectral_conv_and_groupnorm_guard()
    test_pino_dual_head_and_baselines()
    test_smoothl1_fault_masked_averaging()
    test_loss_recon_prevents_field_collapse()
    test_loss_hif_and_bc_and_pde()
    test_kalman_adapter_and_config_loader()
    print("All PINO model tests passed successfully!")
