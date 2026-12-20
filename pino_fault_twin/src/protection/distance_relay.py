# -*- coding: utf-8 -*-
"""
Numerical Distance Relay Emulation (Mho and Adaptive Quadrilateral Characteristics)
Calculates apparent impedance (Z_app), zero-sequence current compensation (k_0),
evaluates Zone 1, Zone 2, and Zone 3 reach, detects under-reach / over-reach,
and computes PINO-assisted adaptive Zone 1 quadrilateral reach settings.
"""

import math
import numpy as np
from ..physics.line_parameters import LineParameters


class DistanceRelay:
    NO_FAULT_TYPES = ("NORMAL", "NO_FAULT", "NONE")

    def __init__(
        self,
        line_params: LineParameters,
        zone1_reach_percent: float = 80.0,
        zone2_reach_percent: float = 120.0,
        zone3_reach_percent: float = 150.0
    ):
        self.line = line_params
        self.z1_line = self.line.z1  # Complex total positive-sequence impedance
        self.k0 = self.line.k0       # Zero-sequence current compensation factor

        # Zone reach percentages and ratios
        self.zone1_reach_percent = float(zone1_reach_percent)
        self.zone2_reach_percent = float(zone2_reach_percent)
        self.zone3_reach_percent = float(zone3_reach_percent)

        self.zone1_reach_ratio = self.zone1_reach_percent / 100.0
        self.zone2_reach_ratio = self.zone2_reach_percent / 100.0
        self.zone3_reach_ratio = self.zone3_reach_percent / 100.0

        # Complex zone reach settings
        self.z_set1 = self.zone1_reach_ratio * self.z1_line
        self.z_set2 = self.zone2_reach_ratio * self.z1_line
        self.z_set3 = self.zone3_reach_ratio * self.z1_line

        self.reach_z1 = abs(self.z_set1)
        self.reach_z2 = abs(self.z_set2)
        self.reach_z3 = abs(self.z_set3)
        self.line_angle = math.atan2(self.z1_line.imag, self.z1_line.real)

    def compute_apparent_impedance(
        self,
        v_a: complex, v_b: complex, v_c: complex,
        i_a: complex, i_b: complex, i_c: complex,
        fault_type: str = "AG"
    ) -> complex:
        """
        Computes apparent loop impedance using classical numerical distance relay equations:
          - Ground elements (AG, BG, CG, HIF): V_phi / (I_phi + 3 * k_0 * I_0)
          - Phase-to-phase elements (AB/ABG, BC/BCG, CA/CAG): (V_p1 - V_p2) / (I_p1 - I_p2)
          - Three-phase elements (LLL, ABC, ABCG, 3P): V_a / I_a
        """
        ft = fault_type.upper().strip()
        i_0 = (i_a + i_b + i_c) / 3.0

        if ft in ("AG", "HIF", "NORMAL", "NO_FAULT", "NONE"):
            denom = i_a + self.k0 * (3.0 * i_0)
            return v_a / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)
        elif ft == "BG":
            denom = i_b + self.k0 * (3.0 * i_0)
            return v_b / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)
        elif ft == "CG":
            denom = i_c + self.k0 * (3.0 * i_0)
            return v_c / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)
        elif ft in ("AB", "ABG"):
            denom = i_a - i_b
            return (v_a - v_b) / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)
        elif ft in ("BC", "BCG"):
            denom = i_b - i_c
            return (v_b - v_c) / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)
        elif ft in ("CA", "CAG"):
            denom = i_c - i_a
            return (v_c - v_a) / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)
        else:  # Three-phase symmetrical (LLL, ABC, ABCG, 3P)
            denom = i_a
            return v_a / denom if abs(denom) > 1e-4 else complex(9999.0, 9999.0)

    def synthesize_apparent_impedance(
        self,
        true_location_ratio: float,
        fault_resistance: float,
        fault_type: str = "AG"
    ) -> complex:
        """
        Synthesizes analytical apparent loop impedance Z_app for a fault at fractional
        distance xi with fault resistance R_f, accounting for the active relay loop:
          - Ground faults (AG, BG, CG, HIF):
              Z_app = xi * Z_1 + R_f / (1 + k_0)
              (single-end ground-loop with zero-sequence compensation I_phi + 3*k_0*I_0)
          - Pure phase-to-phase faults (AB, BC, CA):
              Z_app = xi * Z_1 + R_f / 2
              (phase-loop current I_p1 - I_p2 = 2 * I_fault)
          - Double-line-to-ground (ABG, BCG, CAG) and three-phase (LLL, ABC, ABCG, 3P):
              Z_app = xi * Z_1 + R_f
              (phase-loop apparent impedance with per-phase fault resistance R_f)
          - Healthy / NORMAL:
              Z_app = 9999 + j9999 Ohm (outside all trip zones)
        """
        ft = fault_type.upper().strip()
        xi = float(true_location_ratio)
        rf = max(0.0, float(fault_resistance))

        if not ft or ft in self.NO_FAULT_TYPES:
            return complex(9999.0, 9999.0)

        if ft in ("AG", "BG", "CG", "HIF"):
            # Ground-loop apparent impedance with complex k0 factor
            return xi * self.z1_line + (rf / (1.0 + self.k0))
        elif ft in ("AB", "BC", "CA"):
            # Phase-to-phase loop: (V_p1 - V_p2) / (I_p1 - I_p2) with I_p2 = -I_p1
            return xi * self.z1_line + 0.5 * rf
        elif ft in ("ABG", "BCG", "CAG"):
            # Double-line-to-ground phase loop with fault resistance per faulted phase
            return xi * self.z1_line + rf
        else:
            # Symmetrical three-phase loop (LLL, ABC, ABCG, 3P)
            return xi * self.z1_line + rf

    def evaluate_mho_trip(self, z_app: complex) -> dict:
        """
        Evaluates whether apparent impedance falls inside Mho circular characteristics:
          |Z_app - Z_set / 2| <= |Z_set / 2|
        """
        def in_mho(z_meas: complex, z_reach: complex) -> bool:
            center = z_reach / 2.0
            radius = abs(z_reach) / 2.0
            return abs(z_meas - center) <= radius

        trip_z1 = in_mho(z_app, self.z_set1)
        trip_z2 = in_mho(z_app, self.z_set2)
        trip_z3 = in_mho(z_app, self.z_set3)

        zone = 0
        trip_time_s = None
        if trip_z1:
            zone = 1
            trip_time_s = 0.020  # Instantaneous Zone 1 (~1 cycle at 50 Hz)
        elif trip_z2:
            zone = 2
            trip_time_s = 0.300  # Zone 2 time delay (300 ms)
        elif trip_z3:
            zone = 3
            trip_time_s = 0.600  # Zone 3 backup time delay (600 ms)

        return {
            "z_app_ohm": z_app,
            "r_app": z_app.real,
            "x_app": z_app.imag,
            "trip": (zone > 0),
            "zone": zone,
            "trip_time_s": trip_time_s,
            "trip_z1": trip_z1,
            "trip_z2": trip_z2,
            "trip_z3": trip_z3,
        }

    def check_under_reach(
        self,
        true_location_ratio: float,
        fault_resistance: float,
        fault_type: str = "AG"
    ) -> bool:
        """
        Determines whether fault resistance causes Zone 1 Mho Under-Reach:
        a fault occurring inside Zone 1 (true_location_ratio <= self.zone1_reach_ratio)
        fails to trip Zone 1 instantaneously because R_f shifts Z_app outside the Mho circle.
        """
        ft = fault_type.upper().strip()
        if not ft or ft in self.NO_FAULT_TYPES:
            return False

        z_app = self.synthesize_apparent_impedance(
            true_location_ratio=true_location_ratio,
            fault_resistance=fault_resistance,
            fault_type=ft
        )
        res = self.evaluate_mho_trip(z_app)

        should_trip_z1 = (float(true_location_ratio) <= self.zone1_reach_ratio)
        did_trip_z1 = res["trip_z1"]

        return bool(should_trip_z1 and not did_trip_z1)

    def compute_adaptive_zone1_reach(
        self,
        estimated_rf_ohm: float,
        safety_margin: float = 0.05
    ) -> dict:
        """
        Computes physically sound PINO-assisted adaptive Zone 1 quadrilateral reach settings.

        Key protection principle:
          - Reactive reach X is strictly fixed at zone1_reach_ratio * X_line to guarantee
            ZERO Zone 1 over-reach into adjacent line sections beyond the remote bus.
          - Resistive reach blinder is dynamically extended along the R-axis based on the
            PINO-estimated fault resistance R_f (plus safety_margin), tilted parallel to
            the protected line impedance angle.

        Args:
            estimated_rf_ohm: PINO-estimated fault resistance [Ohm].
            safety_margin: Fractional security margin on resistive reach (default 0.05 = 5%).

        Returns:
            dict with adaptive quadrilateral and reference Mho parameters.
        """
        rf_est = max(0.0, float(estimated_rf_ohm))
        margin = max(0.0, float(safety_margin))

        # Reactive reach strictly pinned to Zone 1 line reactance (prevents over-reach)
        x_reach = self.z_set1.imag
        r_line_z1 = self.z_set1.real

        # Minimum resistive blinder retains clean bolted-fault coverage when R_f ~ 0
        min_r_blinder = max(2.0, 0.15 * self.reach_z1)
        r_blinder = max(min_r_blinder, rf_est * (1.0 + margin))

        # Top-right corner: right blinder runs parallel to line vector Z_line
        r_reach = r_line_z1 + r_blinder
        # Top-left corner: slight Q2 tilt (~100 deg) for CT phase-angle error tolerance
        r_left = -0.15 * x_reach

        quad_vertices = [
            (0.0, 0.0),
            (r_blinder, 0.0),
            (r_reach, x_reach),
            (r_left, x_reach),
        ]

        z_corner = complex(r_reach, x_reach)

        return {
            "zone1_reach_ratio": self.zone1_reach_ratio,
            "x_reach_ohm": x_reach,
            "r_line_z1_ohm": r_line_z1,
            "r_blinder_ohm": r_blinder,
            "r_reach_ohm": r_reach,
            "r_left_ohm": r_left,
            "estimated_rf_ohm": rf_est,
            "safety_margin": margin,
            "mho_reach_ohm": self.reach_z1,
            "adaptive_reach_mag_ohm": abs(z_corner),
            "quad_vertices": quad_vertices,
        }

    def evaluate_adaptive_quad_trip(
        self,
        z_app: complex,
        adaptive_settings: dict
    ) -> bool:
        """
        Evaluates whether apparent impedance Z_app lies within the adaptive Zone 1
        quadrilateral characteristic returned by compute_adaptive_zone1_reach().
        """
        r = z_app.real
        x = z_app.imag

        x_reach = adaptive_settings["x_reach_ohm"]
        r_line_z1 = adaptive_settings["r_line_z1_ohm"]
        r_blinder = adaptive_settings["r_blinder_ohm"]
        r_left = adaptive_settings["r_left_ohm"]

        # 1. Strict reactive upper bound (prevents over-reach)
        if x > x_reach:
            return False

        # 2. Forward directional lower bound (-10 deg tilt permits slight k0 reactance dip on SLG)
        if x < -r * math.tan(math.radians(10.0)) or (r <= 0.0 and x <= 0.0):
            return False

        # 3. Right resistive blinder parallel to protected line vector
        x_pos = max(0.0, x)
        r_max_at_x = (r_line_z1 / max(x_reach, 1e-6)) * x_pos + r_blinder
        if r > r_max_at_x:
            return False

        # 4. Left inductive/directional blinder
        r_min_at_x = (r_left / max(x_reach, 1e-6)) * x_pos
        if r < r_min_at_x:
            return False

        return True
