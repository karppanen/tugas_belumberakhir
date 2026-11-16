"""Final held-out evaluation; no training or threshold tuning."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config.config import project_path
from src.dataset.participant_split import verify_split_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits", default="data/splits")
    parser.add_argument("--model", default="models/hand_gesture_model.keras")
    parser.add_argument("--output", default="outputs/evaluation")
    args = parser.parse_args()
    try:
        plan = verify_split_manifest(args.splits)
        training_manifest = project_path(args.model).with_name("split_manifest.json")
        if not training_manifest.exists():
            raise ValueError("Manifest split milik model belum tersedia; asal data training tidak dapat diverifikasi.")
        if json.loads(training_manifest.read_text(encoding="utf-8")) != plan:
            raise ValueError("Split evaluasi tidak cocok dengan manifest saat training model.")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, str(exc) + "\n")
    from src.evaluation.evaluate_model import EvaluateModel
    from src.evaluation.training_plot import plot_training_history
    results, report, _ = EvaluateModel(args.model, args.output).evaluate(project_path(args.splits) / "test")
    print(report)
    for key, value in results.items():
        print(f"{key}: {value:.2%}")
    plot_training_history(project_path(args.model).with_name("training_history.json"))
    print(f"Laporan per kelas, per partisipan, prediksi CSV, dan confusion matrix: {args.output}")


if __name__ == "__main__":
    main()
