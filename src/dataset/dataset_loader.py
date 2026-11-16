import os
import numpy as np
import tensorflow as tf
from pathlib import Path
from config.config import GESTURE_CLASSES, IMAGE_SIZE, TRAIN_BATCH_SIZE, project_path


def load_dataset_from_dir(data_dir, target_size=IMAGE_SIZE, return_paths=False):
    images = []
    labels = []
    paths = []
    class_names = GESTURE_CLASSES

    for class_idx, class_name in enumerate(class_names):
        class_dir = project_path(data_dir) / class_name
        if not class_dir.exists():
            continue

        for img_path in sorted(class_dir.iterdir()):
            if img_path.suffix.lower() not in [".jpg", ".jpeg", ".png"]:
                continue
            img = tf.keras.preprocessing.image.load_img(
                str(img_path), target_size=target_size, interpolation="bilinear"
            )
            img_array = tf.keras.preprocessing.image.img_to_array(img)
            images.append(img_array)
            labels.append(class_idx)
            paths.append(img_path)

    images = np.array(images)
    labels = np.array(labels)

    return (images, labels, paths) if return_paths else (images, labels)


def load_train_dataset(data_dir="data/splits/train"):
    images, labels = load_dataset_from_dir(data_dir)
    images = images.astype(np.float32)
    return images, labels


def load_val_dataset(data_dir="data/splits/val"):
    images, labels = load_dataset_from_dir(data_dir)
    images = images.astype(np.float32)
    return images, labels


def load_test_dataset(data_dir="data/splits/test", return_paths=False):
    return load_dataset_from_dir(data_dir, return_paths=return_paths)


def create_data_generators(train_dir, val_dir, test_dir, batch_size=TRAIN_BATCH_SIZE):
    # rescale=None disengaja: MobileNetV3Small(include_preprocessing=True) memetakan
    # input [0, 255] ke [-1, 1] lewat layer Rescaling di dalam model. Pada Keras 2
    # nilai default rescale adalah 1/255 sehingga input training tidak boleh dipecah 0-1.
    train_gen = tf.keras.preprocessing.image.ImageDataGenerator(
        rescale=None,
        rotation_range=15,
        zoom_range=(0.8, 1.2),
        width_shift_range=0.1,
        height_shift_range=0.1,
        brightness_range=(0.7, 1.3),
        horizontal_flip=False,
    )

    val_test_gen = tf.keras.preprocessing.image.ImageDataGenerator(
        rescale=None,
    )

    train_data = train_gen.flow_from_directory(
        str(project_path(train_dir)),
        target_size=IMAGE_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        classes=GESTURE_CLASSES,
        interpolation="bilinear",
        shuffle=True,
    )

    val_data = val_test_gen.flow_from_directory(
        str(project_path(val_dir)),
        target_size=IMAGE_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        classes=GESTURE_CLASSES,
        interpolation="bilinear",
        shuffle=False,
    )

    test_data = val_test_gen.flow_from_directory(
        str(project_path(test_dir)),
        target_size=IMAGE_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        classes=GESTURE_CLASSES,
        interpolation="bilinear",
        shuffle=False,
    )

    for data in (train_data, val_data, test_data):
        if not data.samples or any(not (data.classes == i).any() for i in range(len(GESTURE_CLASSES))):
            raise ValueError("Setiap split harus berisi citra untuk seluruh kelas gesture.")
    return train_data, val_data, test_data
