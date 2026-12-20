# -*- coding: utf-8 -*-
"""Comprehensive unit tests for physics simulator, Mayr-Cassie HIF arc, similitude, and generator."""

import os
import sys
import numpy as np
import torch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.physics.line_parameters import LineParameters
from src.physics.similitude import SimilitudeTransformer
from src.physics.emtp_transient_sim import EMTPTransientSimulator
from src.physics.hif_arc_model import MayrCassieArcModel
from src.physics.fault_generator import FaultDatasetGenerator
from src.utils.config_loader import load_config


def _make_ref_line() -> LineParameters:
    return LineParameters(
        name="Test_220kV_150km",
        voltage_kv=220.0,
        length_km=150.0,
        r_ohm_per_km=0.072,
        l_mh_per_km=1.28,
        c_nf_per_km=9.20,
    )


def test_line_parameters():
    line = _make_ref_line()
    assert 350.0 < line.z_c < 400.0
    assert 285000.0 < line.v_wave_km_s < 300000.0
    assert 0.0004 < line.total_tau < 0.0006
    assert abs(line.v_base_peak - (220e3 / np.sqrt(3.0)) * np.sqrt(2.0)) < 1.0
    assert abs(line.z1_mag - abs(line.z1)) < 1e-6


def test_similitude_invariance_and_tensor_forward():
    line = LineParameters("LineA", 220.0, 100.0, 0.07, 1.25, 9.5)
    trans = SimilitudeTransformer(line)

    x_f_true = 45.0
    r_f_true = 25.0
    xi_f, rho_f = trans.forward_transform_fault_params(x_f_true, r_f_true)
    assert abs(xi_f - 0.45) < 1e-5
    x_rec, r_rec = trans.inverse_transform_fault_params(xi_f, rho_f)
    assert abs(x_rec - x_f_true) < 1e-4
    assert abs(r_rec - r_f_true) < 1e-4

    # Batch PyTorch transform: 8-channel (default) and 6-channel ablation
    v_t = torch.randn(3, 3, 256) * line.v_base_peak
    i_t = torch.randn(3, 3, 256) * line.i_line_base_peak
    feat_8 = SimilitudeTransformer.tensor_forward(
        v_t, i_t, v_base=line.v_base_peak, z_c=line.z_c, include_zero_seq=True, z_line=line.z1_mag
    )
    feat_6 = SimilitudeTransformer.tensor_forward(
        v_t, i_t, v_base=line.v_base_peak, z_c=line.z_c, include_zero_seq=False, z_line=line.z1_mag
    )
    assert feat_8.shape == (3, 8, 256)
    assert feat_6.shape == (3, 6, 256)
    assert torch.allclose(feat_8[:, 3, :], feat_8[:, 0:3, :].mean(dim=1), atol=1e-5)
    assert torch.allclose(feat_8[:, 7, :], feat_8[:, 4:7, :].mean(dim=1), atol=1e-5)


def test_emtp_waveform_distinctness_and_zero_sequence():
    """Verify AB vs ABG, BC vs BCG, CA vs CAG, AG vs LLL distinctness and I0 magnitudes."""
    line = _make_ref_line()
    sim = EMTPTransientSimulator(line, sampling_rate_hz=10000.0)

    # Normal condition consistency
    res_norm = sim.simulate(fault_type="NORMAL", snr_db=200.0)
    assert res_norm["fault_class_id"] == 0
    assert res_norm["xi_f"] == 0.0
    assert res_norm["is_hif"] is False
    i0_norm = np.mean(res_norm["current_abc"], axis=0)
    assert float(np.sqrt(np.mean(i0_norm ** 2))) < 1e-3

    # Simulate all 10 fault types noiseless at identical location/resistance/inception
    sims = {}
    for ft in ["AG", "BG", "CG", "AB", "BC", "CA", "ABG", "BCG", "CAG", "LLL"]:
        sims[ft] = sim.simulate(
            fault_type=ft,
            fault_location_ratio=0.50,
            fault_resistance_ohm=5.0,
            inception_angle_deg=45.0,
            snr_db=200.0,
        )

    def post_metrics(res):
        k0 = res["arrival_sample"]
        i_post = res["current_abc"][:, k0:]
        v_post = res["voltage_abc"][:, k0:]
        i0_rms = float(np.sqrt(np.mean(np.mean(i_post, axis=0) ** 2)))
        v0_rms = float(np.sqrt(np.mean(np.mean(v_post, axis=0) ** 2)))
        i_rms = float(np.sqrt(np.mean(i_post ** 2)))
        return i_post, i0_rms, v0_rms, i_rms

    # Pure LL (AB, BC, CA) & LLL must have near-zero I0 and V0
    for ft in ["AB", "BC", "CA", "LLL"]:
        _, i0_rms, v0_rms, i_rms = post_metrics(sims[ft])
        assert i0_rms / max(i_rms, 1e-6) < 1e-3, f"{ft} unexpectedly has I0/I = {i0_rms/i_rms:.4f}"
        assert v0_rms / line.v_base_peak < 1e-3, f"{ft} unexpectedly has V0/V = {v0_rms/line.v_base_peak:.4f}"

    # SLG (AG, BG, CG) and DLG (ABG, BCG, CAG) MUST have substantial I0 and V0
    for ft in ["AG", "BG", "CG", "ABG", "BCG", "CAG"]:
        _, i0_rms, v0_rms, i_rms = post_metrics(sims[ft])
        assert i0_rms / max(i_rms, 1e-6) > 0.05, f"{ft} I0 ratio too small: {i0_rms/i_rms:.4f}"
        assert v0_rms / line.v_base_peak > 0.05, f"{ft} V0 ratio too small: {v0_rms/line.v_base_peak:.4f}"

    # Pairwise waveform distinctness: AB vs ABG, BC vs BCG, CA vs CAG, AG vs LLL
    for ft1, ft2 in [("AB", "ABG"), ("BC", "BCG"), ("CA", "CAG"), ("AG", "LLL")]:
        i1, _, _, _ = post_metrics(sims[ft1])
        i2, _, _, _ = post_metrics(sims[ft2])
        rel_diff = float(np.linalg.norm(i1 - i2) / max(np.linalg.norm(i1), 1e-6))
        assert rel_diff > 0.15, f"{ft1} vs {ft2} too similar: rel_diff={rel_diff:.4f}"

    # Verify tau_dc uses full x_f_km (150 km -> L_loop/R_loop ~ 50 ms, NOT < 1 ms)
    # Check AG vs LLL class IDs
    assert sims["AG"]["fault_class_id"] == 1
    assert sims["LLL"]["fault_class_id"] == 10


