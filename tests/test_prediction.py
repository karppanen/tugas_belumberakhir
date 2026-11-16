import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from src.inference.predictor import GesturePredictor


def main():
    print("Testing GesturePredictor...")

    predictor = GesturePredictor()

    if predictor.model is None:
        print("Model belum ada - skip prediction test")
        print("Test selesai (model belum dilatih).")
        return

    test_image = np.random.rand(1, 224, 224, 3).astype(np.float32)
    result = predictor.predict_single(test_image)

    print(f"Prediction: {result}")
    print("Test prediction selesai!")


if __name__ == "__main__":
    main()
