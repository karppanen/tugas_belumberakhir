import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV3Small
from config.config import IMAGE_SIZE, GESTURE_CLASSES


def build_model(num_classes=None, input_shape=None, weights="imagenet"):
    if num_classes is None:
        num_classes = len(GESTURE_CLASSES)
    if input_shape is None:
        input_shape = (*IMAGE_SIZE, 3)

    base_model = MobileNetV3Small(
        weights=weights,
        include_preprocessing=True,
        include_top=False,
        input_shape=input_shape,
    )

    base_model.trainable = False

    inputs = layers.Input(shape=input_shape)
    x = base_model(inputs, training=False)
    # Global average pooling merangkum peta fitur sebelum kepala klasifikasi enam kelas.
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)

    model = models.Model(inputs, outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    return model, base_model


def unfreeze_top_layers(base_model, num_layers=20):
    if not 1 <= num_layers <= len(base_model.layers):
        raise ValueError("Jumlah layer fine-tuning di luar rentang")
    base_model.trainable = True
    for layer in base_model.layers:
        layer.trainable = False
    for layer in base_model.layers[-num_layers:]:
        layer.trainable = not isinstance(layer, layers.BatchNormalization)
    return base_model
