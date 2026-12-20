# -*- coding: utf-8 -*-
"""
Line Parameters Module
Calculates and encapsulates distributed parameters (R, L, C, G),
characteristic surge impedance (Z_c), propagation velocity (v_wave),
and symmetrical sequence components for high-voltage transmission lines.
"""

import math
import numpy as np

class LineParameters:
    def __init__(
        self,
        name: str,
        voltage_kv: float,
        length_km: float,
        r_ohm_per_km: float,
        l_mh_per_km: float,
        c_nf_per_km: float,
        g_us_per_km: float = 0.1,
        frequency_hz: float = 50.0,
        conductor: str = "ACSR"
    ):
        self.name = name
        self.voltage_kv = float(voltage_kv)
        self.length_km = float(length_km)
        self.conductor = str(conductor)
        self.frequency_hz = float(frequency_hz)
        self.omega = 2.0 * math.pi * self.frequency_hz

        # Distributed parameters in SI units per meter
        self.r = (r_ohm_per_km / 1000.0)             # Ohm/m
        self.l = (l_mh_per_km * 1e-3 / 1000.0)       # H/m
        self.c = (c_nf_per_km * 1e-9 / 1000.0)       # F/m
        self.g = (g_us_per_km * 1e-6 / 1000.0)       # S/m

        # Per kilometer values for engineering display
        self.r_km = float(r_ohm_per_km)
        self.l_km = float(l_mh_per_km)
        self.c_km = float(c_nf_per_km)
        self.g_km = float(g_us_per_km)

        # Characteristic surge impedance and wave propagation speed
        self.z_c = math.sqrt(self.l / self.c)        # Ohm
        self.v_wave = 1.0 / math.sqrt(self.l * self.c) # m/s
        self.v_wave_km_s = self.v_wave / 1000.0     # km/s

        # Complex propagation constant gamma = alpha + j*beta
        z_series = complex(self.r, self.omega * self.l)
        y_shunt = complex(self.g, self.omega * self.c)
        gamma = np.sqrt(z_series * y_shunt)
        self.alpha = float(np.real(gamma))          # Np/m
        self.beta = float(np.imag(gamma))           # rad/m

        # Total line metrics
        self.total_r = self.r_km * self.length_km
        self.total_l = self.l_km * 1e-3 * self.length_km
        self.total_c = self.c_km * 1e-9 * self.length_km
        self.total_tau = (self.length_km * 1000.0) / self.v_wave # transit time in s

        # Symmetrical Sequence Impedances
        # Typically Z0 is 2.5 - 3.2 times Z1 for overhead lines with ground wire
        self.z1 = complex(self.total_r, self.omega * self.total_l)
        self.z2 = self.z1
        self.z0 = complex(self.total_r * 2.8, self.omega * self.total_l * 2.9)
        self.k0 = (self.z0 - self.z1) / (3.0 * self.z1)
        self.z1_mag = abs(self.z1)                   # Total positive-sequence impedance magnitude [Ohm]
        self.z1_angle = math.atan2(self.z1.imag, self.z1.real)

        # Nominal Base Units for Per-Unit / Similitude Normalization
        self.v_base = (self.voltage_kv * 1000.0) / math.sqrt(3.0)       # Phase-to-Neutral RMS [V]
        self.v_base_peak = self.v_base * math.sqrt(2.0)                  # Phase-to-Neutral Peak [V]
        self.i_base = self.v_base / self.z_c                             # Surge Impedance Loading (SIL) RMS Current [A]
        self.i_base_peak = self.v_base_peak / self.z_c                   # Surge Impedance Loading (SIL) Peak Current [A]
        self.i_line_base = self.v_base / max(1e-6, self.z1_mag)          # Line-impedance RMS base current [A]
        self.i_line_base_peak = self.v_base_peak / max(1e-6, self.z1_mag)# Line-impedance peak base current [A]

    @classmethod
    def from_dict(cls, data: dict, frequency_hz: float = 50.0):
        return cls(
            name=data.get("name", "Unknown_Line"),
            voltage_kv=data["voltage_kv"],
            length_km=data["length_km"],
            r_ohm_per_km=data["resistance_ohm_per_km"],
            l_mh_per_km=data["inductance_mh_per_km"],
            c_nf_per_km=data["capacitance_nf_per_km"],
            g_us_per_km=data.get("conductance_us_per_km", 0.1),
            frequency_hz=frequency_hz,
            conductor=data.get("conductor", "ACSR")
        )

    def summary(self) -> str:
        return (
            f"Line: {self.name} | {self.voltage_kv:.1f} kV | {self.length_km:.1f} km\n"
            f"  Surge Impedance Z_c: {self.z_c:.2f} Ohm | Wave Speed: {self.v_wave_km_s:.1f} km/s\n"
            f"  Transit Time tau_0: {self.total_tau*1e3:.3f} ms | k0 factor: {abs(self.k0):.3f}"
        )
