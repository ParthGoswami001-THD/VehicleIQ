"""Three-model anomaly detection ensemble.

Models:
  1. Isolation Forest (global statistical outlier detection)
  2. Local Outlier Factor (local density-based detection)
  3. Rolling z-score (per-signal sliding window, 30 readings, 3σ threshold)

Decision: majority vote — 2/3 models flag → anomaly.
Severity: physics threshold layer applied after ensemble vote.
"""
from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, field

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor

from app.core.vss_mapper import ALL_VSS_PATHS, get_physics_severity

_ISOLATION_CONTAMINATION = 0.04
_LOF_CONTAMINATION = 0.05
_ZSCORE_WINDOW = 30
_ZSCORE_THRESHOLD = 3.0
_MIN_SAMPLES_FOR_ML = 20  # need enough history before ML models are reliable


@dataclass
class SignalBuffer:
    """Per-signal rolling window for z-score calculation."""
    window: deque = field(default_factory=lambda: deque(maxlen=_ZSCORE_WINDOW))

    def push(self, value: float) -> None:
        self.window.append(value)

    def z_score(self, value: float) -> float:
        if len(self.window) < 5:
            return 0.0
        arr = np.array(self.window)
        std = arr.std()
        if std < 1e-9:
            return 0.0
        return abs((value - arr.mean()) / std)


class AnomalyEngine:
    """Stateful per-vehicle anomaly detector.

    Thread-safe via a reentrant lock — Celery workers may call from multiple threads.
    """

    def __init__(self, vin: str) -> None:
        self.vin = vin
        self._lock = threading.RLock()
        self._history: list[dict[str, float]] = []  # list of {path: value} dicts
        self._signal_buffers: dict[str, SignalBuffer] = {
            p: SignalBuffer() for p in ALL_VSS_PATHS
        }
        self._if_model: IsolationForest | None = None
        self._lof_model: LocalOutlierFactor | None = None

    def _feature_vector(self, signals: dict[str, float]) -> list[float]:
        return [signals.get(p, 0.0) for p in sorted(ALL_VSS_PATHS)]

    def _train_if(self) -> None:
        if len(self._history) < _MIN_SAMPLES_FOR_ML:
            return
        X = np.array([self._feature_vector(h) for h in self._history])
        self._if_model = IsolationForest(
            contamination=_ISOLATION_CONTAMINATION,
            n_estimators=100,
            random_state=42,
            n_jobs=-1,
        )
        self._if_model.fit(X)

    def detect(self, signals: dict[str, float]) -> dict[str, tuple[bool, str, float]]:
        """Run ensemble detection on a snapshot of VSS signals.

        Returns: {path: (is_anomaly, severity, confidence)}
        """
        results: dict[str, tuple[bool, str, float]] = {}

        with self._lock:
            self._history.append(signals)
            if len(self._history) > 5000:
                self._history = self._history[-2000:]

            # Retrain IF every 100 new samples
            if len(self._history) % 100 == 0:
                self._train_if()

            # Build feature vector for ML models
            fv = np.array([self._feature_vector(signals)])

            for path, value in signals.items():
                buf = self._signal_buffers.get(path)
                if buf is None:
                    buf = SignalBuffer()
                    self._signal_buffers[path] = buf

                # Model 1: rolling z-score
                z = buf.z_score(value)
                zscore_flag = z >= _ZSCORE_THRESHOLD
                buf.push(value)

                # Model 2: Isolation Forest (global, shared across all paths)
                if_flag = False
                if self._if_model is not None and len(self._history) >= _MIN_SAMPLES_FOR_ML:
                    pred = self._if_model.predict(fv)[0]
                    if_flag = pred == -1

                # Model 3: LOF (computed per-batch — expensive, run on full history)
                lof_flag = False
                if len(self._history) >= _MIN_SAMPLES_FOR_ML:
                    try:
                        X = np.array([self._feature_vector(h) for h in self._history[-200:]])
                        lof = LocalOutlierFactor(
                            n_neighbors=min(20, len(X) - 1),
                            contamination=_LOF_CONTAMINATION,
                        )
                        preds = lof.fit_predict(X)
                        lof_flag = preds[-1] == -1
                    except Exception:
                        lof_flag = False

                # Majority vote
                votes = sum([zscore_flag, if_flag, lof_flag])
                is_anomaly = votes >= 2

                # Confidence: proportion of models that agreed
                confidence = votes / 3.0

                severity = "normal"
                if is_anomaly:
                    physics_severity = get_physics_severity(path, value)
                    if physics_severity != "normal":
                        severity = physics_severity
                    else:
                        severity = "advisory"

                results[path] = (is_anomaly, severity, confidence)

        return results


# ── Per-vehicle engine registry ───────────────────────────────────────────────
# Engines are held in-process memory in the Celery worker.
# Each worker process maintains its own state — acceptable for the demo scale.

_engines: dict[str, AnomalyEngine] = {}
_registry_lock = threading.Lock()


def get_engine(vin: str) -> AnomalyEngine:
    with _registry_lock:
        if vin not in _engines:
            _engines[vin] = AnomalyEngine(vin)
        return _engines[vin]
