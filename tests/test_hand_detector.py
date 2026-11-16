import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import cv2
from src.preprocessing.hand_detector import HandDetector
from config.config import CAMERA_INDEX


def main():
    print("Testing HandDetector...")

    detector = HandDetector()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"GAGAL: Tidak dapat membuka kamera {CAMERA_INDEX}")
        return

    print("Kamera terbuka. Tekan 'q' untuk keluar.")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)
        results = detector.find_hands(frame)

        if results.multi_hand_landmarks:
            for lm in results.multi_hand_landmarks:
                detector.draw_landmarks(frame, lm)

            bbox = detector.get_bounding_box(results.multi_hand_landmarks[0], margin=30, frame_shape=frame.shape[:2])
            detector.draw_bounding_box(frame, bbox)
            cv2.putText(frame, "Tangan Terdeteksi", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "Tidak Ada Tangan", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        cv2.imshow("Hand Detection Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    detector.close()
    print("Test selesai.")


if __name__ == "__main__":
    main()
