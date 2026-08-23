"""Energy sampling on Apple silicon, and why it is the delicate part.

Two real instruments, tried in order:

  powermetrics  the correct tool. Reports SoC package power (CPU + GPU + ANE) at a
                fixed interval. Needs root, so the harness launches it with sudo and
                reads its stream. This is the primary path.
  battery       fully unprivileged fallback. On battery power, ioreg exposes
                InstantAmperage and Voltage, whose product is real instantaneous
                system power. Only meaningful while discharging: on AC the amperage
                reads zero, so this path refuses to report a number rather than
                report zero.

Both integrate power over the wall-clock span of a generation to get joules, and
both measure the whole machine, so every run is bracketed by idle baselines that
are subtracted. A run whose two baselines disagree beyond a tolerance is discarded,
because that means the thermal or background state moved under it.
"""
from __future__ import annotations

import plistlib
import re
import shutil
import subprocess
import threading
import time


class PowerSampler:
    """Base: a sampler runs in a thread, accumulating (timestamp, watts) readings."""

    interval_s = 0.1

    def __init__(self):
        self._samples: list[tuple[float, float]] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _read_watts(self) -> float | None:
        raise NotImplementedError

    def _loop(self):
        while not self._stop.is_set():
            watts = self._read_watts()
            if watts is not None:
                self._samples.append((time.time(), watts))
            self._stop.wait(self.interval_s)

    def start(self):
        self._samples = []
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> list[tuple[float, float]]:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)
        return list(self._samples)

    @staticmethod
    def integrate(samples: list[tuple[float, float]]) -> tuple[float, float, float]:
        """Return (joules, mean_watts, seconds) via trapezoidal integration."""
        if len(samples) < 2:
            return 0.0, 0.0, 0.0
        joules = 0.0
        for (t0, w0), (t1, w1) in zip(samples, samples[1:]):
            joules += (w0 + w1) / 2 * (t1 - t0)
        span = samples[-1][0] - samples[0][0]
        return joules, (joules / span if span else 0.0), span


class BatterySampler(PowerSampler):
    """Unprivileged: instantaneous power from ioreg, valid only on battery."""

    name = "battery"

    def _read_watts(self) -> float | None:
        try:
            out = subprocess.check_output(
                ["ioreg", "-r", "-c", "AppleSmartBattery", "-w0"], text=True, timeout=2
            )
        except Exception:
            return None
        amps = _search_int(out, "InstantAmperage")
        volts = _search_int(out, "Voltage")
        external = "\"ExternalConnected\" = Yes" in out
        if amps is None or volts is None or external:
            return None
        # InstantAmperage is signed mA (negative while discharging); Voltage is mV.
        return abs(amps) / 1000.0 * volts / 1000.0

    @staticmethod
    def usable() -> bool:
        try:
            out = subprocess.check_output(
                ["ioreg", "-r", "-c", "AppleSmartBattery", "-w0"], text=True, timeout=2
            )
        except Exception:
            return False
        return "\"ExternalConnected\" = No" in out and _search_int(out, "InstantAmperage") is not None


class PowermetricsSampler(PowerSampler):
    """Privileged: SoC package power from powermetrics. The primary instrument."""

    name = "powermetrics"

    def __init__(self, sudo: bool = True):
        super().__init__()
        self.sudo = sudo
        self._proc: subprocess.Popen | None = None

    def start(self):
        self._samples = []
        cmd = ["powermetrics", "--samplers", "cpu_power", "-i", str(int(self.interval_s * 1000)), "-f", "plist"]
        if self.sudo:
            cmd = ["sudo", "-n"] + cmd
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self._stop.clear()
        self._thread = threading.Thread(target=self._drain, daemon=True)
        self._thread.start()

    def _drain(self):
        # powermetrics streams one plist per interval, separated by a null byte.
        buffer = b""
        assert self._proc and self._proc.stdout
        for chunk in iter(lambda: self._proc.stdout.read(4096), b""):
            if self._stop.is_set():
                break
            buffer += chunk
            while b"\x00" in buffer:
                doc, buffer = buffer.split(b"\x00", 1)
                watts = _parse_powermetrics(doc)
                if watts is not None:
                    self._samples.append((time.time(), watts))

    def stop(self) -> list[tuple[float, float]]:
        self._stop.set()
        if self._proc:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=2)
            except Exception:
                self._proc.kill()
        return list(self._samples)

    @staticmethod
    def usable() -> bool:
        if not shutil.which("powermetrics"):
            return False
        try:
            subprocess.check_output(
                ["sudo", "-n", "powermetrics", "-n", "1", "-i", "100", "--samplers", "cpu_power"],
                stderr=subprocess.STDOUT, timeout=5,
            )
            return True
        except Exception:
            return False


def _search_int(text: str, key: str) -> int | None:
    m = re.search(rf'"{key}"\s*=\s*(-?\d+)', text)
    return int(m.group(1)) if m else None


def _parse_powermetrics(doc: bytes) -> float | None:
    start = doc.find(b"<?xml")
    if start == -1:
        return None
    try:
        parsed = plistlib.loads(doc[start:])
    except Exception:
        return None
    # Combined package power in milliwatts across recent macOS versions.
    for key in ("combined_power", "package_watts"):
        if key in parsed:
            value = parsed[key]
            return value / 1000.0 if key == "combined_power" else float(value)
    processor = parsed.get("processor", {})
    if "combined_power" in processor:
        return processor["combined_power"] / 1000.0
    if "package_watts" in processor:
        return float(processor["package_watts"])
    return None


def best_sampler():
    """The most accurate sampler available right now, or None."""
    if PowermetricsSampler.usable():
        return PowermetricsSampler()
    if BatterySampler.usable():
        return BatterySampler()
    return None


def sampler_status() -> dict:
    return {
        "powermetrics": PowermetricsSampler.usable(),
        "battery": BatterySampler.usable(),
    }
