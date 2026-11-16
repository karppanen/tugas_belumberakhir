import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2
from src.dataset.capture_dataset import DatasetCapture
from config.config import CAMERA_INDEX, GESTURE_CLASSES, PARTICIPANT_IDS


def main():
    parser = argparse.ArgumentParser(description="Pengambilan 100 citra per kelas untuk satu partisipan.")
    parser.add_argument("--participant", required=True, choices=PARTICIPANT_IDS)
    parser.add_argument("--camera", type=int, default=CAMERA_INDEX)
    args = parser.parse_args()
    capture = DatasetCapture(camera_index=args.camera, participant_id=args.participant)
    try:
        if not capture.start_camera():
            raise RuntimeError("Kamera tidak dapat dibuka")
        print("q: selesai | s: ambil citra | 0-5: pilih gesture | a: auto capture")
        print(dict(enumerate(GESTURE_CLASSES)))
        auto = False
        while True:
            frame = capture.read_frame()
            if frame is None:
                raise RuntimeError("Koneksi kamera terputus")
            frame = capture.process_frame(frame)
            count = capture.get_current_class_count()
            cv2.putText(frame, f"{args.participant} {GESTURE_CLASSES[capture.current_class]} {count}/{capture.target_per_class}",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, .65, (255, 255, 255), 2)
            cv2.imshow("Dataset Collection", frame)
            key = cv2.waitKey(1) & 0xff
            if key == ord('q'):
                break
            if key == ord('a'):
                auto = not auto
            if ord('0') <= key <= ord('5'):
                capture.set_gesture_class(key - ord('0'))
                auto = False
            if key == ord('s') or auto:
                ok, message = capture.capture_frame()
                if ok or key == ord('s'):
                    print(message)
                if capture.get_current_class_count() >= capture.target_per_class:
                    auto = False
    finally:
        capture.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
