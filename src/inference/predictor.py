import json
import numpy as np
from config.config import MODEL_PATH, project_path
from src.utils.logger import get_logger

logger = get_logger(__name__)


class GesturePredictor:
    def __init__(self, model_path=None):
        self.model_path = project_path(model_path or MODEL_PATH)
        self.model = None
        self.class_names = []
        self.error = ""
        try:
            if not self.model_path.is_file():
                raise FileNotFoundError("Model belum tersedia. Latih model terlebih dahulu.")
            with self.model_path.with_name("class_names.json").open(encoding="utf-8") as stream:
                names = json.load(stream)
            if not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names) or len(set(names)) != len(names):
                raise ValueError("class_names.json tidak valid")
            import tensorflow as tf
            model = tf.keras.models.load_model(self.model_path, compile=False)
            if model.output_shape[-1] != len(names):
                raise ValueError("Jumlah kelas tidak sesuai output model")
            self.class_names = names
            self.model = model
        except Exception as exc:
            self.error = str(exc)
            logger.warning("Model tidak siap: %s", self.error)

    def predict(self, images_batch):
        if self.model is None:
            return None
        return np.asarray(self.model(images_batch, training=False))

    def predict_single(self, image):
        if self.model is None:
            return {"gesture": None, "confidence": 0.0}
        preds = self.predict(image)
        if preds.shape != (1, len(self.class_names)) or not np.isfinite(preds).all():
            raise ValueError("Output probabilitas model tidak valid")
        if (preds < 0).any() or (preds > 1).any() or not np.isclose(preds[0].sum(), 1, atol=1e-3):
            raise ValueError("Model harus menghasilkan probabilitas softmax")
        index = int(np.argmax(preds[0]))
        return {
            "gesture": self.class_names[index], "confidence": float(preds[0][index]),
            "class_index": index,
            "all_probabilities": dict(zip(self.class_names, map(float, preds[0]))),
        }
