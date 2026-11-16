import os
import tensorflow as tf
import json
from pathlib import Path
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau, CSVLogger
from config.config import TRAIN_EPOCHS, TRAIN_LEARNING_RATE, TRAIN_FINE_TUNE_LR, MODEL_PATH, BEST_MODEL_PATH, GESTURE_CLASSES, project_path
from src.training.build_model import build_model, unfreeze_top_layers
from src.utils.logger import get_logger

logger = get_logger(__name__)


class TrainModel:
    def __init__(self, train_data, val_data, test_data=None, output_dir="models"):
        self.output_dir = project_path(output_dir)
        self.best_model_path = self.output_dir / "best_model.keras"
        self.train_data = train_data
        self.val_data = val_data
        self.test_data = test_data
        self.model = None
        self.history = None
        self.combined_history = {}

    def build(self):
        self.model, base_model = build_model()
        logger.info("Model berhasil dibangun")
        self.base_model = base_model
        return self.model

    def train_transfer_learning(self, epochs=TRAIN_EPOCHS):
        if self.model is None:
            self.build()

        callbacks = self._get_callbacks("transfer_learning")

        logger.info("Memulai transfer learning...")
        self.history = self.model.fit(
            self.train_data,
            validation_data=self.val_data,
            epochs=epochs,
            callbacks=callbacks,
            verbose=1,
        )

        self._save_history("transfer_learning_history.json")
        return self.history

    def fine_tune(self, epochs=20, unfreeze_layers=20):
        if self.model is None:
            raise ValueError("Model belum dibangun. Jalankan build() terlebih dahulu.")

        logger.info(f"Memulai fine-tuning dengan {unfreeze_layers} layer terakhir terbuka...")

        baseline = self.model.evaluate(self.val_data, verbose=0)[1]
        previous_weights = self.model.get_weights()
        self.base_model = unfreeze_top_layers(self.base_model, unfreeze_layers)

        self.model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=TRAIN_FINE_TUNE_LR),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )

        callbacks = self._get_callbacks("fine_tune")

        self.history = self.model.fit(
            self.train_data,
            validation_data=self.val_data,
            epochs=epochs,
            callbacks=callbacks,
            verbose=1,
        )

        self._save_history("fine_tune_history.json")
        if self.model.evaluate(self.val_data, verbose=0)[1] < baseline:
            self.model.set_weights(previous_weights)
            logger.info("Model transfer learning dipertahankan karena validasi lebih baik")
        self.model.save(self.best_model_path)
        return self.history

    def _get_callbacks(self, stage):
        (self.output_dir / "logs").mkdir(parents=True, exist_ok=True)

        self.output_dir.mkdir(parents=True, exist_ok=True)
        callbacks = [
            ModelCheckpoint(
                self.best_model_path,
                monitor="val_accuracy",
                save_best_only=True,
                verbose=1,
            ),
            EarlyStopping(
                monitor="val_accuracy",
                patience=10,
                restore_best_weights=True,
                verbose=1,
            ),
            ReduceLROnPlateau(
                monitor="val_loss",
                factor=0.5,
                patience=5,
                min_lr=1e-6,
                verbose=1,
            ),
            CSVLogger(
                (self.output_dir / "logs" / f"{stage}_log.csv"),
                append=False,
            ),
        ]
        return callbacks

    def save_model(self, path=None):
        if self.model is None:
            raise ValueError("Model belum dibangun.")
        path = project_path(path) if path is not None else self.output_dir / "hand_gesture_model.keras"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(path)
        logger.info(f"Model disimpan ke {path}")

        class_names_path = path.with_name("class_names.json")
        class_names_path.parent.mkdir(parents=True, exist_ok=True)
        with open(class_names_path, "w") as f:
            names = sorted(self.train_data.class_indices, key=self.train_data.class_indices.get)
            json.dump(names, f, indent=4)

    def _save_history(self, filename):
        if self.history is None:
            return
        hist = self.history.history
        for key, values in hist.items():
            self.combined_history.setdefault(key, []).extend(map(float, values))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "training_history.json").write_text(json.dumps(self.combined_history, indent=4))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        with open(self.output_dir / filename, "w") as f:
            json.dump({k: [float(v) for v in vals] for k, vals in hist.items()}, f, indent=4)

