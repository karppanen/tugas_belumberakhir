# Split berbasis partisipan tidak mengubah berkas sumber.
import hashlib
import json
import random
import shutil
from collections import Counter
from pathlib import Path
import cv2
from config.config import (
    GESTURE_CLASSES, PARTICIPANT_IDS, CAPTURE_TARGET, DATASET_RAW_DIR, project_path,
)
from src.preprocessing.dataset_preprocessor import DatasetImagePreprocessor


def participant_from_path(path):
    path = Path(path)
    candidate = path.name.split('_', 1)[0]
    if candidate in PARTICIPANT_IDS:
        return candidate
    return next((part for part in path.parts if part in PARTICIPANT_IDS), None)


def plan_participant_split(raw_dir=DATASET_RAW_DIR, seed=42, expected_per_class=CAPTURE_TARGET,
                           participant_ids=None, allow_within_class_duplicates=False):
    if expected_per_class < 1:
        raise ValueError('Target citra harus positif')
    raw = project_path(raw_dir)
    participant_ids = list(participant_ids or PARTICIPANT_IDS)
    if len(participant_ids) < 5:
        raise ValueError('Minimal lima partisipan diperlukan untuk split train/validation/test')
    participants = participant_ids.copy()
    random.Random(seed).shuffle(participants)
    test_count = max(2, round(len(participants) * 0.15))
    val_count = max(1, round(len(participants) * 0.15))
    train_count = len(participants) - val_count - test_count
    if train_count < 1:
        raise ValueError('Jumlah partisipan tidak cukup untuk tiga split')
    groups = {
        'train': sorted(participants[:train_count]),
        'val': sorted(participants[train_count:train_count + val_count]),
        'test': sorted(participants[train_count + val_count:]),
    }
    membership = {person: split for split, people in groups.items() for person in people}
    records, errors, counts, hashes = [], [], Counter(), {}
    duplicate_counts = Counter({split: 0 for split in groups})
    duplicate_files = []
    for person in participant_ids:
        for gesture in GESTURE_CLASSES:
            for path in sorted((raw / person / gesture).glob('*')):
                if not path.is_file() or path.suffix.lower() not in {'.jpg', '.jpeg', '.png'}:
                    continue
                detected_person = path.name.split('_', 1)[0]
                if detected_person != person:
                    errors.append(f'{person}/{gesture}/{path.name}: ID partisipan pada nama file tidak sesuai folder.')
                    continue
                if cv2.imread(str(path)) is None:
                    errors.append(f'Citra tidak dapat dibaca: {path.name}')
                    continue
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                source_file = f'{person}/{gesture}/{path.name}'
                if digest in hashes:
                    original_person, original_gesture, original_file = hashes[digest]
                    if (person, gesture) != (original_person, original_gesture):
                        errors.append(f'Citra identik lintas partisipan/kelas: {source_file} dan {original_file}')
                    elif not allow_within_class_duplicates:
                        errors.append(f'Citra identik: {source_file} dan {original_file} (periksa duplikasi)')
                    else:
                        duplicate_counts[membership[person]] += 1
                        duplicate_files.append(dict(source_file=source_file,
                                                    original_source_file=original_file,
                                                    source_sha256=digest))
                else:
                    hashes[digest] = (person, gesture, source_file)
                counts[(person, gesture)] += 1
                output_file = f'{gesture}/{path.name}'
                records.append(dict(participant=person, gesture=gesture, split=membership[person],
                                    source_file=source_file, file=output_file,
                                    source_sha256=digest))
    for person in participant_ids:
        for gesture in GESTURE_CLASSES:
            count = counts[(person, gesture)]
            if count != expected_per_class:
                errors.append(f'{person}/{gesture}: {count}/{expected_per_class} citra')
    if errors:
        raise ValueError('Dataset belum siap:\n' + '\n'.join(errors[:65]) +
                         (f'\n... {len(errors) - 65} masalah lain' if len(errors) > 65 else ''))
    protocol = 'participant_holdout_' + '_'.join(str(len(groups[name])) for name in ('train', 'val', 'test'))
    return dict(protocol=protocol, seed=seed, expected_per_class=expected_per_class,
                participants=groups, counts=dict(Counter(row['split'] for row in records)),
                duplicate_policy=('within_participant_class_allowed' if allow_within_class_duplicates
                                  else 'reject_all'),
                duplicates=dict(duplicate_counts), duplicate_files=duplicate_files, files=records)


