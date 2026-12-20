# -*- coding: utf-8 -*-
"""
Script: run_live_demo.py
Interactive Live Demonstration of PINO Transmission Line Digital Twin:
  1. Simulates an incoming high-voltage transient event (supports all 11 classes incl. LLL & NORMAL)
  2. Streams every waveform sample through IEC 61850-9-2LE Process Bus SV pack/unpack
  3. Runs PINO inference in sub-cycle latency
  4. Pinpoints fault location (km and tower number) & fault resistance
  5. Issues IEC 61850 GOOSE trip ONLY on actual faults (NEVER trips on NORMAL!)
  6. Computes adaptive Zone 1 quadrilateral reach via DistanceRelay.compute_adaptive_zone1_reach()
  7. Generates visual waveform figure in results/live_demo_transient.png
"""

import argparse
import json
import os
import sys
import time

import numpy as np
import torch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from src.models.pino_fault_twin import PINOFaultTwin
from src.physics.emtp_transient_sim import EMTPTransientSimulator
from src.physics.fault_generator import FaultDatasetGenerator
from src.physics.line_parameters import LineParameters
from src.physics.similitude import SimilitudeTransformer
from src.protection.distance_relay import DistanceRelay
from src.protection.iec61850_interface import IEC61850ProcessBusInterface
from src.utils.config_loader import load_config, set_global_seed
from src.utils.visualization import plot_transient_sample

SUPPORTED_FAULT_TYPES = [
    "NORMAL", "AG", "BG", "CG",
    "AB", "BC", "CA",
    "ABG", "BCG", "CAG",
    "LLL", "ABC", "ABCG", "HIF",
]


def safe_pad_window(v_win: np.ndarray, i_win: np.ndarray, t_win: np.ndarray, window_samples: int, dt: float):
    """Ensure extracted window strictly has length window_samples with edge padding if needed."""
    n = v_win.shape[1]
    if n >= window_samples:
        return v_win[:, :window_samples], i_win[:, :window_samples], t_win[:window_samples]
    pad = window_samples - n
    v_pad = np.pad(v_win, ((0, 0), (0, pad)), mode="edge")
    i_pad = np.pad(i_win, ((0, 0), (0, pad)), mode="edge")
    t_extra = t_win[-1] + dt * np.arange(1, pad + 1)
    t_pad = np.concatenate([t_win, t_extra])
    return v_pad, i_pad, t_pad


