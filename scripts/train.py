"""Train outside the GUI using a verified participant split."""
import argparse
import json
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config.config import project_path
from src.dataset.participant_split import verify_split_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits", default="data/splits")
    parser.add_argument("--output", default="models")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--fine-tune-epochs", type=int, default=15)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.epochs < 1 or args.fine_tune_epochs < 0:
        parser.error("epochs harus positif; fine-tune-epochs boleh 0 untuk melewati fine-tuning")
    try:
        plan = verify_split_manifest(args.splits)
        output = project_path(args.output)
        if list(output.glob("*.keras")):
            raise ValueError("Folder model sudah berisi model. Gunakan --output baru agar eksperimen lama tidak tertimpa.")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, str(exc) + "\n")
    import tensorflow as tf
    from src.dataset.dataset_loader import create_data_generators
    from src.training.train_model import TrainModel
    tf.keras.utils.set_random_seed(args.seed)
    root = project_path(args.splits)
    train, val, test = create_data_generators(root / "train", root / "val", root / "test")
    output.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / "split_manifest.json", output / "split_manifest.json")
    (output / "training_config.json").write_text(json.dumps(vars(args), indent=2), encoding="utf-8")
    print("Training:", train.samples, "| Validasi:", val.samples, "| Test (tidak dilatih):", test.samples)
    trainer = TrainModel(train, val, output_dir=args.output)
    trainer.build()
    trainer.train_transfer_learning(epochs=args.epochs)
    trainer.save_model()
    if args.fine_tune_epochs:
        trainer.fine_tune(epochs=args.fine_tune_epochs, unfreeze_layers=20)
        trainer.save_model()
    print(f"Selesai. Model dan metadata: {output}")


if __name__ == "__main__":
    main()
