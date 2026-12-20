# -*- coding: utf-8 -*-
"""
In-Context Online Kalman Adaptation Layer

Continuously tracks and compensates systematic residual estimation bias (e.g.,
due to conductor aging, seasonal sag/temperature drift, or CT/VT calibration
offsets on an unseen transmission corridor) without gradient backpropagation or
neural network weight modification.

Workflow:
  1. During live streaming inference (before ground-truth inspection), call
     ``predict_with_bias(pino_prediction)`` to apply the current tracked bias.
  2. When a post-fault inspection or calibration-reference measurement arrives,
     call ``update(pino_prediction, measured_reference)`` to assimilate the
     innovation and refine the scalar bias state and its error covariance.
"""

from __future__ import annotations


class InContextKalmanAdapter:
    """
    1D Recursive Kalman Bias Tracker for zero-shot PINO inference adaptation.

    State model (random-walk bias drift):
        b_k = b_{k-1} + w_k,   w_k ~ N(0, Q)
    Observation model (post-fault / calibration reference innovation):
        y_k = (measured_reference_k - pino_prediction_k) = b_k + v_k,   v_k ~ N(0, R)
    """

    def __init__(
        self,
        process_noise_cov: float = 1e-4,
        measurement_noise_cov: float = 5e-3,
        initial_bias: float = 0.0,
        initial_error_cov: float = 1.0,
    ):
        """
        Args:
            process_noise_cov: Process noise variance Q governing bias drift rate.
            measurement_noise_cov: Observation noise variance R for reference measurements.
            initial_bias: Initial residual bias estimate b_0.
            initial_error_cov: Initial state error variance P_0.
        """
        self.q = float(process_noise_cov)
        self.r = float(measurement_noise_cov)
        self._initial_error_cov = float(initial_error_cov)
        self.bias_estimate = float(initial_bias)
        self.error_cov = float(initial_error_cov)
        self.n_updates = 0

    def reset(self) -> None:
        """Reset bias estimate, error covariance, and update counter."""
        self.bias_estimate = 0.0
        self.error_cov = self._initial_error_cov
        self.n_updates = 0

    def predict_with_bias(self, pino_prediction: float) -> float:
        """
        Apply the current tracked bias estimate to a live streaming PINO prediction
        without updating filter state.

        Args:
            pino_prediction: Raw scalar PINO prediction (e.g., xi_f or x_f_km).

        Returns:
            Bias-compensated prediction ``float(pino_prediction) + self.bias_estimate``.
        """
        return float(pino_prediction) + self.bias_estimate

    def update(self, pino_prediction: float, measured_reference: float) -> float:
        """
        Assimilate a post-fault or calibration-reference observation to update
        the online bias estimate and error covariance.

        Args:
            pino_prediction: Raw scalar prediction produced by PINO.
            measured_reference: Verified post-fault or calibration reference value.

        Returns:
            Corrected, debiased prediction after incorporating the observation.
        """
        pino_val = float(pino_prediction)
        ref_val = float(measured_reference)

        # Residual innovation (observed systematic offset)
        innovation = ref_val - pino_val

        # Time update (Predict)
        p_pred = self.error_cov + self.q

        # Measurement update (Correct)
        kalman_gain = p_pred / (p_pred + self.r)
        self.bias_estimate += kalman_gain * (innovation - self.bias_estimate)
        self.error_cov = (1.0 - kalman_gain) * p_pred
        self.n_updates += 1

        # Corrected prediction
        return pino_val + self.bias_estimate

    def get_state(self) -> dict[str, float | int]:
        """Return a snapshot of the internal Kalman filter state."""
        return {
            "bias_estimate": self.bias_estimate,
            "error_cov": self.error_cov,
            "n_updates": self.n_updates,
        }
