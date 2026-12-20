# -*- coding: utf-8 -*-
"""
Fault Dataset Generator
Synthesizes balanced, physics-grounded transient datasets covering all 11 fault classes
(Normal + 10 fault types) across diverse line configurations, noise conditions, and impedances.
"""

import random
import numpy as np
from .line_parameters import LineParameters
from .emtp_transient_sim import EMTPTransientSimulator
from .similitude import SimilitudeTransformer


class FaultDatasetGenerator:
    FAULT_CLASSES = [
        "NORMAL", "AG", "BG", "CG",
        "AB", "BC", "CA",
        "ABG", "BCG", "CAG",
        "LLL"
    ]

    DEFAULT_PRE_FAULT_SAMPLES = 176   # 17.6 ms pre-fault reference at 10 kHz
    DEFAULT_POST_FAULT_SAMPLES = 80   # 8.0 ms post-fault buffer wait at 10 kHz (sub-half-cycle)

    def __init__(
        self,
        line_params: LineParameters,
        sampling_rate_hz: float = None,
        window_samples: int = None,
        pre_fault_window_samples: int = None,
        post_fault_window_samples: int = None,
        config: dict = None,
        include_raw: bool = True
    ):
        self.line = line_params
        self.config = config or {}
        self.include_raw = bool(include_raw)

        sys_cfg = self.config.get("system", self.config)
        data_cfg = self.config.get("data_generation", self.config)

        self.fs = float(
            sampling_rate_hz if sampling_rate_hz is not None
            else sys_cfg.get("sampling_rate_hz", 10000.0)
        )
        self.window_samples = int(
            window_samples if window_samples is not None
            else sys_cfg.get("window_samples", 256)
        )

        # Rolling protection buffer geometry: [k_arrival - pre : k_arrival + post]
        if pre_fault_window_samples is not None and post_fault_window_samples is not None:
            self.pre_fault_window_samples = int(pre_fault_window_samples)
            self.post_fault_window_samples = int(post_fault_window_samples)
            self.window_samples = self.pre_fault_window_samples + self.post_fault_window_samples
        elif post_fault_window_samples is not None:
            self.post_fault_window_samples = int(post_fault_window_samples)
            self.pre_fault_window_samples = max(0, self.window_samples - self.post_fault_window_samples)
        elif pre_fault_window_samples is not None:
            self.pre_fault_window_samples = int(pre_fault_window_samples)
            self.post_fault_window_samples = max(1, self.window_samples - self.pre_fault_window_samples)
        else:
            cfg_pre = sys_cfg.get("pre_fault_window_samples", None)
            cfg_post = sys_cfg.get("post_fault_window_samples", None)
            if cfg_pre is not None and cfg_post is not None and (int(cfg_pre) + int(cfg_post) == self.window_samples):
                self.pre_fault_window_samples = int(cfg_pre)
                self.post_fault_window_samples = int(cfg_post)
            elif cfg_post is not None:
                self.post_fault_window_samples = min(int(cfg_post), self.window_samples - 1)
                self.pre_fault_window_samples = self.window_samples - self.post_fault_window_samples
            else:
                self.post_fault_window_samples = min(self.DEFAULT_POST_FAULT_SAMPLES, self.window_samples - 1)
                self.pre_fault_window_samples = self.window_samples - self.post_fault_window_samples

        # Post-fault rolling buffer wait duration in milliseconds (for IEC 61850 chronogram consistency)
        self.post_fault_buffer_ms = (self.post_fault_window_samples / self.fs) * 1000.0

        # Parameter sampling ranges loaded from config with physics-consistent defaults
        rf_rng = data_cfg.get("fault_resistance_range_ohm", [0.1, 500.0])
        snr_rng = data_cfg.get("noise_snr_db_range", [20.0, 50.0])
        loc_rng = data_cfg.get("fault_location_ratio_range", [0.05, 0.95])
        inc_rng = data_cfg.get("fault_inception_angle_deg", [0.0, 360.0])

        self.rf_range = (float(rf_rng[0]), float(rf_rng[1]))
        self.snr_range = (float(snr_rng[0]), float(snr_rng[1]))
        self.location_range = (float(loc_rng[0]), float(loc_rng[1]))
        self.inception_range = (float(inc_rng[0]), float(inc_rng[1]))

        self.sim = EMTPTransientSimulator(self.line, sampling_rate_hz=self.fs)
        self.transformer = SimilitudeTransformer(self.line)

    def extract_window(self, raw: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Extracts the fixed-length rolling protection window aligned to local fault arrival
        (k_trigger = raw['arrival_sample']) so every line has identical pre/post-fault buffer geometry.
        """
        v_raw = raw["voltage_abc"]
        i_raw = raw["current_abc"]
        t_raw = raw["time"]

        k_trigger = int(raw.get("arrival_sample", self.sim.fault_sample))
        start_idx = max(0, k_trigger - self.pre_fault_window_samples)
        end_idx = start_idx + self.window_samples

        if end_idx > v_raw.shape[1]:
            pad_len = end_idx - v_raw.shape[1]
            v_win = np.pad(v_raw[:, start_idx:], ((0, 0), (0, pad_len)), mode="edge")
            i_win = np.pad(i_raw[:, start_idx:], ((0, 0), (0, pad_len)), mode="edge")
            t_win = np.pad(t_raw[start_idx:], (0, pad_len), mode="edge")
        else:
            v_win = v_raw[:, start_idx:end_idx]
            i_win = i_raw[:, start_idx:end_idx]
            t_win = t_raw[start_idx:end_idx]

        return v_win, i_win, t_win

    def generate_sample(
        self,
        fault_type: str = None,
        location_ratio: float = None,
        resistance_ohm: float = None,
        inception_angle: float = None,
        snr_db: float = None,
        include_raw: bool = None
    ) -> dict:
        """
        Generates a single simulated sample transformed into 8-channel dimensionless representation
        (and optionally raw 8-channel physical waveforms in V and A for baseline benchmarking).
        """
        if fault_type is None:
            fault_type = random.choice(self.FAULT_CLASSES)

        ft_upper = fault_type.upper().strip()
        if ft_upper in ("NORMAL", "NO_FAULT", "NONE"):
            xi = 0.0
            rf = 0.0
            inc_ang = inception_angle if inception_angle is not None else random.uniform(*self.inception_range)
        else:
            xi = float(location_ratio) if location_ratio is not None else random.uniform(*self.location_range)
            if resistance_ohm is not None:
                rf = float(resistance_ohm)
            else:
                # Log-uniform sampling across configured fault resistance range (e.g. 0.1 to 500 Ohm)
                rf_lo = max(1e-3, self.rf_range[0])
                rf_hi = max(rf_lo * 1.01, self.rf_range[1])
                rf = float(np.exp(random.uniform(np.log(rf_lo), np.log(rf_hi))))
            inc_ang = float(inception_angle) if inception_angle is not None else random.uniform(*self.inception_range)

        if snr_db is None:
            snr_db = random.uniform(*self.snr_range)

        raw = self.sim.simulate(
            fault_type=fault_type,
            fault_location_ratio=xi,
            fault_resistance_ohm=rf,
            inception_angle_deg=inc_ang,
            snr_db=snr_db
        )

        v_win, i_win, t_win = self.extract_window(raw)

        # Dimensionless transformation via Buckingham Pi Similitude Transformer
        v_star, i_star, tau = self.transformer.forward_transform(v_win, i_win, t_win)
        xi_f, rho_f = self.transformer.forward_transform_fault_params(raw["x_f_km"], raw["r_f_ohm"])

        # Explicit Zero-Sequence Feature Injection:
        # v0* = (va* + vb* + vc*) / 3.0, i0* = (ia* + ib* + ic*) / 3.0
        v0_star = np.mean(v_star, axis=0, keepdims=True)  # (1, N)
        i0_star = np.mean(i_star, axis=0, keepdims=True)  # (1, N)

        # Combined 8-channel dimensionless array: [va*, vb*, vc*, v0*, ia*, ib*, ic*, i0*] (8, N)
        combined_star = np.concatenate([v_star, v0_star, i_star, i0_star], axis=0)

        sample = {
            "features_star": combined_star.astype(np.float32),  # (8, N)
            "class_id": int(raw["fault_class_id"]),
            "fault_type": raw["fault_type"],
            "xi_f": float(xi_f),
            "rho_f": float(rho_f),
            "x_f_km": float(raw["x_f_km"]),
            "r_f_ohm": float(raw["r_f_ohm"]),
            "is_hif": bool(raw["is_hif"]),
            "post_fault_start": int(self.pre_fault_window_samples),
            "post_fault_start_idx": int(self.pre_fault_window_samples),
            "line_name": self.line.name,
            "voltage_kv": self.line.voltage_kv,
            "length_km": self.line.length_km,
            "tau": tau.astype(np.float32),
        }

        want_raw = self.include_raw if include_raw is None else bool(include_raw)
        if want_raw:
            v0_raw = np.mean(v_win, axis=0, keepdims=True)
            i0_raw = np.mean(i_win, axis=0, keepdims=True)
            combined_raw = np.concatenate([v_win, v0_raw, i_win, i0_raw], axis=0)
            sample["features_raw"] = combined_raw.astype(np.float32)  # (8, N) in [V, A]

        return sample

    def generate_batch(self, count: int, include_raw: bool = None) -> list[dict]:
        samples = []
        for _ in range(count):
            samples.append(self.generate_sample(include_raw=include_raw))
        return samples
