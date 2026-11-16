import os
import json
import csv
import numpy as np
import tensorflow as tf
from pathlib import Path
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, classification_report, confusion_matrix
)
from config.config import MODEL_PATH, GESTURE_CLASSES, EVALUATION_DIR, project_path
from src.dataset.dataset_loader import load_test_dataset
from src.dataset.participant_split import participant_from_path
from src.utils.logger import get_logger
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay

logger = get_logger(__name__)


class EvaluateModel:
    def __init__(self, model_path=None, output_dir=None):
        self.model_path = project_path(model_path or MODEL_PATH)
        self.model = None
        self.class_names = GESTURE_CLASSES
        self.output_dir = project_path(output_dir or EVALUATION_DIR)

    def load_model(self):
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Model tidak ditemukan: {self.model_path}")
        self.model = tf.keras.models.load_model(self.model_path, compile=False)
        with self.model_path.with_name("class_names.json").open(encoding="utf-8") as stream:
            self.class_names = json.load(stream)
        if set(self.class_names) != set(GESTURE_CLASSES) or len(self.class_names) != len(GESTURE_CLASSES):
            raise ValueError("Metadata kelas model tidak sesuai konfigurasi")
        if self.model.output_shape[-1] != len(self.class_names):
            raise ValueError("Dimensi output model tidak sesuai metadata kelas")
        logger.info(f"Model dimuat: {self.model_path}")

    def evaluate(self, test_dir="data/splits/test"):
        if self.model is None:
            self.load_model()

        X_test, y_test, paths = load_test_dataset(test_dir, return_paths=True)
        if not len(X_test):
            raise ValueError("Dataset testing kosong")
        y_test = np.array([self.class_names.index(GESTURE_CLASSES[int(i)]) for i in y_test])
        labels = list(range(len(self.class_names)))
        X_test = X_test.astype(np.float32)

        y_pred_probs = self.model.predict(X_test, verbose=1)
        y_pred = np.argmax(y_pred_probs, axis=1)

        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average="macro", labels=labels, zero_division=0)
        recall = recall_score(y_test, y_pred, average="macro", labels=labels, zero_division=0)
        f1 = f1_score(y_test, y_pred, average="macro", labels=labels, zero_division=0)

        report = classification_report(
            y_test, y_pred,
            target_names=self.class_names, labels=labels,
            zero_division=0
        )

        cm = confusion_matrix(y_test, y_pred, labels=labels)

        results = {
            "accuracy": float(accuracy),
            "precision": float(precision),
            "recall": float(recall),
            "f1_score": float(f1),
        }

        self.output_dir.mkdir(parents=True, exist_ok=True)

        with open(self.output_dir / "classification_report.txt", "w", encoding="utf-8") as f:
            f.write(report)

        with open(self.output_dir / "evaluation.json", "w") as f:
            json.dump(results, f, indent=4)

        self._plot_confusion_matrix(cm)
        per_class = classification_report(y_test, y_pred, labels=labels,
                                          target_names=self.class_names, zero_division=0, output_dict=True)
        (self.output_dir / 'per_class.json').write_text(json.dumps(per_class, indent=2), encoding='utf-8')
        people = [participant_from_path(p) or 'unknown' for p in paths]
        per_participant = {}
        for person in sorted(set(people)):
            mask = np.array([p == person for p in people])
            per_participant[person] = {
                'samples': int(mask.sum()), 'accuracy': float(accuracy_score(y_test[mask], y_pred[mask])),
                'report': classification_report(y_test[mask], y_pred[mask], labels=labels,
                                               target_names=self.class_names, zero_division=0, output_dict=True),
            }
        (self.output_dir / 'per_participant.json').write_text(json.dumps(per_participant, indent=2), encoding='utf-8')
        with (self.output_dir / 'predictions.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(['file', 'participant', 'actual', 'predicted', 'confidence', 'correct'])
            for path, person, truth, prediction, probabilities in zip(paths, people, y_test, y_pred, y_pred_probs):
                writer.writerow([str(path), person, self.class_names[truth], self.class_names[prediction],
                                 float(probabilities[prediction]), int(truth == prediction)])

        logger.info(f"Evaluasi selesai: Accuracy={accuracy:.4f}")
        return results, report, cm

    def _plot_confusion_matrix(self, cm):
        fig, ax = plt.subplots(figsize=(10, 8))
        ConfusionMatrixDisplay(cm, display_labels=self.class_names).plot(
            ax=ax, cmap="Blues", values_format="d", xticks_rotation=45,
        )
        plt.title("Confusion Matrix - Hand Gesture Classification")
        plt.xlabel("Predicted")
        plt.ylabel("Actual")
        plt.tight_layout()
        plt.savefig(self.output_dir / "confusion_matrix.png", dpi=150)
        plt.close()
        logger.info(f"Confusion matrix disimpan ke {EVALUATION_DIR}/confusion_matrix.png")
