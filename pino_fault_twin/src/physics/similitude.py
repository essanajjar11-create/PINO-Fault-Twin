# -*- coding: utf-8 -*-
"""
Buckingham Pi Dimensionless Similitude Engine
Maps physical electromagnetic transient variables (V, I, x_f, R_f, t)
into scale-invariant dimensionless groups (v*, i*, xi_f, rho_f, tau, alpha*, beta*, gamma*).
Enables zero-calibration transferability across transmission lines spanning 132-765 kV and 40-350 km.
"""

import numpy as np
import torch
from .line_parameters import LineParameters


class SimilitudeTransformer:
    """
    Transforms dimensional 3-phase voltages and currents into dimensionless groups
    and inverts model predictions back to target engineering units.
    """

    def __init__(self, line_params: LineParameters):
        self.line = line_params
        self.v_base = self.line.v_base_peak
        self.i_base = self.line.i_base_peak
        self.z_c = self.line.z_c
        self.z_line = abs(self.line.z1)
        self.i_line_base = self.line.v_base_peak / max(1e-6, self.z_line)
        self.v_wave = self.line.v_wave
        self.length_m = self.line.length_km * 1000.0

        # Dimensionless Buckingham Pi Line Groups:
        # alpha* = R*L / (2*Z_c), beta* = omega*L / v_wave, gamma* = |Z_1| / Z_c = sqrt((2*alpha*)^2 + beta*^2)
        self.alpha_star = (self.line.r * self.length_m) / (2.0 * self.z_c)
        self.beta_star = (self.line.omega * self.length_m) / self.v_wave
        self.gamma_star = self.z_line / self.z_c

    def forward_transform(
        self,
        v_abc: np.ndarray,
        i_abc: np.ndarray,
        t: np.ndarray,
        use_line_impedance: bool = True
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Transforms dimensional waveforms to scale-invariant dimensionless representation:
          v* = v / V_base_peak
          i* = gamma* * (i * Z_c / V_base_peak) = (i * |Z_1|) / V_base_peak   [default, electrical-length invariant]
             or (i * Z_c) / V_base_peak when use_line_impedance=False (surge-current basis)
          tau = t * v_wave / L

        Compensating surge current by the dimensionless electrical length group
        gamma* = |Z_1| / Z_c = sqrt((2*alpha*)^2 + beta*^2) eliminates the ~8x
        length-dependent current shift between 40 km and 350 km lines so fault
        waveforms collapse onto a single universal dimensionless manifold.
        """
        v_star = v_abc / self.v_base
        z_scale = self.z_line if use_line_impedance else self.z_c
        i_star = (i_abc * z_scale) / self.v_base
        tau = (t * self.v_wave) / self.length_m
        return v_star, i_star, tau

    def forward_transform_fault_params(
        self,
        x_f_km: float,
        r_f_ohm: float,
        use_line_impedance: bool = True
    ) -> tuple[float, float]:
        """
        Maps physical fault location and resistance to dimensionless groups:
          xi_f = x_f / L in [0, 1]
          rho_f = R_f / |Z_1|   [default, consistent with electrical-length-invariant i*]
               or R_f / Z_c     [when use_line_impedance=False, surge-impedance basis]
        """
        xi_f = float(x_f_km) / self.line.length_km
        z_scale = self.z_line if use_line_impedance else self.z_c
        rho_f = float(r_f_ohm) / z_scale
        return xi_f, rho_f

    def inverse_transform_fault_params(
        self,
        xi_f: float,
        rho_f: float,
        target_line: LineParameters = None,
        use_line_impedance: bool = True
    ) -> tuple[float, float]:
        """
        Transfers predicted dimensionless fault groups back to physical engineering units.
        If target_line is provided, maps to that specific target line (Zero-Shot Transfer).
        """
        line = target_line if target_line is not None else self.line
        x_f_km = float(xi_f) * line.length_km
        z_scale = abs(line.z1) if use_line_impedance else line.z_c
        r_f_ohm = float(rho_f) * z_scale
        return x_f_km, r_f_ohm

    def get_line_physics_dict(self, dt: float = 1e-4) -> dict:
        """
        Returns dimensionless line physics parameters for PDE / boundary physics losses.
        """
        return {
            "alpha_star": float(self.alpha_star),
            "beta_star": float(self.beta_star),
            "gamma_star": float(self.gamma_star),
            "dtau": float(dt * self.v_wave / self.length_m),
            "dt": float(dt),
            "z_c": float(self.z_c),
            "z_line": float(self.z_line),
            "v_base": float(self.v_base),
        }

    def to_tensor(
        self,
        v_tensor: torch.Tensor,
        i_tensor: torch.Tensor,
        include_zero_seq: bool = True,
        use_line_impedance: bool = True
    ) -> torch.Tensor:
        """
        Instance convenience wrapper applying this line's exact similitude scaling to PyTorch batches.
        Returns (B, 8, N) if include_zero_seq=True else (B, 6, N).
        """
        z_scale = self.z_line if use_line_impedance else self.z_c
        return self.tensor_forward(
            v_tensor=v_tensor,
            i_tensor=i_tensor,
            v_base=self.v_base,
            z_c=self.z_c,
            include_zero_seq=include_zero_seq,
            z_line=z_scale,
        )

    @staticmethod
    def tensor_forward(
        v_tensor: torch.Tensor,
        i_tensor: torch.Tensor,
        v_base: float,
        z_c: float,
        include_zero_seq: bool = True,
        z_line: float = None
    ) -> torch.Tensor:
        """
        PyTorch batch transform:
          - include_zero_seq=True (default): returns (B, 8, N) tensor of
            [va*, vb*, vc*, v0*, ia*, ib*, ic*, i0*]
          - include_zero_seq=False: returns (B, 6, N) tensor of
            [va*, vb*, vc*, ia*, ib*, ic*]
        Uses z_line for electrical-length-invariant current scaling when provided, else z_c.
        """
        v_star = v_tensor / v_base
        z_scale = z_line if z_line is not None else z_c
        i_star = (i_tensor * z_scale) / v_base

        if include_zero_seq:
            v0_star = torch.mean(v_star, dim=1, keepdim=True)
            i0_star = torch.mean(i_star, dim=1, keepdim=True)
            return torch.cat([v_star, v0_star, i_star, i0_star], dim=1)
        return torch.cat([v_star, i_star], dim=1)
