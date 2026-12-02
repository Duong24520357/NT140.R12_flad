import tensorflow as tf
from tensorflow.keras import layers, models, optimizers


def build_cnn(input_shape: tuple = (10, 11), lr: float = 0.001) -> tf.keras.Model:
    """Kiến trúc 1D-CNN chuẩn của LUCID/FLAD."""
    model = models.Sequential([
        layers.Input(shape=input_shape),
        layers.Conv1D(filters=32, kernel_size=3, padding="same", activation="relu"),
        layers.Conv1D(filters=64, kernel_size=3, padding="same", activation="relu"),
        layers.GlobalMaxPooling1D(),
        layers.Dense(32, activation="relu"),
        layers.Dropout(0.2),
        layers.Dense(1, activation="sigmoid")
    ])
    model.compile(
        optimizer=optimizers.Adam(learning_rate=lr),
        loss="binary_crossentropy",
        metrics=["accuracy"]
    )
    return model


def build_mlp(input_shape: tuple = (10, 11), lr: float = 0.001) -> tf.keras.Model:
    """Kiến trúc MLP nhẹ (2 hidden layers x 32 neurons, ReLU)."""
    model = models.Sequential([
        layers.Input(shape=input_shape),
        layers.Flatten(),
        layers.Dense(32, activation="relu"),
        layers.Dense(32, activation="relu"),
        layers.Dense(1, activation="sigmoid")
    ])
    model.compile(
        optimizer=optimizers.Adam(learning_rate=lr),
        loss="binary_crossentropy",
        metrics=["accuracy"]
    )
    return model