# -*- coding: utf-8 -*-
"""
High-Fidelity Electromagnetic Transient Simulator (EMTP / Traveling Wave Benchmark)
Simulates continuous multi-phase wave propagation using Fortescue symmetrical components
(Z1, Z2, Z0 with IEEE SIR source scaling), Bewley lattice traveling-wave reflections,
exact RL DC-offset dynamics, and coupled Habedank Mayr-Cassie HIF arcing.
"""

import math
import numpy as np
from .line_parameters import LineParameters
from .hif_arc_model import MayrCassieArcModel

# Fortescue symmetrical-component complex operator a = exp(j * 2*pi/3)
_A = complex(-0.5, math.sqrt(3.0) / 2.0)
_A2 = complex(-0.5, -math.sqrt(3.0) / 2.0)


class EMTPTransientSimulator:
    def __init__(
        self,
        line_params: LineParameters,
        sampling_rate_hz: float = 10000.0,
        pre_fault_cycles: float = 2.0,
        post_fault_cycles: float = 2.0,
        sir: float = 0.5,
        source_xr_ratio: float = 10.0,
        load_ratio: float = 0.15,
        power_factor_deg: float = 18.0
    ):
        self.line = line_params
        self.fs = float(sampling_rate_hz)
        self.dt = 1.0 / self.fs
        self.f0 = self.line.frequency_hz
        self.omega = 2.0 * math.pi * self.f0

        self.sir = float(sir)
        self.source_xr_ratio = float(source_xr_ratio)
        self.load_ratio = float(load_ratio)
        self.power_factor_angle = math.radians(float(power_factor_deg))

        self.t_pre = pre_fault_cycles / self.f0
        self.t_post = post_fault_cycles / self.f0
        self.t_total = self.t_pre + self.t_post

        self.n_samples = int(math.ceil(self.t_total * self.fs))
        self.time_array = np.linspace(0.0, self.t_total, self.n_samples, endpoint=False)

        # Remote fault inception sample index
        self.fault_sample = int(round(self.t_pre * self.fs))

        # Substation source sequence impedances scaled by Source Impedance Ratio (SIR = |Z_s| / |Z_line|)
        theta_s = math.atan(self.source_xr_ratio)
        z_s1_mag = self.sir * abs(self.line.z1)
        z_s0_mag = self.sir * abs(self.line.z0)
        self.z_s1 = complex(z_s1_mag * math.cos(theta_s), z_s1_mag * math.sin(theta_s))
        self.z_s2 = self.z_s1
        self.z_s0 = complex(z_s0_mag * math.cos(theta_s), z_s0_mag * math.sin(theta_s))

        self.hif_model = MayrCassieArcModel()

    def _solve_fortescue_fault(
        self,
        active_phases: list[int],
        involves_ground: bool,
        xi: float,
        r_f: float,
        e_a: complex
    ) -> tuple[np.ndarray, np.ndarray, float]:
        """
        Solves exact Fortescue symmetrical-component steady-state post-fault phasors
        at the local protection terminal for SLG, LL, DLG, and symmetrical 3-phase faults.

        Returns:
            i_f_abc: complex ndarray (3,) fault current contribution phasors [A]
            v_relay_abc: complex ndarray (3,) post-fault relay terminal voltage phasors [V]
            tau_dc: float fault-loop L/R DC decay time constant [s]
        """
        z_th1 = self.z_s1 + xi * self.line.z1
        z_th2 = self.z_s2 + xi * self.line.z2
        z_th0 = self.z_s0 + xi * self.line.z0

        n_active = len(active_phases)
        phase_shifts = [complex(1.0, 0.0), _A2, _A]  # E_a, E_b = a^2 E_a, E_c = a E_a

        if n_active == 1:
            # Single-Line-to-Ground (AG, BG, CG): sequence networks in series with 3*R_f
            ref_ph = active_phases[0]
            e_ref = e_a * phase_shifts[ref_ph]
            z_loop = z_th1 + z_th2 + z_th0 + 3.0 * r_f
            i0 = e_ref / z_loop
            i1 = i0
            i2 = i0
            l_loop = max(z_loop.imag / self.omega, 1e-6)
            r_loop = max(z_loop.real, 1e-3)
            tau_dc = l_loop / r_loop

        elif n_active == 2 and not involves_ground:
            # Pure Line-to-Line (AB, BC, CA): positive & negative in parallel, I_0 = 0, V_0 = 0
            healthy_ph = (set([0, 1, 2]) - set(active_phases)).pop()
            ref_ph = healthy_ph
            e_ref = e_a * phase_shifts[ref_ph]
            z_loop = z_th1 + z_th2 + r_f
            i0 = complex(0.0, 0.0)
            i1 = e_ref / z_loop
            i2 = -i1
            l_loop = max(z_loop.imag / self.omega, 1e-6)
            r_loop = max(z_loop.real, 1e-3)
            tau_dc = l_loop / r_loop

        elif n_active == 2 and involves_ground:
            # Double-Line-to-Ground (ABG, BCG, CAG): each faulted phase to ground via R_f
            # Guarantees strong zero-sequence ground return I_0 != 0, V_0 != 0 across all R_f
            healthy_ph = (set([0, 1, 2]) - set(active_phases)).pop()
            ref_ph = healthy_ph
            e_ref = e_a * phase_shifts[ref_ph]
            z1p = z_th1 + r_f
            z2p = z_th2 + r_f
            z0p = z_th0 + r_f
            z_par = (z2p * z0p) / (z2p + z0p)
            z_loop = z1p + z_par
            i1 = e_ref / z_loop
            i2 = -i1 * (z0p / (z2p + z0p))
            i0 = -i1 * (z2p / (z2p + z0p))
            l_loop = max(z_loop.imag / self.omega, 1e-6)
            r_loop = max(z_loop.real, 1e-3)
            tau_dc = l_loop / r_loop

        else:
            # Symmetrical 3-Phase (LLL, ABC, ABCG, 3P): balanced positive-sequence only, I_0 = 0, V_0 = 0
            ref_ph = 0
            e_ref = e_a
            z_loop = z_th1 + r_f
            i0 = complex(0.0, 0.0)
            i2 = complex(0.0, 0.0)
            i1 = e_ref / z_loop
            l_loop = max(z_loop.imag / self.omega, 1e-6)
            r_loop = max(z_loop.real, 1e-3)
            tau_dc = l_loop / r_loop

        # Relay terminal sequence voltages: V_relay,k = E_k - Z_sk * I_k
        v_r1 = e_ref - self.z_s1 * i1
        v_r2 = -self.z_s2 * i2
        v_r0 = -self.z_s0 * i0

        # Inverse Fortescue transform in rotated reference frame, mapped back to (A, B, C)
        i_ref = [
            i0 + i1 + i2,
            i0 + _A2 * i1 + _A * i2,
            i0 + _A * i1 + _A2 * i2,
        ]
        v_ref = [
            v_r0 + v_r1 + v_r2,
            v_r0 + _A2 * v_r1 + _A * v_r2,
            v_r0 + _A * v_r1 + _A2 * v_r2,
        ]

        i_f_abc = np.zeros(3, dtype=np.complex128)
        v_relay_abc = np.zeros(3, dtype=np.complex128)
        for m in range(3):
            ph = (ref_ph + m) % 3
            i_f_abc[ph] = i_ref[m]
            v_relay_abc[ph] = v_ref[m]

        tau_dc = float(np.clip(tau_dc, 1e-3, 0.15))
        return i_f_abc, v_relay_abc, tau_dc

    def _compute_bewley_wave(
        self,
        t_rel: np.ndarray,
        tau_forward: float,
        x_f_km: float,
        r_f: float
    ) -> np.ndarray:
        """
        Computes normalized Bewley lattice traveling-wave bounce train arriving at
        t_rel = 0, tau_rt, 2*tau_rt, ... where tau_rt = 2 * x_f / v_wave.
        """
        n_post = len(t_rel)
        tw_wave = np.zeros(n_post, dtype=np.float64)
        if n_post == 0:
            return tw_wave

        tau_rt = 2.0 * tau_forward
        # Substation busbar reflection coefficient (typical shunt feeders / transformers)
        gamma_r = -0.38
        # Fault-point voltage reflection coefficient: Gamma_F = -Z_c / (Z_c + 2*R_f)
        gamma_f = -self.line.z_c / (self.line.z_c + 2.0 * r_f)
        round_trip_refl = gamma_r * gamma_f  # positive for resistive faults
        att_forward = math.exp(-self.line.alpha * (x_f_km * 1000.0))

        # Quarter-wave natural frequency anti-aliased below 0.35 * fs
        f_nyq_safe = 0.35 * self.fs
        f_wave = min(f_nyq_safe, 1.0 / max(4.0 * tau_forward, 1.0 / f_nyq_safe))
        # Fast surge dispersion decay so individual Bewley bounces stay distinct
        tau_pulse = min(0.25e-3, max(0.12e-3, 0.35 * tau_rt)) if tau_rt > 0 else 0.2e-3

        for bounce in range(5):
            t_bounce = t_rel - bounce * tau_rt
            mask = t_bounce >= 0.0
            if not np.any(mask):
                break
            tb = t_bounce[mask]
            refl_factor = (round_trip_refl ** bounce) * (att_forward ** (2 * bounce + 1))
            tw_wave[mask] += refl_factor * np.exp(-tb / tau_pulse) * np.cos(2.0 * math.pi * f_wave * tb)

        return tw_wave

    def _source_rl_drop(self, i_vec: np.ndarray, z_complex: complex) -> np.ndarray:
        """
        Computes time-domain source impedance drop R*i + L*(di/dt) using backward difference
        consistent with the implicit backward-Euler RL+Arc solver.
        """
        r_s = z_complex.real
        l_s = z_complex.imag / self.omega
        di_dt = np.empty_like(i_vec)
        if len(i_vec) > 0:
            di_dt[0] = i_vec[0] / self.dt
            di_dt[1:] = (i_vec[1:] - i_vec[:-1]) / self.dt
        return r_s * i_vec + l_s * di_dt

    def simulate(
        self,
        fault_type: str = "AG",
        fault_location_ratio: float = 0.5,
        fault_resistance_ohm: float = 5.0,
        inception_angle_deg: float = 45.0,
        snr_db: float = None
    ) -> dict:
        """
        Runs transient simulation for the specified fault scenario.

        Returns:
            dict containing:
              'time': np.ndarray (N,),
              'voltage_abc': np.ndarray (3, N) [V],
              'current_abc': np.ndarray (3, N) [A],
              'fault_type': str,
              'fault_class_id': int (0-10),
              'x_f_km': float,
              'r_f_ohm': float,
              'xi_f': float,
              'is_hif': bool,
              'arrival_sample': int,
              'arc_current': np.ndarray (N,) or None,
              'arc_voltage': np.ndarray (N,) or None,
              'arc_conductance': np.ndarray (N,) or None,
              'line_name': str
        """
        n_pts = self.n_samples
        dt = self.dt
        t = self.time_array

        # 3-Phase angles: A (0), B (-120 deg), C (+120 deg)
        phi_inc = math.radians(float(inception_angle_deg))
        phases = [phi_inc, phi_inc - 2.0 * math.pi / 3.0, phi_inc + 2.0 * math.pi / 3.0]

        v_peak = self.line.v_base_peak
        # Steady-state transmission corridor load current scaled consistently to line impedance base
        # (physically equivalent to ~8.6 deg steady-state transmission load angle across 132-765 kV)
        i_load_peak = self.load_ratio * self.line.i_line_base_peak

        v_pre = np.zeros((3, n_pts), dtype=np.float64)
        i_pre = np.zeros((3, n_pts), dtype=np.float64)
        for ph in range(3):
            v_pre[ph, :] = v_peak * np.sin(self.omega * t + phases[ph])
            i_pre[ph, :] = i_load_peak * np.sin(self.omega * t + phases[ph] - self.power_factor_angle)

        v_abc = v_pre.copy()
        i_abc = i_pre.copy()

        # Normal condition (No Fault)
        fault_type_norm = fault_type.upper().strip()
        if fault_type_norm in ("NORMAL", "NO_FAULT", "NONE"):
            v_abc, i_abc = self._apply_noise(v_abc, i_abc, snr_db)
            return {
                "time": t,
                "voltage_abc": v_abc,
                "current_abc": i_abc,
                "fault_type": "NORMAL",
                "fault_class_id": 0,
                "x_f_km": 0.0,
                "r_f_ohm": 0.0,
                "xi_f": 0.0,
                "is_hif": False,
                "arrival_sample": int(self.fault_sample),
                "arc_current": None,
                "arc_voltage": None,
                "arc_conductance": None,
                "line_name": self.line.name,
            }

        # Fault geometry & traveling-wave arrival index
        xi = float(np.clip(fault_location_ratio, 0.01, 0.99))
        x_f_km = xi * self.line.length_km
        tau_forward = (x_f_km * 1000.0) / self.line.v_wave
        k_arrival = min(n_pts - 1, self.fault_sample + int(round(tau_forward / dt)))

        r_f = max(0.01, float(fault_resistance_ohm))
        is_hif = ("HIF" in fault_type_norm) or (r_f >= 100.0)
        active_phases, involves_ground = self._parse_fault_phases(fault_type_norm)

        t_post = t[k_arrival:]
        t_rel = t_post - t[k_arrival]
        n_post = len(t_post)

        # Compute Bewley traveling-wave reflection train
        tw_wave = self._compute_bewley_wave(t_rel, tau_forward, x_f_km, r_f)

        # Complex pre-fault phase-A phasor E_a = V_peak * exp(j * phi_inc)
        e_a = v_peak * complex(math.cos(phi_inc), math.sin(phi_inc))

        arc_current_full = None
        arc_voltage_full = None
        arc_conductance_full = None

        if is_hif:
            # Coupled series-RL + Habedank Mayr-Cassie dynamic arc simulation
            # Simulated ONCE over the ENTIRE post-fault window per faulted branch
            n_active = len(active_phases)
            z_th1 = self.z_s1 + xi * self.line.z1
            z_th0 = self.z_s0 + xi * self.line.z0
            z_self = (2.0 * z_th1 + z_th0) / 3.0
            z_mut = (z_th0 - z_th1) / 3.0
            z_s_self = (2.0 * self.z_s1 + self.z_s0) / 3.0
            z_s_mut = (self.z_s0 - self.z_s1) / 3.0

            i_fault_post = np.zeros((3, n_post), dtype=np.float64)
            dv_src_post = np.zeros((3, n_post), dtype=np.float64)

            arc_current_full = np.zeros(n_pts, dtype=np.float64)
            arc_voltage_full = np.zeros(n_pts, dtype=np.float64)
            arc_conductance_full = np.zeros(n_pts, dtype=np.float64)

            if n_active == 1:
                p = active_phases[0]
                i_arc, u_arc, g_arc = self.hif_model.simulate_arc(
                    v_applied=v_pre[p, k_arrival:],
                    dt=dt,
                    r_ground=r_f,
                    v_peak_ref=v_peak,
                    r_loop=z_self.real,
                    l_loop=z_self.imag / self.omega,
                )
                i_fault_post[p, :] = i_arc
                dv_self = self._source_rl_drop(i_arc, z_s_self)
                dv_mut = self._source_rl_drop(i_arc, z_s_mut)
                for ph in range(3):
                    dv_src_post[ph, :] = dv_self if ph == p else dv_mut

                arc_current_full[k_arrival:] = i_arc
                arc_voltage_full[k_arrival:] = u_arc
                arc_conductance_full[k_arrival:] = g_arc

            elif n_active == 2 and not involves_ground:
                p1, p2 = active_phases[0], active_phases[1]
                v_ll = v_pre[p1, k_arrival:] - v_pre[p2, k_arrival:]
                z_ll = 2.0 * z_th1
                i_arc, u_arc, g_arc = self.hif_model.simulate_arc(
                    v_applied=v_ll,
                    dt=dt,
                    r_ground=r_f,
                    v_peak_ref=math.sqrt(3.0) * v_peak,
                    r_loop=z_ll.real,
                    l_loop=z_ll.imag / self.omega,
                )
                i_fault_post[p1, :] = i_arc
                i_fault_post[p2, :] = -i_arc
                dv_leg = self._source_rl_drop(i_arc, self.z_s1)
                dv_src_post[p1, :] = dv_leg
                dv_src_post[p2, :] = -dv_leg
                # Healthy phase has zero fault current & zero source drop -> I_0 = 0, V_0 = 0

                arc_current_full[k_arrival:] = i_arc
                arc_voltage_full[k_arrival:] = u_arc
                arc_conductance_full[k_arrival:] = g_arc

            elif n_active == 2 and involves_ground:
                p1, p2 = active_phases[0], active_phases[1]
                h = (set([0, 1, 2]) - set(active_phases)).pop()
                i1, i2, u1, u2, g1, g2 = self.hif_model.simulate_arc_coupled_2phase(
                    v_app_1=v_pre[p1, k_arrival:],
                    v_app_2=v_pre[p2, k_arrival:],
                    dt=dt,
                    r_ground=r_f,
                    r_self=z_self.real,
                    l_self=z_self.imag / self.omega,
                    r_mut=z_mut.real,
                    l_mut=z_mut.imag / self.omega,
                    v_peak_ref=v_peak,
                )
                i_fault_post[p1, :] = i1
                i_fault_post[p2, :] = i2
                dv_src_post[p1, :] = self._source_rl_drop(i1, z_s_self) + self._source_rl_drop(i2, z_s_mut)
                dv_src_post[p2, :] = self._source_rl_drop(i1, z_s_mut) + self._source_rl_drop(i2, z_s_self)
                dv_src_post[h, :] = self._source_rl_drop(i1 + i2, z_s_mut)

                arc_current_full[k_arrival:] = i1
                arc_voltage_full[k_arrival:] = u1
                arc_conductance_full[k_arrival:] = g1

            else:
                # Symmetrical 3-phase high-resistance arcing (I_0 = 0, V_0 = 0)
                g_primary = None
                i_primary = None
                u_primary = None
                for ph in range(3):
                    i_ph, u_ph, g_ph = self.hif_model.simulate_arc(
                        v_applied=v_pre[ph, k_arrival:],
                        dt=dt,
                        r_ground=r_f,
                        v_peak_ref=v_peak,
                        r_loop=z_th1.real,
                        l_loop=z_th1.imag / self.omega,
                    )
                    i_fault_post[ph, :] = i_ph
                    if ph == 0:
                        i_primary, u_primary, g_primary = i_ph, u_ph, g_ph
                # Floating neutral enforces strictly zero 3rd-harmonic zero-sequence current
                i_fault_post -= np.mean(i_fault_post, axis=0, keepdims=True)
                for ph in range(3):
                    dv_src_post[ph, :] = self._source_rl_drop(i_fault_post[ph, :], self.z_s1)

                arc_current_full[k_arrival:] = i_primary
                arc_voltage_full[k_arrival:] = u_primary
                arc_conductance_full[k_arrival:] = g_primary

            # Evaluate Fortescue voltage step at k_arrival for consistent traveling-wave injection
            _, v_relay_lin, _ = self._solve_fortescue_fault(active_phases, involves_ground, xi, r_f, e_a)
            exp_arr = complex(math.cos(self.omega * t[k_arrival]), math.sin(self.omega * t[k_arrival]))
            v_step_arr = np.imag(v_relay_lin * exp_arr) - v_pre[:, k_arrival]

            for ph in range(3):
                v_tw = 0.25 * v_step_arr[ph] * tw_wave
                i_tw = -1.20 * (v_step_arr[ph] / self.line.z_c) * tw_wave
                i_abc[ph, k_arrival:] = i_pre[ph, k_arrival:] + i_fault_post[ph, :] + i_tw
                v_abc[ph, k_arrival:] = v_pre[ph, k_arrival:] - dv_src_post[ph, :] + v_tw

        else:
            # Standard metallic / moderate-resistance fault via exact Fortescue symmetrical components
            i_f_abc, v_relay_abc, tau_dc = self._solve_fortescue_fault(
                active_phases=active_phases,
                involves_ground=involves_ground,
                xi=xi,
                r_f=r_f,
                e_a=e_a,
            )

            # Time-domain steady-state post-fault AC waveforms (vectorized)
            wt_post = self.omega * t_post
            exp_jwt = np.cos(wt_post) + 1j * np.sin(wt_post)
            dc_env = np.exp(-t_rel / tau_dc)

            # Exact fault-inception evaluation at t[k_arrival] for DC offset continuity & TW step
            exp_arr = exp_jwt[0]
            v_ac_arr = np.imag(v_relay_abc * exp_arr)
            v_step_arr = v_ac_arr - v_pre[:, k_arrival]

            for ph in range(3):
                i_f_ac = np.imag(i_f_abc[ph] * exp_jwt)
                # Exact physical DC offset: cancels AC fault current at t_rel = 0
                i_f_dc = -i_f_ac[0] * dc_env

                v_meas_ac = np.imag(v_relay_abc[ph] * exp_jwt)
                v_tw = 0.25 * v_step_arr[ph] * tw_wave
                i_tw = -1.20 * (v_step_arr[ph] / self.line.z_c) * tw_wave

                i_abc[ph, k_arrival:] = i_pre[ph, k_arrival:] + i_f_ac + i_f_dc + i_tw
                v_abc[ph, k_arrival:] = v_meas_ac + v_tw

        # Add sensor measurement noise
        v_abc, i_abc = self._apply_noise(v_abc, i_abc, snr_db)

        class_id = self.fault_type_to_id(fault_type_norm)

        return {
            "time": t,
            "voltage_abc": v_abc,
            "current_abc": i_abc,
            "fault_type": fault_type_norm,
            "fault_class_id": class_id,
            "x_f_km": float(x_f_km),
            "r_f_ohm": float(r_f),
            "xi_f": float(xi),
            "is_hif": bool(is_hif),
            "arrival_sample": int(k_arrival),
            "arc_current": arc_current_full,
            "arc_voltage": arc_voltage_full,
            "arc_conductance": arc_conductance_full,
            "line_name": self.line.name,
        }

    @staticmethod
    def _parse_fault_phases(fault_type: str) -> tuple[list[int], bool]:
        ft = fault_type.upper().strip()
        if ft in ("NORMAL", "NO_FAULT", "NONE"):
            return [], False
        if ft in ("LLL", "3P", "ABC", "ABCG", "LLLG", "3PG"):
            return [0, 1, 2], ("G" in ft)
        phases = []
        if "A" in ft:
            phases.append(0)
        if "B" in ft:
            phases.append(1)
        if "C" in ft:
            phases.append(2)
        if not phases:
            phases = [0]  # default to phase A (e.g. generic "HIF")
        involves_ground = ("G" in ft) or ("HIF" in ft)
        return phases, involves_ground

    @staticmethod
    def fault_type_to_id(ft: str) -> int:
        mapping = {
            "NORMAL": 0, "NO_FAULT": 0, "NONE": 0,
            "AG": 1, "BG": 2, "CG": 3,
            "AB": 4, "BC": 5, "CA": 6, "AC": 6,
            "ABG": 7, "BCG": 8, "CAG": 9, "ACG": 9,
            "ABC": 10, "ABCG": 10, "LLL": 10, "LLLG": 10, "3P": 10, "3PG": 10,
            "HIF": 1
        }
        return mapping.get(ft.upper().strip(), 1)

    @staticmethod
    def id_to_fault_type(class_id: int) -> str:
        names = ["NORMAL", "AG", "BG", "CG", "AB", "BC", "CA", "ABG", "BCG", "CAG", "LLL"]
        return names[class_id] if 0 <= class_id < len(names) else "UNKNOWN"

    @staticmethod
    def _apply_noise(v: np.ndarray, i: np.ndarray, snr_db: float = None):
        if snr_db is None or snr_db <= 0:
            return v, i

        def add_wgn(signal, snr):
            p_sig = np.mean(signal ** 2)
            p_noise = p_sig / (10.0 ** (snr / 10.0))
            noise = np.random.normal(0.0, math.sqrt(max(p_noise, 0.0)), size=signal.shape)
            return signal + noise

        return add_wgn(v, snr_db), add_wgn(i, snr_db)
