import json
from unittest.mock import patch
import cv2
import numpy as np
import pytest
from config.config import PARTICIPANT_IDS, GESTURE_CLASSES
from src.dataset.participant_split import split_participants, verify_split_manifest, plan_participant_split
from src.dataset.capture_dataset import DatasetCapture


class FakePreprocessor:
    def process(self, path):
        image = cv2.imread(str(path))
        height, width = image.shape[:2]
        return cv2.resize(image, (224, 224)), (0, 0, width, height), (width, height)


@pytest.fixture
def collection(tmp_path):
    raw = tmp_path / 'raw'
    random = np.random.default_rng(7)
    for person in PARTICIPANT_IDS:
        for gesture in GESTURE_CLASSES:
            folder = raw / person / gesture
            folder.mkdir(exist_ok=True, parents=True)
            for index in range(2):
                cv2.imwrite(str(folder / f'{person}_{gesture}_{index}.png'),
                            random.integers(0, 255, (12, 12, 3), dtype=np.uint8))
    return raw


def test_participant_split_disjoint_reproducible_and_traceable(collection, tmp_path):
    output = tmp_path / 'split'
    plan = split_participants(collection, output, expected_per_class=2,
                              preprocessor=FakePreprocessor())
    assert plan['counts'] == {'train': 168, 'val': 36, 'test': 36}
    planned = plan_participant_split(collection, expected_per_class=2)
    assert plan['participants'] == planned['participants']
    assert [row['source_file'] for row in plan['files']] == [row['source_file'] for row in planned['files']]
    assert all(row['original_size'] == [12, 12] for row in plan['files'])
    assert all(cv2.imread(str(output / row['split'] / row['file'])).shape[:2] == (224, 224)
               for row in plan['files'])
    sets = [set(plan['participants'][split]) for split in ['train', 'val', 'test']]
    assert not sets[0] & sets[1] and not sets[0] & sets[2] and not sets[1] & sets[2]
    assert len(set.union(*sets)) == 20
    assert verify_split_manifest(output) == plan
    with pytest.raises(ValueError, match='tidak kosong'):
        split_participants(collection, output, expected_per_class=2,
                           preprocessor=FakePreprocessor())


def test_check_only_does_not_create_split(collection, tmp_path):
    target = tmp_path / 'unused'
    split_participants(collection, target, expected_per_class=2, check_only=True,
                       preprocessor=FakePreprocessor())
    assert not target.exists()


def test_nine_participant_holdout_uses_six_one_two_groups(collection):
    participants = PARTICIPANT_IDS[:9]
    plan = plan_participant_split(collection, expected_per_class=2, participant_ids=participants)
    assert plan['protocol'] == 'participant_holdout_6_1_2'
    assert {person for group in plan['participants'].values() for person in group} == set(participants)
    assert len(plan['participants']['train']) == 6
    assert len(plan['participants']['val']) == 1
    assert len(plan['participants']['test']) == 2


def test_duplicate_image_and_missing_collection_rejected(collection):
    first = next(collection.rglob('P01*.png'))
    second = next(collection.rglob('P02*.png'))
    second.write_bytes(first.read_bytes())
    with pytest.raises(ValueError, match='Citra identik'):
        plan_participant_split(collection, expected_per_class=2)
    with pytest.raises(ValueError, match='/100 citra'):
        plan_participant_split(collection)


def test_identical_files_within_one_participant_class_require_opt_in(collection, tmp_path):
    first, second = sorted((collection / 'P01' / 'fist').glob('*.png'))
    second.write_bytes(first.read_bytes())
    with pytest.raises(ValueError, match='Citra identik'):
        plan_participant_split(collection, expected_per_class=2)

    plan = split_participants(collection, tmp_path / 'split', expected_per_class=2,
                              preprocessor=FakePreprocessor(),
                              allow_within_class_duplicates=True)
    split = next(name for name, people in plan['participants'].items() if 'P01' in people)
    assert plan['duplicate_policy'] == 'within_participant_class_allowed'
    assert plan['duplicates'] == {name: int(name == split) for name in ('train', 'val', 'test')}
    assert plan['duplicate_files'] == [{
        'source_file': f'P01/fist/{second.name}',
        'original_source_file': f'P01/fist/{first.name}',
        'source_sha256': next(row['source_sha256'] for row in plan['files']
                              if row['source_file'] == f'P01/fist/{first.name}'),
    }]
    assert verify_split_manifest(tmp_path / 'split') == plan
    plan['duplicates'][split] = 0
    (tmp_path / 'split' / 'split_manifest.json').write_text(json.dumps(plan), encoding='utf-8')
    with pytest.raises(ValueError, match='Ringkasan citra identik'):
        verify_split_manifest(tmp_path / 'split')


