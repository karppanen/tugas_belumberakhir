import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.dataset.capture_dataset import DatasetCapture
from config.config import CAMERA_INDEX
import cv2


def main():
    print("=" * 50)
    print("  Hand Gesture - Camera Test")
    print("=" * 50)
    print(f"Kamera index: {CAMERA_INDEX}")
    print("Tekan 'q' untuk keluar")
    print("Tekan 's' untuk simpan citra (ROI)")
    print("=" * 50)

    capture = DatasetCapture(camera_index=CAMERA_INDEX)

    if not capture.start_camera():
        print("GAGAL: Tidak dapat membuka kamera!")
        return

    print("Kamera berhasil dibuka!")

    while True:
        frame = capture.read_frame()
        if frame is None:
            continue

        frame = capture.process_frame(frame)

        if capture.hand_detected and capture.roi is not None:
            cv2.putText(
                frame, "Tangan Terdeteksi",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (0, 255, 0), 2
            )

            h, w = frame.shape[:2]
            roi_display = cv2.resize(capture.roi, (w // 4, h // 4))
            cv2.putText(
                roi_display, "ROI",
                (5, 20), cv2.FONT_HERSHEY_SIMPLEX,
                0.5, (0, 255, 0), 1
            )

            y_offset = 10
            x_offset = w - (w // 4) - 10
            frame[y_offset:y_offset + h // 4, x_offset:x_offset + w // 4] = roi_display

            bbox = capture.bbox
            if bbox:
                x1, y1, x2, y2 = bbox
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        else:
            cv2.putText(
                frame, "Tangan Tidak Terdeteksi - Letakkan tangan di depan kamera",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (0, 0, 255), 2
            )

        cv2.imshow("Hand Gesture - Camera Test", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("s"):
            if capture.hand_detected:
                success, msg = capture.capture_frame()
                if success:
                    print(f"Berhasil: {msg}")
                else:
                    print(f"Gagal: {msg}")
            else:
                print("Tangan tidak terdeteksi!")

    capture.close()
    cv2.destroyAllWindows()
    print("Kamera ditutup.")


if __name__ == "__main__":
    main()
