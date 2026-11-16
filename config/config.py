from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def project_path(path):
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


IMAGE_SIZE = (224, 224)

CONFIDENCE_THRESHOLD = 0.80

STABLE_FRAMES = 5

COMMAND_COOLDOWN = 1.5

CAMERA_INDEX = 0

MODEL_PATH = "models/hand_gesture_model.keras"
BEST_MODEL_PATH = "models/best_model.keras"

GESTURE_CLASSES = [
    "open_palm",
    "fist",
    "thumb_up",
    "thumb_down",
    "two_fingers",
    "one_finger",
]

DATASET_RAW_DIR = "dataset"
DATASET_PROCESSED_DIR = "data/processed"
DATASET_SPLITS_DIR = "data/splits"

SPLIT_RATIO = (0.7, 0.15, 0.15)

PARTICIPANT_IDS = [f"P{i:02d}" for i in range(1, 11)]
CAPTURE_TARGET = 100  # Per kelas, per partisipan (total rencana 6.000 citra)
CAPTURE_MARGIN = 50
AUTO_CAPTURE_INTERVAL_MS = 100

TRAIN_BATCH_SIZE = 32
TRAIN_EPOCHS = 50
TRAIN_LEARNING_RATE = 0.001
TRAIN_FINE_TUNE_LR = 0.0001

OUTPUT_DIR = "outputs"
EVALUATION_DIR = "outputs/evaluation"
TRAINING_DIR = "outputs/training"
