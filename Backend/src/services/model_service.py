"""
Prediction model adapter.

This file belongs to the backend/orchestration layer. It loads the saved Keras
traffic prediction model and exposes a small, stable API for workers.
"""
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

MODEL_SRC_DIR = Path(__file__).resolve().parents[3] / "models" / "src"
if str(MODEL_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_SRC_DIR))

try:
    from config import FEATURE_COLUMNS, LOOKBACK_STEPS, SAVE_MODELS_DIR
except ImportError:
    FEATURE_COLUMNS = ["hour", "holiday", "weather_encoded", "traffic_volume", "y_hat_prophet"]
    LOOKBACK_STEPS = 6
    SAVE_MODELS_DIR = str(Path(__file__).resolve().parents[3] / "models" / "save_models")


DEFAULT_MODEL_PATH = Path(SAVE_MODELS_DIR) / "hybrid_prophet_lstm.keras"
CLASS_NAMES = {
    0: "low",
    1: "normal",
    2: "congested",
}


class PredictionModelService:
    """Load and call the Keras LSTM prediction model."""

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.model_loaded = False
        self.model_path = Path(model_path or os.getenv("MODEL_PATH", str(DEFAULT_MODEL_PATH)))
        self.lookback_steps = LOOKBACK_STEPS
        self.feature_columns = list(FEATURE_COLUMNS)

        if self.model_path.exists():
            self._load_model()
        else:
            print(f"Prediction model not found at {self.model_path}. Mock predictions will be used.")

    @property
    def input_shape(self) -> tuple[int, int]:
        return self.lookback_steps, len(self.feature_columns)

    def _load_model(self) -> None:
        try:
            from tensorflow.keras.models import load_model

            self.model = load_model(self.model_path)
            self.model_loaded = True
            print(f"Prediction model loaded from {self.model_path}")
        except Exception as exc:
            self.model = None
            self.model_loaded = False
            print(f"Prediction model loading failed: {exc}. Mock predictions will be used.")

    def prepare_sequence(self, data: np.ndarray) -> np.ndarray:
        """Return a batch shaped as [1, lookback_steps, feature_count]."""
        sequence = np.asarray(data, dtype=np.float32)
        if sequence.ndim != 2:
            raise ValueError("Prediction input must be a 2D array: [timesteps, features].")

        expected_steps, expected_features = self.input_shape
        if sequence.shape[1] != expected_features:
            raise ValueError(
                f"Prediction input must have {expected_features} features, got {sequence.shape[1]}."
            )

        if sequence.shape[0] < expected_steps:
            pad_count = expected_steps - sequence.shape[0]
            pad_row = sequence[:1] if sequence.size else np.zeros((1, expected_features), dtype=np.float32)
            sequence = np.vstack([np.repeat(pad_row, pad_count, axis=0), sequence])
        elif sequence.shape[0] > expected_steps:
            sequence = sequence[-expected_steps:]

        return np.expand_dims(sequence, axis=0)

    def predict_feature(self, data: np.ndarray) -> Optional[Dict[str, Any]]:
        """Predict traffic class probabilities for one sequence of features."""
        if not self.model_loaded or self.model is None:
            return None

        try:
            batch = self.prepare_sequence(data)
            probabilities = self.model.predict(batch, verbose=0)[0]
            predicted_class = int(np.argmax(probabilities))
            confidence = float(probabilities[predicted_class])

            return {
                "class_id": predicted_class,
                "class_name": CLASS_NAMES.get(predicted_class, str(predicted_class)),
                "confidence": confidence,
                "probabilities": [float(value) for value in probabilities],
            }
        except Exception as exc:
            print(f"Prediction failed: {exc}")
            return None


_service: Optional[PredictionModelService] = None


def get_prediction_service(model_path: Optional[str] = None) -> PredictionModelService:
    """Return a shared prediction service instance."""
    global _service
    if _service is None:
        _service = PredictionModelService(model_path)
    return _service


def predict_feature(data: np.ndarray, model_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Module-level prediction hook for code that imports a plain function."""
    return get_prediction_service(model_path).predict_feature(data)
