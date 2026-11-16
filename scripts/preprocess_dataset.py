import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.dataset.participant_split import split_participants


def main():
    parser = argparse.ArgumentParser(description="Validasi citra mentah dan buat split partisipan 6/2/2")
    parser.add_argument("--raw", default="dataset")
    parser.add_argument("--output", default="data/splits")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--expected-per-class", type=int, default=100)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--allow-within-class-duplicates", action="store_true",
                        help="Terima berkas identik hanya jika partisipan dan kelasnya sama; catat pada manifest")
    args = parser.parse_args()
    try:
        plan = split_participants(args.raw, args.output, args.seed, args.expected_per_class,
                                  args.check_only,
                                  allow_within_class_duplicates=args.allow_within_class_duplicates)
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc) + "\n")
    for split, people in plan["participants"].items():
        print(f"{split}: {', '.join(people)} | {plan['counts'][split]} citra | "
              f"{plan['duplicates'][split]} duplikat identik")
    print("Pemeriksaan lulus; tidak ada file disalin." if args.check_only else f"Split dan manifest tersimpan di {args.output}")


if __name__ == "__main__":
    main()