def split_participants(raw_dir=DATASET_RAW_DIR, splits_dir='data/splits', seed=42,
                       expected_per_class=CAPTURE_TARGET, check_only=False,
                       preprocessor=None, participant_ids=None,
                       allow_within_class_duplicates=False):
    plan = plan_participant_split(raw_dir, seed, expected_per_class, participant_ids,
                                  allow_within_class_duplicates)
    if check_only:
        return plan
    raw, target = project_path(raw_dir).resolve(), project_path(splits_dir).resolve()
    if target == raw or raw in target.parents or target in raw.parents:
        raise ValueError('Folder raw dan split harus terpisah')
    if target.exists() and any(target.rglob('*')):
        raise ValueError('Folder split tidak kosong. Pilih --output baru untuk mempertahankan eksperimen lama.')
    processor = preprocessor or DatasetImagePreprocessor()
    try:
        for row in plan['files']:
            destination = target / row['split'] / row['file']
            destination.parent.mkdir(parents=True, exist_ok=True)
            final, bbox, original_size = processor.process(raw / row['source_file'])
            if not cv2.imwrite(str(destination), final):
                raise OSError(f'Citra preprocessing gagal disimpan: {destination}')
            row['bbox'] = list(bbox)
            row['original_size'] = list(original_size)
            row['sha256'] = hashlib.sha256(destination.read_bytes()).hexdigest()
        plan['preprocessing'] = {
            'hand_detection': 'MediaPipe Hands',
            'operation': 'hand ROI crop and resize',
            'output_size': [224, 224],
        }
        (target / 'split_manifest.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    except Exception:
        if target.exists():
            shutil.rmtree(target)
        raise
    finally:
        if preprocessor is None:
            processor.close()
    return plan


def verify_split_manifest(splits_dir='data/splits'):
    root = project_path(splits_dir)
    path = root / 'split_manifest.json'
    if not path.is_file():
        raise ValueError('Manifest partisipan belum ada. Jalankan scripts/preprocess_dataset.py dahulu.')
    plan = json.loads(path.read_text(encoding='utf-8'))
    groups = plan['participants']
    seen = set()
    for split in ('train', 'val', 'test'):
        group = set(groups[split])
        if not group or seen & group:
            raise ValueError('Partisipan bocor antar split atau split kosong')
        seen.update(group)
    expected = set()
    source_hashes = {}
    duplicate_counts = Counter({split: 0 for split in groups})
    duplicate_files = []
    for row in plan['files']:
        relative = Path(row['split']) / row['file']
        file = (root / relative).resolve()
        if root.resolve() not in file.parents:
            raise ValueError('Path manifest keluar dari folder split')
        if row['participant'] not in groups[row['split']] or participant_from_path(file) != row['participant']:
            raise ValueError('Identitas partisipan tidak sesuai manifest')
        digest = row['source_sha256']
        if digest in source_hashes:
            original = source_hashes[digest]
            if (row['participant'], row['gesture']) != (original['participant'], original['gesture']):
                raise ValueError('Citra identik lintas partisipan/kelas pada manifest')
            duplicate_counts[row['split']] += 1
            duplicate_files.append(dict(source_file=row['source_file'],
                                        original_source_file=original['source_file'],
                                        source_sha256=digest))
        else:
            source_hashes[digest] = row
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'File hilang/berubah setelah split: {relative}')
        expected.add(relative.as_posix())
    if 'duplicates' in plan and (plan['duplicates'] != dict(duplicate_counts) or
                                  plan.get('duplicate_files') != duplicate_files):
        raise ValueError('Ringkasan citra identik pada manifest tidak sesuai isi')
    actual = {p.relative_to(root).as_posix() for split in groups for p in (root / split).rglob('*')
              if p.is_file() and p.suffix.lower() in {'.jpg', '.png', '.jpeg'}}
    if actual != expected:
        raise ValueError('Isi split berbeda dari manifest; periksa file tambahan atau hilang')
    return plan
