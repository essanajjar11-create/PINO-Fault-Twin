# -*- coding: utf-8 -*-
"""Comprehensive unit tests for protection relays, traveling wave locator, and IEC 61850 interface."""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.physics.line_parameters import LineParameters
from src.protection.distance_relay import DistanceRelay
from src.protection.traveling_wave_relay import TravelingWaveLocator
from src.protection.iec61850_interface import IEC61850ProcessBusInterface


def _make_ref_line() -> LineParameters:
    return LineParameters(
        name="Test_220kV_150km",
        voltage_kv=220.0,
        length_km=150.0,
        r_ohm_per_km=0.072,
        l_mh_per_km=1.28,
        c_nf_per_km=9.20,
    )


def test_distance_relay_custom_zone1_and_fault_types():
    line = _make_ref_line()

    relay_70 = DistanceRelay(line, zone1_reach_percent=70.0)
    relay_80 = DistanceRelay(line, zone1_reach_percent=80.0)
    relay_85 = DistanceRelay(line, zone1_reach_percent=85.0)

    assert abs(relay_70.zone1_reach_ratio - 0.70) < 1e-9
    assert abs(relay_80.zone1_reach_ratio - 0.80) < 1e-9
    assert abs(relay_85.zone1_reach_ratio - 0.85) < 1e-9

    # Bolted fault at 75%: outside 70% reach (not Zone 1 under-reach, it is Zone 2),
    # inside 80% and 85% reach -> should trip Zone 1 cleanly.
    assert relay_70.check_under_reach(0.75, 0.0, fault_type="AG") is False
    assert relay_80.check_under_reach(0.75, 0.0, fault_type="AG") is False
    assert relay_85.check_under_reach(0.75, 0.0, fault_type="AG") is False

    # Fault at 83% with high resistance Rf=40 Ohm:
    # For 80% relay, 0.83 > 0.80 so it is outside Zone 1 (under_reach=False).
    # For 85% relay, 0.83 <= 0.85 so Rf=40 Ohm causes Zone 1 under-reach (True)!
    assert relay_80.check_under_reach(0.83, 40.0, fault_type="AG") is False
    assert relay_85.check_under_reach(0.83, 40.0, fault_type="AG") is True

    # NORMAL / NO_FAULT must NEVER report under-reach
    assert relay_80.check_under_reach(0.50, 100.0, fault_type="NORMAL") is False
    assert relay_80.check_under_reach(0.50, 100.0, fault_type="NO_FAULT") is False

    # Fault-type distinctness in apparent impedance:
    # Pure LL uses Rf/2, LLL uses Rf, AG uses Rf/(1+k0)
    z_ab = relay_80.synthesize_apparent_impedance(0.60, 30.0, fault_type="AB")
    z_lll = relay_80.synthesize_apparent_impedance(0.60, 30.0, fault_type="LLL")
    z_ag = relay_80.synthesize_apparent_impedance(0.60, 30.0, fault_type="AG")

    assert abs((z_lll.real - z_ab.real) - 15.0) < 1e-6
    assert abs(z_ag - z_lll) > 1.0


def test_distance_relay_adaptive_zone1_reach():
    line = _make_ref_line()
    relay = DistanceRelay(line, zone1_reach_percent=80.0)

    # Resistive fault inside Zone 1 (xi=0.72, Rf=45 Ohm) under-reaches conventional Mho
    assert relay.check_under_reach(0.72, 45.0, fault_type="AG") is True

    # PINO estimates Rf ~ 45 Ohm and computes adaptive Zone 1 quadrilateral
    adaptive = relay.compute_adaptive_zone1_reach(estimated_rf_ohm=45.0, safety_margin=0.05)

    # Reactive reach MUST remain strictly pinned at 80% of X_line (zero over-reach!)
    expected_x_reach = 0.80 * line.z1.imag
    assert abs(adaptive["x_reach_ohm"] - expected_x_reach) < 1e-6
    assert adaptive["r_blinder_ohm"] >= 45.0 * 1.05 - 1e-6

    # Internal resistive fault (xi=0.72, Rf=45 Ohm) MUST trip adaptive quad
    z_internal = relay.synthesize_apparent_impedance(0.72, 45.0, fault_type="AG")
    assert relay.evaluate_adaptive_quad_trip(z_internal, adaptive) is True

    # External bolted fault beyond Zone 1 (xi=0.86, Rf=0 Ohm) MUST NOT over-reach!
    z_external = relay.synthesize_apparent_impedance(0.86, 0.0, fault_type="AG")
    assert relay.evaluate_adaptive_quad_trip(z_external, adaptive) is False

    # Reverse fault MUST NOT trip
    assert relay.evaluate_adaptive_quad_trip(complex(-5.0, -10.0), adaptive) is False


