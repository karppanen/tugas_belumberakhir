import json
from pathlib import Path
import matplotlib.pyplot as plt
from config.config import project_path


def plot_training_history(history_file="models/training_history.json"):
    path = project_path(history_file)
    if not path.exists():
        print(f"File tidak ditemukan: {history_file}")
        return

    with open(path) as f:
        history = json.load(f)

    acc = history.get("accuracy", [])
    val_acc = history.get("val_accuracy", [])
    loss = history.get("loss", [])
    val_loss = history.get("val_loss", [])

    epochs = range(1, len(acc) + 1)

    project_path("outputs/training").mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(12, 5))

    plt.subplot(1, 2, 1)
    plt.plot(epochs, acc, "b-", label="Training Accuracy")
    plt.plot(epochs, val_acc, "r-", label="Validation Accuracy")
    plt.title("Training and Validation Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.legend()
    plt.grid(True)

    plt.subplot(1, 2, 2)
    plt.plot(epochs, loss, "b-", label="Training Loss")
    plt.plot(epochs, val_loss, "r-", label="Validation Loss")
    plt.title("Training and Validation Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.legend()
    plt.grid(True)

    plt.tight_layout()
    plt.savefig(project_path("outputs/training/accuracy_plot.png"), dpi=150)
    plt.close()
    print("Grafik training disimpan ke outputs/training/accuracy_plot.png")
