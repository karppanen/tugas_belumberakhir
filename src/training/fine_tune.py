import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.training.train_model import TrainModel
from src.dataset.dataset_loader import create_data_generators
from config.config import TRAIN_BATCH_SIZE, TRAIN_FINE_TUNE_LR, project_path


def main():
    print("=" * 50)
    print("  Hand Gesture - Fine Tuning")
    print("=" * 50)

    print("\nMemuat dataset...")
    train_data, val_data, test_data = create_data_generators(
        train_dir="data/splits/train",
        val_dir="data/splits/val",
        test_dir="data/splits/test",
        batch_size=TRAIN_BATCH_SIZE,
    )

    trainer = TrainModel(train_data, val_data, test_data)

    print("\nMemuat model transfer learning...")
    trainer.model = __import__("tensorflow").keras.models.load_model(project_path("models/best_model.keras"))
    trainer.base_model = trainer.model.layers[1]

    print("\nFine-tuning...")
    trainer.fine_tune(epochs=15, unfreeze_layers=20)

    print("\nMenyimpan model...")
    trainer.save_model("models/hand_gesture_model.keras")

    print("Fine-tuning selesai!")


if __name__ == "__main__":
    main()