def main():
    parser = argparse.ArgumentParser(description="Live Real-Time Fault Diagnostic Demo")
    parser.add_argument("--config", type=str, default=None, help="Path to YAML config file")
    parser.add_argument("--line-id", type=str, default="L10", help="Line ID from database (e.g., L05, L10, L20)")
    parser.add_argument(
        "--fault-type",
        type=str,
        default="AG",
        help="Fault type (NORMAL, AG, BG, CG, AB, BC, CA, ABG, BCG, CAG, LLL; aliases: ABC, ABCG, HIF)",
    )
    parser.add_argument("--location-ratio", type=float, default=0.684, help="Fault location ratio [0.05 to 0.95]")
    parser.add_argument("--resistance-ohm", type=float, default=25.0, help="Fault resistance in Ohm")
    parser.add_argument("--inception-angle", type=float, default=45.0, help="Fault inception angle in degrees")
    parser.add_argument("--noise-snr", type=float, default=35.0, help="Measurement noise SNR in dB")
    parser.add_argument("--checkpoint", type=str, default=None, help="Path to trained PINO checkpoint")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    parser.add_argument("--device", type=str, default=None, help="Device: auto, cpu, or cuda")
    parser.add_argument("--allow-untrained", action="store_true", help="Allow running with untrained weights if checkpoint is missing")
    args = parser.parse_args()

    # 1. Load Configuration & Set Reproducible Seed
    cfg = load_config(args.config)
    sys_cfg = cfg.get("system", {})
    model_cfg = cfg.get("model", {})
    relay_cfg = cfg.get("protection_benchmark", {}).get("distance_relay", {})

    seed = int(args.seed if args.seed is not None else sys_cfg.get("random_seed", 42))
    set_global_seed(seed)

    fault_type = args.fault_type.upper().strip()
    if fault_type not in SUPPORTED_FAULT_TYPES:
        raise ValueError(
            f"Unsupported --fault-type '{args.fault_type}'. "
            f"Supported types: {', '.join(SUPPORTED_FAULT_TYPES)}"
        )

    # 2. Load Target Line (with loud warning if --line-id is invalid)
    db_path = os.path.join(PROJECT_ROOT, "config", "line_database.json")
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)

    valid_ids = [item["id"] for item in db["lines"]]
    line_data = next((item for item in db["lines"] if item["id"] == args.line_id), None)
    if line_data is None:
        print(
            f"[WARNING] Invalid --line-id '{args.line_id}'. Valid IDs: {', '.join(valid_ids)}. "
            f"Falling back to reference line L05."
        )
        line_data = next((item for item in db["lines"] if item["id"] == "L05"), db["lines"][0])

    line = LineParameters.from_dict(line_data)
    fs = float(sys_cfg.get("sampling_rate_hz", 10000.0))
    window_samples = int(sys_cfg.get("window_samples", 256))

    print("=" * 84)
    print("PINO DIGITAL TWIN - REAL-TIME TRANSMISSION LINE PROTECTION & DIAGNOSTICS")
    print(f"Target Line: {line.name} | Voltage: {line.voltage_kv:.0f} kV | Length: {line.length_km:.1f} km")
    print(f"Characteristic Impedance Z_c: {line.z_c:.2f} Ohm | Wave Speed: {line.v_wave_km_s:.1f} km/s")
    print("=" * 84)

    # 3. Simulate Incoming Transient Event & Extract Protection Rolling Window
    gen = FaultDatasetGenerator(line, config=cfg, include_raw=True)
    sim = gen.sim
    if fault_type == "NORMAL":
        print(f"\n[EVENT] Operating Condition: NORMAL (Healthy Line) | SNR: {args.noise_snr:.1f} dB")
    else:
        print(
            f"\n[EVENT] Injected Fault: {fault_type} at ratio {args.location_ratio * 100:.1f}% "
            f"({args.location_ratio * line.length_km:.1f} km)"
        )
        print(
            f"[EVENT] Fault Resistance: {args.resistance_ohm:.1f} Ohm | "
            f"Inception Angle: {args.inception_angle:.1f} deg | SNR: {args.noise_snr:.1f} dB"
        )

    raw = sim.simulate(
        fault_type=fault_type,
        fault_location_ratio=args.location_ratio,
        fault_resistance_ohm=args.resistance_ohm,
        inception_angle_deg=args.inception_angle,
        snr_db=args.noise_snr,
    )

    v_win, i_win, t_win = gen.extract_window(raw)
    v_win, i_win, t_win = safe_pad_window(v_win, i_win, t_win, window_samples, dt=1.0 / fs)

    # 4. Stream Window through IEC 61850-9-2LE Sampled Values (SV) Process Bus BEFORE Inference
    pbus = IEC61850ProcessBusInterface()
    v_sv = np.zeros_like(v_win, dtype=np.float64)
    i_sv = np.zeros_like(i_win, dtype=np.float64)
    sv_frames_packed = 0

    t_sv0 = time.perf_counter()
    for k in range(window_samples):
        frame = pbus.pack_sv_frame(
            float(v_win[0, k]), float(v_win[1, k]), float(v_win[2, k]),
            float(i_win[0, k]), float(i_win[1, k]), float(i_win[2, k]),
            quality=0,
        )
        unpacked = pbus.unpack_sv_frame(frame)
        v_sv[0, k], v_sv[1, k], v_sv[2, k] = unpacked["voltages"]
        i_sv[0, k], i_sv[1, k], i_sv[2, k] = unpacked["currents"]
        sv_frames_packed += 1
    sv_stream_ms = (time.perf_counter() - t_sv0) * 1000.0
    print(f"[IEC 61850-9-2LE] Streamed {sv_frames_packed} SV frames (50 B/frame) in {sv_stream_ms:.2f} ms")

    # 5. Dimensionless Buckingham Pi Similitude Transform with Zero-Sequence Injection
    trans = SimilitudeTransformer(line)
    v_star, i_star, _ = trans.forward_transform(v_sv, i_sv, t_win)
    v0_star = np.mean(v_star, axis=0, keepdims=True)
    i0_star = np.mean(i_star, axis=0, keepdims=True)
    feat_star = np.concatenate([v_star, v0_star, i_star, i0_star], axis=0).astype(np.float32)

    # 6. Load Trained PINO Model & Run Sub-Cycle Inference
    dev_cfg = args.device if args.device is not None else str(sys_cfg.get("device", "auto"))
    device = torch.device("cuda" if (dev_cfg == "auto" and torch.cuda.is_available()) else ("cpu" if dev_cfg == "auto" else dev_cfg))

    model = PINOFaultTwin(
        in_channels=int(model_cfg.get("in_channels", 8)),
        hidden_channels=int(model_cfg.get("hidden_channels", 64)),
        modes=int(model_cfg.get("modes", 16)),
        num_layers=int(model_cfg.get("num_layers", 4)),
        num_classes=int(model_cfg.get("num_classes", 11)),
        dropout=float(model_cfg.get("dropout", 0.05)),
    ).to(device)

    ckpt_path = args.checkpoint or os.path.join(PROJECT_ROOT, "checkpoints", "best_pino_twin.pt")
    if os.path.exists(ckpt_path):
        ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state_dict"])
    elif args.allow_untrained:
        print(f"[WARNING] Checkpoint '{ckpt_path}' NOT FOUND! Running with UNTRAINED weights (--allow-untrained).")
    else:
        raise FileNotFoundError(
            f"Trained PINO checkpoint not found at '{ckpt_path}'. "
            f"Run scripts/run_training.py first (or pass --allow-untrained)."
        )

    model.eval()
    x_tensor = torch.from_numpy(feat_star).unsqueeze(0).to(device)

    # Warm-up pass for stable CPU/GPU latency measurement
    with torch.no_grad():
        _ = model(x_tensor)

    t0 = time.perf_counter()
    with torch.no_grad():
        out = model(x_tensor)
    latency_ms = (time.perf_counter() - t0) * 1000.0

    probs = torch.softmax(out["logits"], dim=-1).squeeze(0).cpu().numpy()
    pred_class_id = int(np.argmax(probs))
    pred_conf_pct = float(probs[pred_class_id] * 100.0)
    pred_fault_type = sim.id_to_fault_type(pred_class_id)
    pred_xi = float(out["xi_f"].item())
    pred_rho = float(out["rho_f"].item())

    pred_x_km, pred_rf_ohm = trans.inverse_transform_fault_params(pred_xi, pred_rho)

    # Distance Relay configured from default_config.yaml
    relay = DistanceRelay(
        line,
        zone1_reach_percent=float(relay_cfg.get("zone1_reach_percent", 80.0)),
        zone2_reach_percent=float(relay_cfg.get("zone2_reach_percent", 120.0)),
        zone3_reach_percent=float(relay_cfg.get("zone3_reach_percent", 150.0)),
    )

    print("\n" + "=" * 84)
    print("DIAGNOSTIC RESULTS FROM PINO DIGITAL TWIN")
    print("=" * 84)
    print(f"Classification Result:      {pred_fault_type} ({pred_conf_pct:.2f}% confidence) | Ground Truth: {raw['fault_type']}")
    print(f"Post-Fault Buffer Wait:     {gen.post_fault_buffer_ms:.2f} ms ({gen.post_fault_window_samples} samples @ {fs/1000:.0f} kHz)")
    print(f"AI Inference Latency:       {latency_ms:.2f} ms  (<< 20 ms 1-cycle protection window)")

    if pred_fault_type == "NORMAL":
        print("Estimated Fault Location:   N/A (Healthy Line — No Fault Present)")
        print("Estimated Fault Resistance: N/A (Healthy Line)")
        print("=" * 84)
        print("\n[IEC 61850 SUBSTATION INTEGRATION]")
        print("  Line State:      HEALTHY / NO-FAULT")
        print("  GOOSE Action:    NO TRIP ISSUED (Healthy line protection guard active)")
        print(f"  Published Trips: {len(pbus.published_goose)}")
        plot_loc_km = 0.0
    else:
        tower_span_km = 0.350
        estimated_tower = int(round(pred_x_km / tower_span_km))
        true_tower = int(round(raw["x_f_km"] / tower_span_km))
        error_km = abs(pred_x_km - raw["x_f_km"])
        error_percent = (error_km / line.length_km) * 100.0

        print(f"Estimated Fault Location:   {pred_x_km:.2f} km (Ground Truth: {raw['x_f_km']:.2f} km)")
        print(f"Localization Absolute Error:{error_km:.3f} km ({error_percent:.2f}% of line length)")
        print(f"Estimated Tower Number:     Tower #{estimated_tower} (Ground Truth: Tower #{true_tower})")
        print(f"Estimated Fault Resistance: {pred_rf_ohm:.1f} Ohm (Ground Truth: {raw['r_f_ohm']:.1f} Ohm)")
        print("=" * 84)

        relay_zone = 1 if pred_xi <= relay.zone1_reach_ratio else 2
        goose = pbus.publish_goose_trip(
            fault_type=pred_fault_type,
            fault_location_km=pred_x_km,
            latency_ms=latency_ms,
            relay_zone=relay_zone,
        )

        # Physically grounded PINO adaptive Zone 1 quadrilateral reach (reactive reach strictly pinned!)
        adaptive_z1 = relay.compute_adaptive_zone1_reach(estimated_rf_ohm=pred_rf_ohm, safety_margin=0.05)

        print("\n[IEC 61850 SUBSTATION INTEGRATION]")
        print(f"  GOOSE Event:     {goose['event']}")
        print(f"  Command Status:  {goose['status']}")
        print(f"  Relay Action:    Trip Zone {goose['relay_zone']} Breaker (Published Trips: {len(pbus.published_goose)})")
        print(f"  Trip Latency:    {goose['trip_latency_ms']:.2f} ms (Buffer + AI: {gen.post_fault_buffer_ms + latency_ms:.2f} ms)")
        print("\n[ADAPTIVE DISTANCE RELAY ZONE 1 COORDINATION]")
        print(f"  Conventional Mho Zone 1 ({relay.zone1_reach_percent:.0f}%): |Z_set,1| = {adaptive_z1['mho_reach_ohm']:.2f} Ohm")
        print(f"  Adaptive Quad Reactive Reach (Pinned):  X_reach  = {adaptive_z1['x_reach_ohm']:.2f} Ohm (Zero Over-Reach)")
        print(f"  Adaptive Quad Resistive Blinder:        R_blind  = {adaptive_z1['r_blinder_ohm']:.2f} Ohm (R_reach = {adaptive_z1['r_reach_ohm']:.2f} Ohm)")
        print(f"  Adaptive Corner Reach Magnitude:        |Z_adapt|= {adaptive_z1['adaptive_reach_mag_ohm']:.2f} Ohm")
        plot_loc_km = pred_x_km

    # 7. Plot and save transient waveform (with V0 and I0)
    res_dir = os.path.join(PROJECT_ROOT, "results")
    os.makedirs(res_dir, exist_ok=True)
    plot_path = os.path.join(res_dir, "live_demo_transient.png")
    t_rel_ms = (t_win - t_win[0]) * 1000.0
    plot_transient_sample(
        time_ms=t_rel_ms,
        v_abc=v_sv,
        i_abc=i_sv,
        fault_type=pred_fault_type,
        fault_location_km=plot_loc_km,
        v_0=np.mean(v_sv, axis=0),
        i_0=np.mean(i_sv, axis=0),
        save_path=plot_path,
    )
    print(f"\nSaved transient waveform visualization to: {plot_path}")


if __name__ == "__main__":
    main()