@pytest.mark.parametrize('other_person,other_gesture', [('P02', 'fist'), ('P01', 'open_palm')])
def test_duplicate_across_participants_or_classes_always_rejected(collection, other_person, other_gesture):
    first = next((collection / 'P01' / 'fist').glob('*.png'))
    second = next((collection / other_person / other_gesture).glob('*.png'))
    if first == second:
        second = sorted(second.parent.glob('*.png'))[1]
    second.write_bytes(first.read_bytes())
    with pytest.raises(ValueError, match='lintas partisipan/kelas'):
        plan_participant_split(collection, expected_per_class=2,
                               allow_within_class_duplicates=True)


def test_unlabelled_legacy_images_are_not_assigned_fake_participants(collection):
    cv2.imwrite(str(collection / 'P01' / 'fist' / 'legacy.png'), np.zeros((12, 12, 3), np.uint8))
    with pytest.raises(ValueError, match='ID partisipan pada nama file tidak sesuai folder'):
        plan_participant_split(collection, expected_per_class=2)


def test_manifest_detects_tampering_and_participant_leakage(collection, tmp_path):
    output = tmp_path / 'split'
    plan = split_participants(collection, output, expected_per_class=2,
                              preprocessor=FakePreprocessor())
    row = plan['files'][0]
    file = output / row['split'] / row['file']
    file.write_bytes(b'changed')
    with pytest.raises(ValueError, match='berubah'):
        verify_split_manifest(output)
    plan['participants']['test'].append(plan['participants']['train'][0])
    (output / 'split_manifest.json').write_text(json.dumps(plan))
    with pytest.raises(ValueError, match='bocor'):
        verify_split_manifest(output)


def test_capture_quota_is_per_participant_and_metadata_survives(tmp_path):
    with patch('src.dataset.capture_dataset.HandDetector'), patch('src.dataset.capture_dataset.project_path', return_value=tmp_path):
        capture = DatasetCapture(target_per_class=2, participant_id='P01')
        for value in (37, 38):
            capture.roi = np.zeros((20, 20, 3), np.uint8)
            capture.frame = np.full((120, 160, 3), value, np.uint8)
            capture.hand_detected = True
            capture.last_capture_time = 0
            assert capture.capture_frame()[0]
        assert capture.get_current_class_count() == 2
        capture.last_capture_time = 0
        assert not capture.capture_frame()[0]
        capture.set_participant('P02')
        assert capture.get_current_class_count() == 0
        assert not capture.capture_frame()[0]  # cannot relabel the previous frame
        capture.roi = np.ones((20, 20, 3), np.uint8)
        capture.frame = np.full((120, 160, 3), 73, np.uint8)
        capture.hand_detected = True
        assert capture.capture_frame()[0]
        assert len(list(tmp_path.rglob('P01_*.jpg'))) == 2
        assert len(list(tmp_path.rglob('P02_*.jpg'))) == 1
        assert len(list((tmp_path / 'P01' / 'open_palm').glob('*.jpg'))) == 2
        assert sorted(path.name for path in (tmp_path / 'P01' / 'open_palm').glob('*.jpg')) == [
            'P01_open_palm_01.jpg', 'P01_open_palm_02.jpg'
        ]
        assert (tmp_path / 'P02' / 'open_palm' / 'P02_open_palm_01.jpg').is_file()
        saved = cv2.imread(str(tmp_path / 'P02' / 'open_palm' / 'P02_open_palm_01.jpg'))
        assert saved.shape[:2] == (120, 160)
        with pytest.raises(ValueError):
            capture.set_participant('../bad')
