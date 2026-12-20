# -*- coding: utf-8 -*-
"""
IEC 61850 Substation Automation Interface Emulation
Emulates Process Bus Sampled Values (SV - IEC 61850-9-2LE) stream ingestion
and GOOSE message publication for ultra-fast digital substation trip execution.
"""

import time
import struct
from typing import Sequence, Union
import numpy as np


class IEC61850ProcessBusInterface:
    # IEC 61850-9-2LE PhsMeas1 scaling:
    #   Voltage: 10 mV / LSB (x100) — avoids int32 overflow even on 765 kV transient peaks (>2 MV)
    #   Current:  1 mA / LSB (x1000)
    VOLTAGE_SCALE = 100.0
    CURRENT_SCALE = 1000.0

    INT32_MIN = -2147483648
    INT32_MAX = 2147483647
    UINT32_MAX = 4294967295

    # Packed payload: SampleCount (uint16 'H'), 6x (int32 'i' value, uint32 'I' quality) -> 50 bytes
    SV_FRAME_FORMAT = ">HiIiIiIiIiIiI"
    SV_FRAME_SIZE = struct.calcsize(SV_FRAME_FORMAT)

    NO_FAULT_TYPES = ("NORMAL", "NO_FAULT", "NONE")

    def __init__(self, app_id: int = 0x4000, sv_id: str = "MU_SUBSTATION_BAY01"):
        self.app_id = app_id
        self.sv_id = sv_id
        self.sample_count = 0
        self.published_goose = []

    @classmethod
    def _clamp_int32(cls, value: float) -> int:
        scaled = int(round(float(value)))
        if scaled < cls.INT32_MIN:
            return cls.INT32_MIN
        if scaled > cls.INT32_MAX:
            return cls.INT32_MAX
        return scaled

    @classmethod
    def _clamp_uint32(cls, value: int) -> int:
        q = int(value)
        if q < 0:
            return 0
        if q > cls.UINT32_MAX:
            return cls.UINT32_MAX
        return q

    def pack_sv_frame(
        self,
        v_a: float, v_b: float, v_c: float,
        i_a: float, i_b: float, i_c: float,
        quality: Union[int, Sequence[int]] = 0
    ) -> bytes:
        """
        Packs instantaneous 3-phase voltages [V] and currents [A] into an emulated
        IEC 61850-9-2LE APDU payload.

        Scaling (IEC 61850-9-2LE):
          - Voltage: 10 mV/LSB (x100), clamped to int32 [-2147483648, 2147483647]
          - Current:  1 mA/LSB (x1000), clamped to int32 [-2147483648, 2147483647]
          - Quality: unsigned 32-bit integer ('I') per channel
        """
        self.sample_count = (self.sample_count + 1) % 4000

        va_int = self._clamp_int32(v_a * self.VOLTAGE_SCALE)
        vb_int = self._clamp_int32(v_b * self.VOLTAGE_SCALE)
        vc_int = self._clamp_int32(v_c * self.VOLTAGE_SCALE)
        ia_int = self._clamp_int32(i_a * self.CURRENT_SCALE)
        ib_int = self._clamp_int32(i_b * self.CURRENT_SCALE)
        ic_int = self._clamp_int32(i_c * self.CURRENT_SCALE)

        if isinstance(quality, (tuple, list, np.ndarray)):
            if len(quality) != 6:
                raise ValueError(f"Expected 6 channel quality values, got {len(quality)}.")
            q_va, q_vb, q_vc, q_ia, q_ib, q_ic = (self._clamp_uint32(q) for q in quality)
        else:
            q_val = self._clamp_uint32(quality)
            q_va = q_vb = q_vc = q_ia = q_ib = q_ic = q_val

        payload = struct.pack(
            self.SV_FRAME_FORMAT,
            self.sample_count,
            va_int, q_va,
            vb_int, q_vb,
            vc_int, q_vc,
            ia_int, q_ia,
            ib_int, q_ib,
            ic_int, q_ic
        )
        return payload

    def unpack_sv_frame(self, payload: bytes) -> dict:
        """
        Unpacks an IEC 61850-9-2LE SV frame payload back to sample_count,
        3-phase voltages [V], 3-phase currents [A], and per-channel uint32 qualities.
        """
        if len(payload) != self.SV_FRAME_SIZE:
            raise ValueError(
                f"Invalid SV frame length: expected {self.SV_FRAME_SIZE} bytes, got {len(payload)}."
            )

        (
            sample_count,
            va_int, q_va,
            vb_int, q_vb,
            vc_int, q_vc,
            ia_int, q_ia,
            ib_int, q_ib,
            ic_int, q_ic
        ) = struct.unpack(self.SV_FRAME_FORMAT, payload)

        v_a = va_int / self.VOLTAGE_SCALE
        v_b = vb_int / self.VOLTAGE_SCALE
        v_c = vc_int / self.VOLTAGE_SCALE
        i_a = ia_int / self.CURRENT_SCALE
        i_b = ib_int / self.CURRENT_SCALE
        i_c = ic_int / self.CURRENT_SCALE

        return {
            "sample_count": sample_count,
            "voltages": (v_a, v_b, v_c),
            "currents": (i_a, i_b, i_c),
            "qualities": (q_va, q_vb, q_vc, q_ia, q_ib, q_ic),
            "v_a": v_a,
            "v_b": v_b,
            "v_c": v_c,
            "i_a": i_a,
            "i_b": i_b,
            "i_c": i_c,
        }

    def publish_goose_trip(
        self,
        fault_type: str,
        fault_location_km: float,
        latency_ms: float,
        relay_zone: int = 1
    ) -> dict:
        """
        Publishes an IEC 61850 GOOSE trip message to trip Circuit Breakers.
        Guards against healthy / NORMAL states so a healthy line is never tripped.
        """
        ft = str(fault_type).upper().strip()
        if not ft or ft in self.NO_FAULT_TYPES:
            return {
                "timestamp": time.time(),
                "event": "NO_TRIP_HEALTHY_LINE",
                "fault_type": ft if ft else "NORMAL",
                "fault_location_km": 0.0,
                "relay_zone": 0,
                "trip_latency_ms": round(float(latency_ms), 2),
                "status": "BLOCKED_NO_FAULT",
                "trip_issued": False,
            }

        goose_message = {
            "timestamp": time.time(),
            "event": "CIRCUIT_BREAKER_TRIP_COMMAND",
            "fault_type": ft,
            "fault_location_km": round(float(fault_location_km), 2),
            "relay_zone": int(relay_zone),
            "trip_latency_ms": round(float(latency_ms), 2),
            "status": "ISSUED_CONFIRMED",
            "trip_issued": True,
        }
        self.published_goose.append(goose_message)
        return goose_message
