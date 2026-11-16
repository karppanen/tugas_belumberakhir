import os
import random
from pathlib import Path
import shutil
from config.config import GESTURE_CLASSES, SPLIT_RATIO, project_path
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DatasetSplitter:
    def __init__(self, raw_dir="data/raw", splits_dir="data/splits"):
        self.raw_dir = project_path(raw_dir)
        self.splits_dir = project_path(splits_dir)
        self.train_dir = self.splits_dir / "train"
        self.val_dir = self.splits_dir / "val"
        self.test_dir = self.splits_dir / "test"
        self.ratio = SPLIT_RATIO

    def split(self):
        if any(self.splits_dir.rglob("*.*")):
            raise ValueError("Folder split sudah berisi file. Gunakan folder split baru agar data lama tidak bocor antar split.")
        if not self.raw_dir.exists():
            raise ValueError("Dataset raw belum tersedia")
        for gesture in GESTURE_CLASSES:
            directory = self.raw_dir / gesture
            count = sum(1 for p in directory.glob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"})
            train_count, val_count = int(count * self.ratio[0]), int(count * self.ratio[1])
            if min(train_count, val_count, count - train_count - val_count) < 1:
                raise ValueError(f"Kelas {gesture} belum cukup untuk train, validation, dan test (minimal 7 citra pada rasio default).")
        for d in [self.train_dir, self.val_dir, self.test_dir]:
            d.mkdir(parents=True, exist_ok=True)

        for gesture in GESTURE_CLASSES:
            src_dir = self.raw_dir / gesture
            if not src_dir.exists():
                logger.warning(f"Direktori {src_dir} tidak ditemukan, dilewati")
                continue

            images = sorted([f for f in src_dir.iterdir() if f.suffix.lower() in [".jpg", ".jpeg", ".png"]])
            if not images:
                logger.warning(f"Tidak ada citra di {src_dir}")
                continue

            random.Random(42).shuffle(images)

            n = len(images)
            train_end = int(n * self.ratio[0])
            val_end = train_end + int(n * self.ratio[1])

            train_imgs = images[:train_end]
            val_imgs = images[train_end:val_end]
            test_imgs = images[val_end:]

            self._copy_files(train_imgs, self.train_dir / gesture)
            self._copy_files(val_imgs, self.val_dir / gesture)
            self._copy_files(test_imgs, self.test_dir / gesture)

            logger.info(f"{gesture}: train={len(train_imgs)}, val={len(val_imgs)}, test={len(test_imgs)}")

    def _copy_files(self, files, dest_dir):
        dest_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copy2(f, dest_dir / f.name)
