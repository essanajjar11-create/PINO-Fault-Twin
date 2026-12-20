# -*- coding: utf-8 -*-
"""
High-Impedance Fault (HIF) Nonlinear Dynamic Arcing Model
Implements the coupled Habedank Mayr-Cassie differential equation for electric arc conductance:
  d(ln g_arc)/dt = (1 / theta) * ( (u_arc * i_arc) / (P_0 + U_c^2 * g_arc) - 1 )
Captures arc elongation, current-zero quenching shoulders, odd harmonic distortion (3rd, 5th),
and intermittent dielectric reignition dynamics across HV/EHV transmission voltages (132-765 kV).
"""

import math
import numpy as np


class MayrCassieArcModel:
    def __init__(
        self,
        theta_time_const: float = 0.35e-3,   # Thermal arc time constant (0.1 - 1.0 ms)
        p0_dissipation: float = 2500.0,      # Low-voltage baseline cooling power (W)
        g_min: float = 1e-6,                 # Minimum residual conductance (S)
        g_max: float = 10.0,                 # Maximum conducting state (S)
        reignition_voltage: float = 1200.0,  # Low-voltage breakdown threshold (V)
        cassie_voltage_ratio: float = 0.18,  # Steady-state arc voltage / V_peak (HV/EHV scaling)
        reignition_voltage_ratio: float = 0.22,  # Reignition threshold / V_peak
        mayr_power_ratio: float = 0.008      # Dimensionless Mayr power ratio P_0 / (V_peak^2 / R_g)
    ):
        self.theta = float(theta_time_const)
        self.p0 = float(p0_dissipation)
        self.g_min = float(g_min)
        self.g_max = float(g_max)
        self.reignition_voltage = float(reignition_voltage)
        self.cassie_voltage_ratio = float(cassie_voltage_ratio)
        self.reignition_voltage_ratio = float(reignition_voltage_ratio)
        self.mayr_power_ratio = float(mayr_power_ratio)

    def _resolve_arc_regime(self, v_max: float, r_ground: float, v_peak_ref: float = None):
        """
        Resolves scale-consistent Mayr-Cassie parameters for HV/EHV vs low-voltage inputs.
        """
        r_g = max(float(r_ground), 1.0)
        use_hv_scaling = (v_peak_ref is not None) or (v_max > 5.0 * self.reignition_voltage)
        if use_hv_scaling:
            v_ref = float(v_peak_ref) if (v_peak_ref is not None and v_peak_ref > 0.0) else max(v_max, 1.0)
            u_c = self.cassie_voltage_ratio * v_ref
            v_reign = self.reignition_voltage_ratio * v_ref
            p0_eff = self.mayr_power_ratio * (v_ref ** 2) / r_g
            g_min_eff = max(self.g_min, 1e-4 / r_g)
            g_max_eff = min(self.g_max, 20.0 / r_g)
            g_init = max(g_min_eff, 5e-3 / r_g)
            g_reign_thresh = 0.05 / r_g
            g_reign_jump = 0.08 / r_g
        else:
            u_c = 0.0
            v_reign = self.reignition_voltage
            p0_eff = self.p0
            g_min_eff = self.g_min
            g_max_eff = self.g_max
            g_init = max(g_min_eff, 1e-4)
            g_reign_thresh = 1e-3
            g_reign_jump = 5e-3
        return r_g, u_c, v_reign, p0_eff, g_min_eff, g_max_eff, g_init, g_reign_thresh, g_reign_jump

    def simulate_arc(
        self,
        v_applied: np.ndarray,
        dt: float,
        r_ground: float = 150.0,
        v_peak_ref: float = None,
        r_loop: float = 0.0,
        l_loop: float = 0.0
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Simulates nonlinear dynamic arcing over an entire transient voltage waveform.
        Supports optional series fault-loop RL impedance (r_loop, l_loop) using
        unconditionally stable implicit backward Euler for current and exponential Euler for ln(g).

        Returns:
            i_arc: Arc current waveform [A]
            u_arc: Voltage drop across the arc [V]
            g_arc: Dynamic arc conductance [S]
        """
        v_arr = np.asarray(v_applied, dtype=np.float64)
        n_steps = len(v_arr)
        i_arc = np.zeros(n_steps, dtype=np.float64)
        u_arc = np.zeros(n_steps, dtype=np.float64)
        g_arc = np.zeros(n_steps, dtype=np.float64)

        if n_steps == 0:
            return i_arc, u_arc, g_arc

        v_max = float(np.max(np.abs(v_arr)))
        r_g, u_c, v_reign, p0_eff, g_min_eff, g_max_eff, g, g_rt, g_rj = self._resolve_arc_regime(
            v_max=v_max, r_ground=r_ground, v_peak_ref=v_peak_ref
        )

        dt_safe = max(float(dt), 1e-9)
        l_over_dt = float(l_loop) / dt_safe
        r_series = float(r_loop) + r_g
        u_c_sq = u_c * u_c
        inv_theta = 1.0 / max(self.theta, 1e-9)
        i_prev = 0.0

        for k in range(n_steps):
            v_k = float(v_arr[k])

            # Dielectric breakdown / reignition check when instantaneous voltage exceeds threshold
            if abs(v_k) >= v_reign and g < g_rt:
                g = max(g, g_rj)

            # Implicit backward Euler for RL + ground resistance + nonlinear arc conductance
            # (r_loop + r_ground + 1/g + l_loop/dt) * i_k = v_k + (l_loop/dt) * i_prev
            r_total = r_series + (1.0 / g) + l_over_dt
            i_k = (v_k + l_over_dt * i_prev) / r_total
            u_k = i_k / g

            i_arc[k] = i_k
            u_arc[k] = u_k
            g_arc[k] = g
            i_prev = i_k

            # Coupled Mayr-Cassie ODE in log-conductance space (guarantees g > 0 & numerical stability)
            p_inst = abs(u_k * i_k)
            p_diss = max(p0_eff + u_c_sq * g, 1e-12)
            rate = inv_theta * ((p_inst / p_diss) - 1.0)
            step = max(-5.0, min(5.0, dt_safe * rate))
            g = g * math.exp(step)
            if g < g_min_eff:
                g = g_min_eff
            elif g > g_max_eff:
                g = g_max_eff

        return i_arc, u_arc, g_arc

    def simulate_arc_coupled_2phase(
        self,
        v_app_1: np.ndarray,
        v_app_2: np.ndarray,
        dt: float,
        r_ground: float,
        r_self: float,
        l_self: float,
        r_mut: float,
        l_mut: float,
        v_peak_ref: float = None
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Simulates coupled 2-phase-to-ground (DLG: ABG/BCG/CAG) nonlinear arcing with
        exact self and mutual sequence RL impedance coupling.

        Returns:
            (i_arc_1, i_arc_2, u_arc_1, u_arc_2, g_arc_1, g_arc_2)
        """
        v1 = np.asarray(v_app_1, dtype=np.float64)
        v2 = np.asarray(v_app_2, dtype=np.float64)
        n_steps = len(v1)

        i1 = np.zeros(n_steps, dtype=np.float64)
        i2 = np.zeros(n_steps, dtype=np.float64)
        u1 = np.zeros(n_steps, dtype=np.float64)
        u2 = np.zeros(n_steps, dtype=np.float64)
        g1_arr = np.zeros(n_steps, dtype=np.float64)
        g2_arr = np.zeros(n_steps, dtype=np.float64)

        if n_steps == 0:
            return i1, i2, u1, u2, g1_arr, g2_arr

        v_max = max(float(np.max(np.abs(v1))), float(np.max(np.abs(v2))))
        r_g, u_c, v_reign, p0_eff, g_min_eff, g_max_eff, g_init, g_rt, g_rj = self._resolve_arc_regime(
            v_max=v_max, r_ground=r_ground, v_peak_ref=v_peak_ref
        )

        dt_safe = max(float(dt), 1e-9)
        ls_dt = float(l_self) / dt_safe
        lm_dt = float(l_mut) / dt_safe
        a12 = float(r_mut) + lm_dt
        r_base = float(r_self) + r_g + ls_dt
        u_c_sq = u_c * u_c
        inv_theta = 1.0 / max(self.theta, 1e-9)

        g1 = g_init
        g2 = g_init
        i1_prev = 0.0
        i2_prev = 0.0

        for k in range(n_steps):
            v1_k = float(v1[k])
            v2_k = float(v2[k])

            if abs(v1_k) >= v_reign and g1 < g_rt:
                g1 = max(g1, g_rj)
            if abs(v2_k) >= v_reign and g2 < g_rt:
                g2 = max(g2, g_rj)

            a11 = r_base + (1.0 / g1)
            a22 = r_base + (1.0 / g2)
            rhs1 = v1_k + ls_dt * i1_prev + lm_dt * i2_prev
            rhs2 = v2_k + lm_dt * i1_prev + ls_dt * i2_prev

            det = max(a11 * a22 - a12 * a12, 1e-12)
            i1_k = (a22 * rhs1 - a12 * rhs2) / det
            i2_k = (a11 * rhs2 - a12 * rhs1) / det
            u1_k = i1_k / g1
            u2_k = i2_k / g2

            i1[k] = i1_k
            i2[k] = i2_k
            u1[k] = u1_k
            u2[k] = u2_k
            g1_arr[k] = g1
            g2_arr[k] = g2
            i1_prev = i1_k
            i2_prev = i2_k

            p1 = abs(u1_k * i1_k)
            p2 = abs(u2_k * i2_k)
            rate1 = inv_theta * ((p1 / max(p0_eff + u_c_sq * g1, 1e-12)) - 1.0)
            rate2 = inv_theta * ((p2 / max(p0_eff + u_c_sq * g2, 1e-12)) - 1.0)

            g1 = g1 * math.exp(max(-5.0, min(5.0, dt_safe * rate1)))
            g2 = g2 * math.exp(max(-5.0, min(5.0, dt_safe * rate2)))
            g1 = max(g_min_eff, min(g_max_eff, g1))
            g2 = max(g_min_eff, min(g_max_eff, g2))

        return i1, i2, u1, u2, g1_arr, g2_arr

    def compute_arc_residual(
        self,
        u_arc_tensor,
        i_arc_tensor,
        g_arc_tensor,
        dt: float,
        p0: float = None,
        u_cassie: float = 0.0
    ):
        """
        PyTorch-compatible coupled Mayr-Cassie ODE residual for physics-informed training.
        """
        import torch

        dg_dt = (g_arc_tensor[:, 1:] - g_arc_tensor[:, :-1]) / max(float(dt), 1e-9)
        g_mid = 0.5 * (g_arc_tensor[:, 1:] + g_arc_tensor[:, :-1])
        p_inst = torch.abs(u_arc_tensor[:, :-1] * i_arc_tensor[:, :-1])

        p0_val = self.p0 if p0 is None else p0
        p_diss = torch.clamp(p0_val + (u_cassie ** 2) * g_mid, min=1e-8)
        target_dg_dt = (1.0 / self.theta) * g_mid * ((p_inst / p_diss) - 1.0)
        residual = dg_dt - target_dg_dt
        return torch.mean(torch.square(residual))
