# -*- coding: utf-8 -*-
"""
Traveling Wave Fault Locator (Bewley Lattice Benchmark)
Implements single-ended and double-ended wave arrival time fault distance calculations:
  Single-ended: x_f = (v_wave * delta_t_roundtrip) / 2
  Double-ended: x_f = (L + v_wave * (t_arrival_A - t_arrival_B)) / 2
Uses a high-pass Teager-Kaiser Energy Operator (TKEO) with physical round-trip dead-time
to robustly detect initial and reflected traveling wavefront arrivals.
"""

import math
import numpy as np
from ..physics.line_parameters import LineParameters


class TravelingWaveLocator:
    def __init__(self, line_params: LineParameters):
        self.line = line_params
        self.v_wave_km_s = self.line.v_wave_km_s
        self.length_km = self.line.length_km
        self.total_tau_s = self.length_km / self.v_wave_km_s

    def estimate_location_single_ended(
        self,
        wavefront_arrival_1_s: float,
        wavefront_arrival_2_s: float
    ) -> float:
        """
        Calculates fault distance from terminal using time interval between
        initial wave arrival and reflected wave arrival from the fault point:
          x_f = (v_wave * Delta_t) / 2
        Clamped to [0, L].
        """
        delta_t = float(wavefront_arrival_2_s) - float(wavefront_arrival_1_s)
        if delta_t <= 0.0:
            return 0.0
        x_f = (self.v_wave_km_s * delta_t) / 2.0
        return float(min(self.length_km, max(0.0, x_f)))

    def estimate_location_double_ended(
        self,
        wavefront_arrival_a_s: float,
        wavefront_arrival_b_s: float
    ) -> float:
        """
        Calculates fault distance from Terminal A using GPS-synchronized arrival times
        at Terminal A (t_a) and Terminal B (t_b):
          x_f = (L + v_wave * (t_a - t_b)) / 2
        Clamped to [0, L].
        """
        delta_t_ab = float(wavefront_arrival_a_s) - float(wavefront_arrival_b_s)
        x_f = 0.5 * (self.length_km + self.v_wave_km_s * delta_t_ab)
        return float(min(self.length_km, max(0.0, x_f)))

    @staticmethod
    def compute_tkeo_envelope(current_waveform: np.ndarray) -> np.ndarray:
        """
        Computes a sample-aligned high-pass Teager-Kaiser Energy Operator (TKEO)
        amplitude envelope for 1D (N,) or 2D (C, N) current waveforms.

        Steps:
          1. First-order discrete difference d[n] = x[n] - x[n-1] removes DC offset
             and strongly attenuates the 50/60 Hz fundamental component.
          2. TKEO psi[m] = d[m]^2 - d[m-1] * d[m+1] accentuates sharp wavefront edges.
          3. Amplitude envelope sqrt(max(0, psi)) keeps linear scaling with surge height.
        """
        arr = np.asarray(current_waveform, dtype=np.float64)
        if arr.ndim == 1:
            n = arr.shape[0]
            if n < 4:
                return np.zeros(n, dtype=np.float64)
            d = np.diff(arr)
            tkeo = d[1:-1] ** 2 - d[:-2] * d[2:]
            env = np.zeros(n, dtype=np.float64)
            env[2:n - 1] = np.sqrt(np.maximum(0.0, tkeo))
            return env
        elif arr.ndim == 2:
            n = arr.shape[1]
            if n < 4:
                return np.zeros(n, dtype=np.float64)
            d = np.diff(arr, axis=1)
            tkeo = d[:, 1:-1] ** 2 - d[:, :-2] * d[:, 2:]
            env = np.zeros(n, dtype=np.float64)
            env[2:n - 1] = np.max(np.sqrt(np.maximum(0.0, tkeo)), axis=0)
            return env
        else:
            raise ValueError(f"Expected 1D or 2D current waveform, got shape {arr.shape}")

    def detect_wavefront_samples(
        self,
        current_waveform: np.ndarray,
        dt: float,
        threshold: float = 0.25,
        min_sep_s: float = None,
        max_arrivals: int = 2
    ) -> list[float]:
        """
        Detects wavefront arrival times [s] using high-pass TKEO with a physically
        valid minimum separation (dead-time) between consecutive arrivals so that
        adjacent samples of the initial surge never trigger a false second arrival.

        Args:
            current_waveform: 1D (N,) or 2D (C, N) current signal.
            dt: Sampling interval [s].
            threshold: Normalized TKEO envelope peak threshold in (0, 1].
            min_sep_s: Minimum separation between arrivals [s]. Defaults to the
                       round-trip time for 5% of the line length (0.10 * L / v_wave).
            max_arrivals: Maximum number of wavefront arrivals to return (default 2).

        Returns:
            List of detected arrival times in seconds.
        """
        if dt <= 0.0:
            raise ValueError("Sampling interval dt must be positive.")

        env = self.compute_tkeo_envelope(current_waveform)
        n = len(env)
        if n < 4:
            return []

        max_env = float(np.max(env))
        if max_env <= 1e-12:
            return []

        norm_env = env / max_env

        # Default dead-time: 5% line round-trip time (2 * 0.05 * L / v_wave),
        # always at least 2 samples so adjacent samples of the same surge are skipped.
        if min_sep_s is None:
            min_sep_s = 0.05 * (2.0 * self.length_km / self.v_wave_km_s)
        min_sep_samples = max(2, int(math.ceil(max(0.0, float(min_sep_s)) / dt)))

        arrivals: list[float] = []
        last_idx = -min_sep_samples - 1

        for idx in range(2, n - 1):
            if idx - last_idx < min_sep_samples:
                continue
            if (
                norm_env[idx] > threshold
                and norm_env[idx] > norm_env[idx - 1]
                and norm_env[idx] >= norm_env[idx + 1]
            ):
                arrivals.append(idx * dt)
                last_idx = idx
                if len(arrivals) >= max_arrivals:
                    break

        return arrivals

    def locate_from_waveform(
        self,
        current_waveform: np.ndarray,
        dt: float,
        threshold: float = 0.25,
        min_sep_s: float = None
    ) -> float:
        """
        Single-ended convenience helper for benchmark evaluation:
        detects the initial fault surge and the strongest reflected wavefront arrival
        within the physically valid round-trip window [min_sep, 2 * L / v_wave],
        and estimates fault distance in km (clamped to [0, L]).
        """
        if dt <= 0.0:
            raise ValueError("Sampling interval dt must be positive.")

        env = self.compute_tkeo_envelope(current_waveform)
        n = len(env)
        if n < 4:
            return 0.0

        max_env = float(np.max(env))
        if max_env <= 1e-12:
            return 0.0

        norm_env = env / max_env

        eff_min_sep_s = (
            0.05 * (2.0 * self.length_km / self.v_wave_km_s)
            if min_sep_s is None
            else max(0.0, float(min_sep_s))
        )
        min_sep_samples = max(2, int(math.ceil(eff_min_sep_s / dt)))
        max_sep_samples = max(
            min_sep_samples + 1,
            int(math.ceil((2.0 * self.length_km / self.v_wave_km_s) / dt)) + 1
        )

        # Arrival 1: anchor around the global strongest wavefront surge so distant
        # pre-fault noise outliers cannot false-trigger; check one physical round-trip
        # window before k_max in case a constructive reflection slightly exceeded arrival 1.
        k_max = int(np.argmax(norm_env))
        first_thresh = max(float(threshold), 0.5)
        idx1 = k_max
        pre_start = max(2, k_max - max_sep_samples)
        pre_end = max(pre_start, k_max - min_sep_samples + 1)
        for idx in range(pre_start, pre_end):
            if (
                norm_env[idx] >= first_thresh
                and norm_env[idx] > norm_env[idx - 1]
                and norm_env[idx] >= norm_env[idx + 1]
            ):
                idx1 = idx
                break

        # Arrival 2: strongest local TKEO peak within physical round-trip window
        search_start = idx1 + min_sep_samples
        search_end = min(n - 1, idx1 + max_sep_samples + 1)

        best_idx = None
        best_val = 0.0
        for idx in range(search_start, search_end):
            if (
                norm_env[idx] > norm_env[idx - 1]
                and norm_env[idx] >= norm_env[idx + 1]
                and norm_env[idx] > best_val
            ):
                best_val = norm_env[idx]
                best_idx = idx

        if best_idx is None or best_val <= 1e-12:
            return 0.0

        return self.estimate_location_single_ended(idx1 * dt, best_idx * dt)