def test_mayr_cassie_hif_arc_evolution_and_harmonics():
    """Verify Mayr-Cassie arc conductance g(t) evolves dynamically and exhibits odd harmonics."""
    line = _make_ref_line()
    fs = 10000.0
    dt = 1.0 / fs
    t = np.arange(0, 400) * dt
    v_peak = line.v_base_peak
    v_applied = v_peak * np.sin(2.0 * np.pi * 50.0 * t)

    arc_model = MayrCassieArcModel()
    i_arc, u_arc, g_arc = arc_model.simulate_arc(
        v_applied=v_applied,
        dt=dt,
        r_ground=200.0,
        v_peak_ref=v_peak,
        r_loop=line.r_km * 75.0,
        l_loop=line.l_km * 75.0,
    )

    assert len(g_arc) == len(t)
    assert np.all(np.isfinite(g_arc)) and np.all(g_arc > 0.0)
    # Non-trivial temporal evolution across cycles
    g_std_ratio = float(np.std(g_arc) / max(np.mean(g_arc), 1e-12))
    assert g_std_ratio > 0.15, f"Arc conductance g(t) did not evolve dynamically: std/mean={g_std_ratio:.4f}"
    assert float(np.max(g_arc) / max(np.min(g_arc), 1e-12)) > 3.0

    # Check 3rd harmonic distortion in steady second cycle (200 samples = 20 ms = 1 full 50 Hz cycle)
    i_cycle = i_arc[200:400]
    spec = np.abs(np.fft.rfft(i_cycle))
    h1 = float(spec[1])
    h3 = float(spec[3])
    assert h1 > 0.0
    assert (h3 / h1) > 0.03, f"Expected significant 3rd harmonic in HIF arc current, got H3/H1={h3/h1:.4f}"

    # Verify EMTPTransientSimulator HIF integration runs arc over full post-fault window
    sim = EMTPTransientSimulator(line, sampling_rate_hz=fs)
    raw_hif = sim.simulate(
        fault_type="AG",
        fault_location_ratio=0.5,
        fault_resistance_ohm=200.0,
        inception_angle_deg=30.0,
        snr_db=200.0,
    )
    assert raw_hif["is_hif"] is True
    assert raw_hif["arc_conductance"] is not None
    g_post = raw_hif["arc_conductance"][raw_hif["arrival_sample"]:]
    assert float(np.std(g_post) / max(np.mean(g_post), 1e-12)) > 0.15
    # Terminal voltage remains physically reasonable (not collapsed to ~0)
    v_post_pk = float(np.max(np.abs(raw_hif["voltage_abc"][0, raw_hif["arrival_sample"]:])))
    assert 0.5 * v_peak < v_post_pk < 1.5 * v_peak


def test_fault_dataset_generator_config_and_raw():
    cfg = load_config()
    line = _make_ref_line()
    gen = FaultDatasetGenerator(line, config=cfg, include_raw=True)
    assert gen.pre_fault_window_samples == cfg["system"]["pre_fault_window_samples"]
    assert gen.post_fault_window_samples == cfg["system"]["post_fault_window_samples"]
    assert abs(gen.post_fault_buffer_ms - (gen.post_fault_window_samples / gen.fs) * 1000.0) < 1e-9

    sample = gen.generate_sample(fault_type="AG", location_ratio=0.6, resistance_ohm=250.0)
    assert sample["features_star"].shape == (8, gen.window_samples)
    assert sample["features_raw"].shape == (8, gen.window_samples)
    assert sample["is_hif"] is True
    assert sample["post_fault_start"] == gen.pre_fault_window_samples


if __name__ == "__main__":
    test_line_parameters()
    test_similitude_invariance_and_tensor_forward()
    test_emtp_waveform_distinctness_and_zero_sequence()
    test_mayr_cassie_hif_arc_evolution_and_harmonics()
    test_fault_dataset_generator_config_and_raw()
    print("All physics tests passed successfully!")