def test_traveling_wave_locator_tkeo_and_double_ended():
    line = _make_ref_line()
    tw = TravelingWaveLocator(line)

    # 1. Exact double-ended localization at multiple positions + clamping
    for ratio in [0.0, 0.25, 0.50, 0.72, 1.0]:
        x_true = ratio * line.length_km
        t_a = x_true / line.v_wave_km_s
        t_b = (line.length_km - x_true) / line.v_wave_km_s
        x_est = tw.estimate_location_double_ended(t_a, t_b)
        assert abs(x_est - x_true) < 1e-6

    # Clamping outside [0, L]
    assert tw.estimate_location_double_ended(0.0, 1.0) == 0.0
    assert tw.estimate_location_double_ended(1.0, 0.0) == line.length_km

    # 2. High-pass TKEO + dead-time on synthetic two-surge signal (100 kHz)
    fs = 100000.0
    dt = 1.0 / fs
    n = 400
    t = np.arange(n) * dt
    # Fundamental 50 Hz load current + two sharp surges separated by exact 60% round-trip
    x_true = 0.60 * line.length_km
    delta_t_rt = 2.0 * x_true / line.v_wave_km_s
    k1 = 80
    k2 = int(round(k1 + delta_t_rt / dt))

    sig = 300.0 * np.sin(2.0 * np.pi * 50.0 * t)
    # Wide initial surge spanning 3 samples to ensure dead-time prevents adjacent double-trigger
    sig[k1:] += 1200.0 * np.exp(-np.arange(n - k1) / 4.0)
    sig[k2:] += 550.0 * np.exp(-np.arange(n - k2) / 4.0)

    env = tw.compute_tkeo_envelope(sig)
    assert env.shape == (n,)
    assert np.max(env) > 0.0

    # 2D multi-phase envelope also works
    env_3ph = tw.compute_tkeo_envelope(np.vstack([sig, -0.5 * sig, 0.2 * sig]))
    assert env_3ph.shape == (n,)

    arrivals = tw.detect_wavefront_samples(sig, dt=dt, threshold=0.20)
    assert len(arrivals) == 2
    min_sep = 0.05 * (2.0 * line.length_km / line.v_wave_km_s)
    assert (arrivals[1] - arrivals[0]) >= min_sep - dt

    x_est_single = tw.locate_from_waveform(sig, dt=dt, threshold=0.20)
    err_pct = abs(x_est_single - x_true) / line.length_km * 100.0
    assert err_pct < 2.0, f"Single-ended TW localization error too high: {err_pct:.2f}%"


def test_iec61850_sv_765kv_roundtrip_and_goose_normal_guard():
    pbus = IEC61850ProcessBusInterface()

    # 765 kV line-to-line RMS -> phase peak ~624.6 kV; extreme 3.5x transient peak ~2.186 MV
    v_peak_765 = (765e3 / np.sqrt(3.0)) * np.sqrt(2.0) * 3.5
    v_a, v_b, v_c = v_peak_765, -0.5 * v_peak_765, -0.5 * v_peak_765
    i_a, i_b, i_c = 18500.25, -9250.125, -9250.125
    qualities = (0x80000001, 0, 0x00000004, 0x80000000, 1, 0xFFFFFFFF)

    payload = pbus.pack_sv_frame(v_a, v_b, v_c, i_a, i_b, i_c, quality=qualities)
    assert len(payload) == pbus.SV_FRAME_SIZE == 50

    unpacked = pbus.unpack_sv_frame(payload)
    assert unpacked["sample_count"] == 1
    assert unpacked["qualities"] == qualities
    assert abs(unpacked["v_a"] - v_a) < 0.02   # 10 mV/LSB precision
    assert abs(unpacked["v_b"] - v_b) < 0.02
    assert abs(unpacked["v_c"] - v_c) < 0.02
    assert abs(unpacked["i_a"] - i_a) < 0.002  # 1 mA/LSB precision
    assert abs(unpacked["i_b"] - i_b) < 0.002
    assert abs(unpacked["i_c"] - i_c) < 0.002

    # Extreme overflow values must clamp safely without raising struct.error
    extreme_payload = pbus.pack_sv_frame(1e12, -1e12, 0.0, 1e12, -1e12, 0.0, quality=0)
    assert len(extreme_payload) == 50

    # GOOSE guard: NORMAL / NO_FAULT / NONE MUST NOT trip or append to published_goose
    for healthy in ("NORMAL", "normal", "NO_FAULT", "NONE", ""):
        res = pbus.publish_goose_trip(healthy, fault_location_km=12.0, latency_ms=3.5, relay_zone=1)
        assert res["trip_issued"] is False
        assert res["status"] == "BLOCKED_NO_FAULT"
        assert res["event"] == "NO_TRIP_HEALTHY_LINE"
        assert res["relay_zone"] == 0
    assert len(pbus.published_goose) == 0

    # Genuine fault MUST issue and log GOOSE trip
    trip = pbus.publish_goose_trip("AG", fault_location_km=88.4, latency_ms=3.8, relay_zone=1)
    assert trip["trip_issued"] is True
    assert trip["status"] == "ISSUED_CONFIRMED"
    assert trip["relay_zone"] == 1
    assert len(pbus.published_goose) == 1


if __name__ == "__main__":
    test_distance_relay_custom_zone1_and_fault_types()
    test_distance_relay_adaptive_zone1_reach()
    test_traveling_wave_locator_tkeo_and_double_ended()
    test_iec61850_sv_765kv_roundtrip_and_goose_normal_guard()
    print("All protection tests passed successfully!")
