# -*- coding: utf-8 -*-
"""Comprehensive unit tests for zero-shot dimensionless transferability across transmission corridors."""

import json
import os
import sys
import numpy as np
import torch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.physics.line_parameters import LineParameters
from src.physics.similitude import SimilitudeTransformer
from src.physics.fault_generator import FaultDatasetGenerator
from src.models.pino_fault_twin import PINOFaultTwin


def test_zero_shot_transfer_invariance():
    line_ref = LineParameters("LineRef_220kV", 220.0, 150.0, 0.072, 1.28, 9.20)
    line_target = LineParameters("LineTarget_500kV", 500.0, 300.0, 0.019, 0.88, 13.10)

    trans_ref = SimilitudeTransformer(line_ref)
    trans_target = SimilitudeTransformer(line_target)

    x_f_ref = 0.60 * line_ref.length_km       # 90 km
    x_f_target = 0.60 * line_target.length_km # 180 km

    r_f_ref = 15.0
    # Default electrical-length-compensated basis (use_line_impedance=True -> |Z_1|)
    r_f_target = (15.0 / line_ref.z1_mag) * line_target.z1_mag

    xi_ref, rho_ref = trans_ref.forward_transform_fault_params(x_f_ref, r_f_ref)
    xi_target, rho_target = trans_target.forward_transform_fault_params(x_f_target, r_f_target)

    assert abs(xi_ref - xi_target) < 1e-5
    assert abs(rho_ref - rho_target) < 1e-4

    x_recovered_target, r_recovered_target = trans_target.inverse_transform_fault_params(xi_ref, rho_ref)
    assert abs(x_recovered_target - 180.0) < 1e-4
    assert abs(r_recovered_target - r_f_target) < 1e-3

    # Also verify surge-impedance basis (use_line_impedance=False -> Z_c)
    r_f_target_zc = (15.0 / line_ref.z_c) * line_target.z_c
    _, rho_ref_zc = trans_ref.forward_transform_fault_params(x_f_ref, r_f_ref, use_line_impedance=False)
    _, rho_target_zc = trans_target.forward_transform_fault_params(x_f_target, r_f_target_zc, use_line_impedance=False)
    assert abs(rho_ref_zc - rho_target_zc) < 1e-4
    _, r_rec_zc = trans_target.inverse_transform_fault_params(xi_ref, rho_ref_zc, use_line_impedance=False)
    assert abs(r_rec_zc - r_f_target_zc) < 1e-3


def test_cross_corridor_dimensionless_waveform_alignment():
    """Verify dimensionless waveforms align tightly across 220 kV, 400 kV, and 765 kV while raw amplitudes diverge."""
    db_path = os.path.join(os.path.dirname(__file__), "..", "config", "line_database.json")
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)
    by_id = {item["id"]: LineParameters.from_dict(item) for item in db["lines"]}

    star_rms = {}
    raw_v_rms = {}
    for lid in ["L05", "L10", "L20"]:
        line = by_id[lid]
        gen = FaultDatasetGenerator(line, sampling_rate_hz=10000.0, window_samples=256, include_raw=True)
        # Scale Rf proportionally to Z_line so dimensionless fault severity matches physically
        rf_scaled = 0.15 * abs(line.z1)
        sample = gen.generate_sample(
            fault_type="AG",
            location_ratio=0.50,
            resistance_ohm=rf_scaled,
            inception_angle=45.0,
            snr_db=200.0,
        )
        post = sample["post_fault_start"]
        f_star = sample["features_star"][:, post:]
        f_raw = sample["features_raw"][:, post:]
        # Post-fault RMS of Va*, V0*, Ia*, I0*
        star_rms[lid] = np.array([
            np.sqrt(np.mean(f_star[0] ** 2)),
            np.sqrt(np.mean(f_star[3] ** 2)),
            np.sqrt(np.mean(f_star[4] ** 2)),
            np.sqrt(np.mean(f_star[7] ** 2)),
        ])
        raw_v_rms[lid] = float(np.sqrt(np.mean(f_raw[0] ** 2)))

    # Raw voltages must differ massively (765 kV / 220 kV > 3.0x)
    assert raw_v_rms["L20"] / raw_v_rms["L05"] > 3.0

    # Dimensionless waveforms must align tightly across all corridors (< 15% relative diff)
    for target in ["L10", "L20"]:
        rel_err = np.abs(star_rms[target] - star_rms["L05"]) / np.maximum(star_rms["L05"], 1e-6)
        assert float(np.max(rel_err)) < 0.15, f"Similitude mismatch on {target}: {rel_err}"


def test_pino_zero_shot_forward_across_corridors():
    db_path = os.path.join(os.path.dirname(__file__), "..", "config", "line_database.json")
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)
    by_id = {item["id"]: LineParameters.from_dict(item) for item in db["lines"]}

    model = PINOFaultTwin(in_channels=8, hidden_channels=32, modes=8, num_layers=2, num_classes=11)
    model.eval()

    with torch.no_grad():
        for lid in ["L03", "L10", "L14", "L18", "L20"]:
            line = by_id[lid]
            gen = FaultDatasetGenerator(line, sampling_rate_hz=10000.0, window_samples=256)
            sample = gen.generate_sample(fault_type="ABG", location_ratio=0.45, resistance_ohm=12.0, snr_db=35.0)
            x = torch.from_numpy(sample["features_star"]).unsqueeze(0)
            out = model(x)
            assert out["logits"].shape == (1, 11)
            xi_pred = float(out["xi_f"].item())
            rho_pred = float(out["rho_f"].item())
            assert 0.0 <= xi_pred <= 1.0
            assert rho_pred >= 0.0
            x_km, rf_ohm = gen.transformer.inverse_transform_fault_params(xi_pred, rho_pred)
            assert 0.0 <= x_km <= line.length_km
            assert rf_ohm >= 0.0


if __name__ == "__main__":
    test_zero_shot_transfer_invariance()
    test_cross_corridor_dimensionless_waveform_alignment()
    test_pino_zero_shot_forward_across_corridors()
    print("Zero-shot invariance tests passed successfully!")
