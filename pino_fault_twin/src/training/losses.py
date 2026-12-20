# -*- coding: utf-8 -*-
"""
Physics-Informed Multi-Objective Loss Functions.

Couples data-driven supervision with electromagnetic PDE, boundary-condition,
field-reconstruction, and nonlinear HIF arc residuals:
  L_total = lambda_class * L_class
          + lambda_loc   * L_loc
          + lambda_res   * L_res
          + lambda_recon * L_recon
          + lambda_pde   * L_telegrapher
          + lambda_bc    * L_boundary
          + lambda_hif   * L_hif
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from ..physics.hif_arc_model import MayrCassieArcModel


class MultiphysicsPINOLoss(nn.Module):
    """
    Multi-objective Physics-Informed Neural Operator loss for 11-class fault
    diagnostics, continuous localization, fault resistance estimation, and
    electromagnetic field consistency.
    """

    # Reference 220 kV / 150 km / 10 kHz defaults used only when line_physics is None
    DEFAULT_ALPHA_STAR: float = 0.015
    DEFAULT_BETA_STAR: float = 0.162
    DEFAULT_GAMMA_STAR: float = math.sqrt((2.0 * 0.015) ** 2 + 0.162 ** 2)
    DEFAULT_DTAU: float = 0.194
    DEFAULT_DT: float = 1e-4
    DEFAULT_Z_C: float = 373.0

    def __init__(
        self,
        lambda_class: float = 1.0,
        lambda_loc: float = 10.0,
        lambda_res: float = 4.0,
        lambda_pde: float = 0.15,
        lambda_bc: float = 0.10,
        lambda_hif: float = 0.05,
        lambda_recon: float = 0.50,
        label_smoothing: float = 0.05,
        huber_beta: float = 0.02,
        post_fault_start_idx: int | None = None,
        hif_rho_threshold: float | None = None,
        arc_theta_s: float = 0.5e-3,
    ):
        super().__init__()
        self.lambda_class = float(lambda_class)
        self.lambda_loc = float(lambda_loc)
        self.lambda_res = float(lambda_res)
        self.lambda_pde = float(lambda_pde)
        self.lambda_bc = float(lambda_bc)
        self.lambda_hif = float(lambda_hif)
        self.lambda_recon = float(lambda_recon)
        self.post_fault_start_idx = post_fault_start_idx
        self.hif_rho_threshold = hif_rho_threshold
        self.arc_theta_s = float(arc_theta_s)

        # Classification loss (11 classes: Normal + 10 Fault Types)
        self.ce_loss = nn.CrossEntropyLoss(label_smoothing=label_smoothing)
        # Per-sample Huber SmoothL1 loss (reduction='none' for exact fault-masked averaging)
        self.huber_loss = nn.SmoothL1Loss(beta=huber_beta, reduction="none")
        # Dimensionless Mayr-Cassie arc residual evaluator (theta_norm=1, p0_norm=1)
        self._dimless_arc_model = MayrCassieArcModel(
            theta_time_const=1.0,
            p0_dissipation=1.0,
        )

    @classmethod
    def from_config(cls, config: dict) -> "MultiphysicsPINOLoss":
        """
        Construct ``MultiphysicsPINOLoss`` from a loaded YAML configuration dict
        (either the full config dict with a ``"physics"`` section or the physics
        sub-dict directly).
        """
        phys = config.get("physics", config) if isinstance(config, dict) else {}

        lambda_class = float(phys.get("lambda_data_class", phys.get("lambda_class", 1.0)))
        lambda_loc = float(phys.get("lambda_data_loc", phys.get("lambda_loc", 10.0)))
        lambda_res = float(phys.get("lambda_data_res", phys.get("lambda_res", 4.0)))
        lambda_recon = float(phys.get("lambda_recon", 0.50))

        lambda_pde = float(phys.get("lambda_telegrapher", phys.get("lambda_pde", 0.15)))
        if phys.get("telegrapher_loss") is False:
            lambda_pde = 0.0

        lambda_bc = float(phys.get("lambda_boundary", phys.get("lambda_bc", 0.10)))
        if phys.get("boundary_condition_loss") is False:
            lambda_bc = 0.0

        lambda_hif = float(phys.get("lambda_hif", 0.05))
        if phys.get("hif_loss") is False:
            lambda_hif = 0.0

        return cls(
            lambda_class=lambda_class,
            lambda_loc=lambda_loc,
            lambda_res=lambda_res,
            lambda_pde=lambda_pde,
            lambda_bc=lambda_bc,
            lambda_hif=lambda_hif,
            lambda_recon=lambda_recon,
        )

    def _extract_physics_params(
        self,
        line_physics,
        targets: dict,
        device: torch.device,
        dtype: torch.dtype,
    ) -> tuple[float, float, float, torch.Tensor | float, float, float, float]:
        """
        Extract ``(alpha_star, beta_star, gamma_star, dtau, dt, z_c, z_line)`` from
        ``line_physics`` (supports ``SimilitudeTransformer``, ``LineParameters``,
        ``dict``, or ``None``) and optional ``targets["tau"]``.
        """
        alpha_star = self.DEFAULT_ALPHA_STAR
        beta_star = self.DEFAULT_BETA_STAR
        gamma_star: float | None = None
        dtau_scalar: float | None = None
        dt = self.DEFAULT_DT
        z_c = self.DEFAULT_Z_C
        z_line: float | None = None

        if isinstance(line_physics, dict):
            alpha_star = float(line_physics.get("alpha_star", alpha_star))
            beta_star = float(line_physics.get("beta_star", beta_star))
            if "gamma_star" in line_physics and line_physics["gamma_star"] is not None:
                gamma_star = float(line_physics["gamma_star"])
            if "dtau" in line_physics and line_physics["dtau"] is not None:
                dtau_scalar = float(line_physics["dtau"])
            if "dt" in line_physics and line_physics["dt"] is not None:
                dt = float(line_physics["dt"])
            elif "sampling_rate_hz" in line_physics and line_physics["sampling_rate_hz"]:
                dt = 1.0 / float(line_physics["sampling_rate_hz"])
            z_c = float(line_physics.get("z_c", z_c))
            if "z_line" in line_physics and line_physics["z_line"] is not None:
                z_line = float(line_physics["z_line"])
        elif line_physics is not None:
            # SimilitudeTransformer or custom physics object
            if hasattr(line_physics, "alpha_star"):
                alpha_star = float(line_physics.alpha_star)
            if hasattr(line_physics, "beta_star"):
                beta_star = float(line_physics.beta_star)
            if hasattr(line_physics, "gamma_star"):
                gamma_star = float(line_physics.gamma_star)
            if hasattr(line_physics, "z_c"):
                z_c = float(line_physics.z_c)
            if hasattr(line_physics, "z_line") and line_physics.z_line is not None:
                z_line = float(line_physics.z_line)
            if hasattr(line_physics, "dt") and line_physics.dt is not None:
                dt = float(line_physics.dt)
            elif hasattr(line_physics, "fs") and line_physics.fs:
                dt = 1.0 / float(line_physics.fs)
            if hasattr(line_physics, "dtau") and line_physics.dtau is not None:
                dtau_scalar = float(line_physics.dtau)

            # LineParameters (directly or via SimilitudeTransformer.line)
            line_obj = getattr(line_physics, "line", line_physics)
            if hasattr(line_obj, "r") and hasattr(line_obj, "length_km") and hasattr(line_obj, "z_c"):
                length_m = float(line_obj.length_km) * 1000.0
                z_c = float(line_obj.z_c)
                if not hasattr(line_physics, "alpha_star"):
                    alpha_star = (float(line_obj.r) * length_m) / (2.0 * z_c)
                if not hasattr(line_physics, "beta_star") and hasattr(line_obj, "omega") and hasattr(line_obj, "v_wave"):
                    beta_star = (float(line_obj.omega) * length_m) / float(line_obj.v_wave)
                if z_line is None and hasattr(line_obj, "z1"):
                    z_line = abs(complex(line_obj.z1))
                if gamma_star is None and z_line is not None:
                    gamma_star = z_line / max(1e-6, z_c)
                if dtau_scalar is None and hasattr(line_obj, "v_wave") and length_m > 0:
                    dtau_scalar = (dt * float(line_obj.v_wave)) / length_m

        if gamma_star is None:
            gamma_star = math.sqrt((2.0 * alpha_star) ** 2 + beta_star ** 2)
        gamma_star = max(1e-4, gamma_star)
        z_c = max(1e-3, z_c)
        if z_line is None:
            z_line = gamma_star * z_c
        z_line = max(1e-3, z_line)

        # Prefer exact batch dimensionless time step when targets["tau"] is available
        dtau: torch.Tensor | float
        if "tau" in targets and targets["tau"] is not None:
            tau = targets["tau"].to(device=device, dtype=dtype)
            if tau.ndim == 2 and tau.shape[-1] >= 2:
                diffs = tau[:, 1:] - tau[:, :-1]
                valid_mean = torch.mean(torch.clamp(diffs, min=1e-4), dim=-1)  # (B,)
                dtau = valid_mean.view(-1, 1, 1)
            elif tau.ndim == 1 and tau.shape[0] >= 2:
                dtau = float(torch.clamp(tau[1:] - tau[:-1], min=1e-4).mean().item())
            else:
                dtau = dtau_scalar if dtau_scalar is not None else self.DEFAULT_DTAU
        else:
            dtau = dtau_scalar if dtau_scalar is not None else self.DEFAULT_DTAU

        return alpha_star, beta_star, gamma_star, dtau, dt, z_c, z_line

    @staticmethod
    def _split_vi_channels(tensor: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor | None, torch.Tensor, torch.Tensor | None]:
        """
        Split waveform tensor of shape ``(B, C, N)`` into
        ``(v_abc, v0_or_None, i_abc, i0_or_None)``.

        Supports both 8-channel ``[va*, vb*, vc*, v0*, ia*, ib*, ic*, i0*]``
        and 6-channel ``[va*, vb*, vc*, ia*, ib*, ic*]`` ablations.
        """
        n_ch = tensor.shape[1]
        if n_ch >= 8:
            return tensor[:, 0:3, :], tensor[:, 3, :], tensor[:, 4:7, :], tensor[:, 7, :]
        if n_ch == 6:
            return tensor[:, 0:3, :], None, tensor[:, 3:6, :], None
        half = max(1, n_ch // 2)
        return tensor[:, :half, :], None, tensor[:, half:2 * half, :], None

    def _get_post_fault_start(self, seq_len: int, targets: dict) -> int:
        """
        Return a safe starting index guaranteed to lie in the post-fault,
        post-wave-arrival portion of the window.
        """
        if "post_fault_start" in targets and targets["post_fault_start"] is not None:
            idx = targets["post_fault_start"]
            if torch.is_tensor(idx):
                idx = int(idx.min().item())
            return max(0, min(int(idx), max(0, seq_len - 4)))
        if self.post_fault_start_idx is not None:
            return max(0, min(int(self.post_fault_start_idx), max(0, seq_len - 4)))
        # Final ~20% of window (e.g., last 51 samples of 256 -> [205:256]):
        # strictly post-fault & post-arrival across all window placements (30, 176, 196)
        # and all line lengths up to 350 km (max 1.2 ms = 12 samples transit delay).
        post_len = max(16, seq_len // 5)
        return max(0, seq_len - post_len)

    @staticmethod
    def _identify_faulted_phase(i_abc: torch.Tensor, post_start: int) -> torch.Tensor:
        """
        Select the dominant faulted phase index per sample (shape ``(B,)``)
        based on post-fault current surge relative to the pre-fault slice.
        """
        i_post = i_abc[:, :, post_start:]
        i_rms_post = torch.sqrt(torch.mean(i_post ** 2, dim=-1) + 1e-8)  # (B, P)

        pre_end = max(4, min(24, post_start))
        if pre_end > 0 and post_start >= 4:
            i_pre = i_abc[:, :, :pre_end]
            i_rms_pre = torch.sqrt(torch.mean(i_pre ** 2, dim=-1) + 1e-8)
            i_surge = torch.clamp(i_rms_post - i_rms_pre, min=0.0)
            score = i_surge + 0.1 * i_rms_post
        else:
            score = i_rms_post
        return torch.argmax(score, dim=1)  # (B,)

    def forward(self, model_outputs: dict, targets: dict, line_physics=None) -> dict:
        """
        Compute multiphysics composite loss and per-component breakdown.

        Args:
            model_outputs: Dict with ``'logits'``, ``'xi_f'``, ``'rho_f'``, and
                optional ``'reconstructed_fields'``.
            targets: Dict with ``'class_id'``, ``'xi_f'``, ``'rho_f'``, and optional
                ``'x'``, ``'is_hif'``, ``'r_f_ohm'``, ``'tau'``, ``'post_fault_start'``.
            line_physics: Optional ``SimilitudeTransformer``, ``LineParameters``, or
                dict providing ``alpha_star``, ``beta_star``, ``dtau``, ``dt``, ``z_c``.

        Returns:
            Dict containing ``total_loss``, ``loss_class``, ``loss_loc``, ``loss_res``,
            ``loss_recon``, ``loss_pde``, ``loss_bc``, and ``loss_hif``.
        """
        logits = model_outputs["logits"]
        pred_xi = model_outputs["xi_f"]
        pred_rho = model_outputs["rho_f"]
        fields = model_outputs.get("reconstructed_fields", None)

        device = logits.device
        dtype = logits.dtype

        target_class = targets["class_id"].to(device)
        target_xi = targets["xi_f"].to(device=device, dtype=dtype)
        target_rho = targets["rho_f"].to(device=device, dtype=dtype)

        alpha_star, beta_star, gamma_star, dtau, dt, z_c, z_line = self._extract_physics_params(
            line_physics=line_physics,
            targets=targets,
            device=device,
            dtype=dtype,
        )

        # 1. Classification Loss (11 classes: Normal + 10 Fault Types)
        loss_class = self.ce_loss(logits, target_class)

        # 2. Location Loss (xi_f in [0, 1]) — proper per-sample fault-masked mean
        fault_mask = (target_class > 0).to(dtype)
        n_faults = torch.clamp(torch.sum(fault_mask), min=1.0)

        per_sample_loc = self.huber_loss(pred_xi, target_xi)
        loss_loc = torch.sum(per_sample_loc * fault_mask) / n_faults

        # 3. Normalized Resistance Loss (log1p scale over 0.1–500 Ohm) — proper masked mean
        log_pred_rho = torch.log1p(torch.clamp(pred_rho, min=0.0))
        log_target_rho = torch.log1p(torch.clamp(target_rho, min=0.0))
        per_sample_res = self.huber_loss(log_pred_rho, log_target_rho)
        loss_res = torch.sum(per_sample_res * fault_mask) / n_faults

        # 4. Field Reconstruction Loss — prevents reconstructed_fields collapse to ~0
        loss_recon = torch.tensor(0.0, device=device, dtype=dtype)
        input_x = targets.get("x", None)
        if input_x is not None:
            input_x = input_x.to(device=device, dtype=dtype)
        if fields is not None and input_x is not None and fields.shape == input_x.shape:
            loss_recon = F.mse_loss(fields, input_x)

        # 5. Dimensionless Telegrapher & Sequence-Wave PDE Residual Loss
        loss_pde = torch.tensor(0.0, device=device, dtype=dtype)
        if fields is not None and fields.shape[-1] > 2:
            v_star, v0_star, i_star, i0_star = self._split_vi_channels(fields)

            # 5a. Exact Fortescue zero-sequence consistency: v0* = mean(v_abc*), i0* = mean(i_abc*)
            loss_seq = torch.tensor(0.0, device=device, dtype=dtype)
            if v0_star is not None and i0_star is not None:
                res_v0 = v0_star - torch.mean(v_star, dim=1)
                res_i0 = i0_star - torch.mean(i_star, dim=1)
                loss_seq = torch.mean(res_v0 ** 2) + torch.mean(res_i0 ** 2)

            # 5b. Properly scaled temporal finite differences in dimensionless time tau:
            # Lossy Telegrapher wave operator (d^2/dtau^2 + 2*alpha* d/dtau + beta*^2)
            # multiplied by dtau for step-size conditioning; SmoothL1 preserves sharp wavefronts.
            dv_dtau = (v_star[:, :, 2:] - v_star[:, :, :-2]) / (2.0 * dtau)
            di_dtau = (i_star[:, :, 2:] - i_star[:, :, :-2]) / (2.0 * dtau)
            d2v_dtau2 = (v_star[:, :, 2:] - 2.0 * v_star[:, :, 1:-1] + v_star[:, :, :-2]) / (dtau ** 2)
            d2i_dtau2 = (i_star[:, :, 2:] - 2.0 * i_star[:, :, 1:-1] + i_star[:, :, :-2]) / (dtau ** 2)

            v_mid = v_star[:, :, 1:-1]
            i_mid = i_star[:, :, 1:-1]

            res_v = dtau * (d2v_dtau2 + 2.0 * alpha_star * dv_dtau + (beta_star ** 2) * v_mid)
            res_i = dtau * (d2i_dtau2 + 2.0 * alpha_star * di_dtau + (beta_star ** 2) * i_mid)

            # Coupled Bergeron characteristic waves w+ = v* + i*, w- = v* - i*
            res_wp = 0.5 * (res_v + res_i)
            res_wm = 0.5 * (res_v - res_i)

            zeros_v = torch.zeros_like(res_v)
            loss_wave = 0.5 * (
                F.smooth_l1_loss(res_v, zeros_v, beta=0.5)
                + F.smooth_l1_loss(res_i, zeros_v, beta=0.5)
            )
            loss_coupled = 0.5 * (
                F.smooth_l1_loss(res_wp, zeros_v, beta=0.5)
                + F.smooth_l1_loss(res_wm, zeros_v, beta=0.5)
            )
            loss_pde = loss_seq + 0.5 * (loss_wave + loss_coupled)

        # 6. Fault Boundary Condition Loss — strictly masked by fault_mask, post-fault faulted phase only
        loss_bc = torch.tensor(0.0, device=device, dtype=dtype)
        if input_x is not None and input_x.shape[-1] >= 4 and torch.sum(fault_mask) > 0:
            v_in, _, i_in, _ = self._split_vi_channels(input_x)
            post_start = self._get_post_fault_start(input_x.shape[-1], targets)
            fault_ph = self._identify_faulted_phase(i_in.detach(), post_start)  # (B,)

            v_post = v_in[:, :, post_start:]
            i_post = i_in[:, :, post_start:]
            v_rms_ph = torch.sqrt(torch.mean(v_post ** 2, dim=-1) + 1e-8)
            i_rms_ph = torch.sqrt(torch.mean(i_post ** 2, dim=-1) + 1e-8)

            v_faulted = v_rms_ph.gather(1, fault_ph.unsqueeze(1)).squeeze(1)
            i_faulted = torch.clamp(i_rms_ph.gather(1, fault_ph.unsqueeze(1)).squeeze(1), min=1e-3)
            z_app_post = (v_faulted / i_faulted).detach()

            # Dimensionless loop impedance ratio in SimilitudeTransformer |Z_1| basis
            # (rho_f = R_f / |Z_1|, i* = i * |Z_1| / V_base):
            # v*/i* = |Z_app| / |Z_1| = |xi_f * (2*alpha* + j*beta*) / gamma* + rho_f|
            z_pred_norm = torch.sqrt(
                (2.0 * alpha_star * pred_xi / gamma_star + torch.clamp(pred_rho, min=0.0)) ** 2
                + (beta_star * pred_xi / gamma_star) ** 2
                + 1e-8
            )
            per_sample_bc = F.smooth_l1_loss(
                torch.log1p(z_pred_norm),
                torch.log1p(z_app_post),
                beta=0.1,
                reduction="none",
            )
            loss_bc = torch.sum(per_sample_bc * fault_mask) / n_faults

        # 7. High-Impedance Fault (HIF) Nonlinear Arc & Harmonic Physics Loss
        loss_hif = torch.tensor(0.0, device=device, dtype=dtype)
        if "is_hif" in targets and targets["is_hif"] is not None:
            hif_mask = targets["is_hif"].to(device=device, dtype=dtype) * fault_mask
        elif "r_f_ohm" in targets and targets["r_f_ohm"] is not None:
            hif_mask = (targets["r_f_ohm"].to(device=device, dtype=dtype) >= 100.0).to(dtype) * fault_mask
        else:
            hif_thresh = self.hif_rho_threshold if self.hif_rho_threshold is not None else (100.0 / z_line)
            hif_mask = (target_rho >= hif_thresh).to(dtype) * fault_mask

        hif_indices = torch.nonzero(hif_mask > 0.5, as_tuple=False).squeeze(-1)
        if fields is not None and hif_indices.numel() > 0 and fields.shape[-1] > 4:
            post_start = self._get_post_fault_start(fields.shape[-1], targets)
            v_f_all, _, i_f_all, _ = self._split_vi_channels(fields)

            if input_x is not None and input_x.shape == fields.shape:
                _, _, i_ref_all, _ = self._split_vi_channels(input_x)
                fault_ph_hif = self._identify_faulted_phase(i_ref_all[hif_indices].detach(), post_start)
            else:
                fault_ph_hif = self._identify_faulted_phase(i_f_all[hif_indices].detach(), post_start)

            v_hif_post = v_f_all[hif_indices, :, post_start:]  # (K, P, T_post)
            i_hif_post = i_f_all[hif_indices, :, post_start:]  # (K, P, T_post)
            t_post = v_hif_post.shape[-1]

            if t_post > 2:
                gather_idx = fault_ph_hif.view(-1, 1, 1).expand(-1, 1, t_post)
                v_arc = v_hif_post.gather(1, gather_idx).squeeze(1)  # (K, T_post)
                i_arc = i_hif_post.gather(1, gather_idx).squeeze(1)  # (K, T_post)

                # Dimensionless Mayr-Cassie arc conductance ODE residual via MayrCassieArcModel
                p_inst = torch.abs(v_arc * i_arc)
                p_scale = torch.clamp(torch.mean(p_inst, dim=-1, keepdim=True), min=1e-4)
                sqrt_p = torch.sqrt(p_scale)
                u_norm = v_arc / sqrt_p
                i_norm = i_arc / sqrt_p
                g_norm = torch.clamp(torch.abs(i_arc) / (torch.abs(v_arc) + 0.05), min=0.05, max=3.0)

                dt_arc_norm = max(1e-3, dt / max(1e-6, self.arc_theta_s))
                raw_arc_res = self._dimless_arc_model.compute_arc_residual(
                    u_norm, i_norm, g_norm, dt=dt_arc_norm
                )
                loss_arc_ode = torch.log1p(torch.clamp(raw_arc_res, min=0.0))

                # Odd/high-order harmonic signature preservation on HIF reconstructed current
                if input_x is not None and input_x.shape == fields.shape and t_post >= 8:
                    _, _, i_in_all, _ = self._split_vi_channels(input_x)
                    i_in_post = i_in_all[hif_indices, :, post_start:]
                    i_in_faulted = i_in_post.gather(1, gather_idx).squeeze(1)

                    spec_pred = torch.abs(torch.fft.rfft(i_arc, dim=-1)) / float(t_post)
                    spec_true = torch.abs(torch.fft.rfft(i_in_faulted, dim=-1)) / float(t_post)
                    max_bin = min(12, spec_pred.shape[-1])
                    if max_bin > 1:
                        loss_harm = F.mse_loss(spec_pred[:, 1:max_bin], spec_true[:, 1:max_bin])
                        loss_hif = 0.5 * loss_arc_ode + 0.5 * loss_harm
                    else:
                        loss_hif = loss_arc_ode
                else:
                    loss_hif = loss_arc_ode

        # 8. Composite Multiphysics Loss
        total_loss = (
            self.lambda_class * loss_class
            + self.lambda_loc * loss_loc
            + self.lambda_res * loss_res
            + self.lambda_recon * loss_recon
            + self.lambda_pde * loss_pde
            + self.lambda_bc * loss_bc
            + self.lambda_hif * loss_hif
        )

        return {
            "total_loss": total_loss,
            "loss_class": loss_class,
            "loss_loc": loss_loc,
            "loss_res": loss_res,
            "loss_recon": loss_recon,
            "loss_pde": loss_pde,
            "loss_bc": loss_bc,
            "loss_hif": loss_hif,
        }
