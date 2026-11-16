import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from src.preprocessing.image_processor import ImageProcessor
from src.preprocessing.augmentation import ImageAugmentor


def main():
    print("Testing ImageProcessor...")

    processor = ImageProcessor(target_size=(224, 224))
    test_image = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)

    resized = processor.resize(test_image)
    print(f"Resize: {test_image.shape} -> {resized.shape}")

    normalized = processor.normalize(resized)
    print(f"Normalized range: [{normalized.min():.2f}, {normalized.max():.2f}]")

    preprocessed = processor.preprocess_for_model(resized)
    print(f"Preprocessed shape: {preprocessed.shape}")

    print("\nTesting ImageAugmentor...")
    augmentor = ImageAugmentor()
    augmented = augmentor.augment(test_image)
    print(f"Augmented shape: {augmented.shape}")

    print("Test preprocessing selesai!")


if __name__ == "__main__":
    main()
