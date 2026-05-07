import cv2
import os
import time
import threading
from datetime import datetime
from typing import Optional, Tuple, List

from ultralytics import YOLO

from services.config import (
    CAMERA_SOURCE,
    CAMERA_RECONNECT_SECONDS,
    TARGET_CLASSES,
    CONFIDENCE_THRESHOLD,
    CAPTURE_COOLDOWN_SECONDS,
    CAPTURES_DIR,
)
from services import event_repository


class VideoMonitor:
    """Manages camera stream, YOLO detection, event persistence and MJPEG output."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._frame: Optional[any] = None
        self._annotated_frame: Optional[any] = None
        self._connected: bool = False
        self._running: bool = False
        self._source_type: str = "unknown"
        self._model: Optional[YOLO] = None
        self._thread: Optional[threading.Thread] = None
        # Per-label cooldown to avoid flooding the database
        self._last_save: dict = {}
        os.makedirs(CAPTURES_DIR, exist_ok=True)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self) -> None:
        self._running = True
        self._model = YOLO("yolov8n.pt")
        self._source_type = self._detect_source_type()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    def get_frame(self) -> Optional[any]:
        with self._lock:
            if self._annotated_frame is not None:
                return self._annotated_frame.copy()
            if self._frame is not None:
                return self._frame.copy()
            return None

    def get_status(self) -> dict:
        with self._lock:
            has_frame = self._frame is not None
            connected = self._connected
        return {
            "online": connected,
            "connected": connected,
            "has_live_frame": has_frame,
            "source_type": self._source_type,
            "source": str(CAMERA_SOURCE),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _detect_source_type(self) -> str:
        src = str(CAMERA_SOURCE)
        if src == "0" or (src.isdigit()):
            return "webcam"
        if src.startswith("rtsp://"):
            return "rtsp"
        if src.endswith((".mp4", ".avi", ".mkv")):
            return "file"
        return "stream"

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        src: any = CAMERA_SOURCE
        if str(src).isdigit():
            src = int(src)
        cap = cv2.VideoCapture(str(src))
        return cap if cap.isOpened() else None

    def _loop(self) -> None:
        while self._running:
            cap = self._open_capture()
            if cap is None:
                with self._lock:
                    self._connected = False
                time.sleep(CAMERA_RECONNECT_SECONDS)
                continue

            with self._lock:
                self._connected = True

            while self._running:
                ret, frame = cap.read()
                if not ret:
                    with self._lock:
                        self._connected = False
                    cap.release()
                    break

                annotated, detections = self._process_frame(frame)

                with self._lock:
                    self._frame = frame.copy()
                    self._annotated_frame = annotated.copy()

                self._persist_detections(annotated, detections)
                time.sleep(0.03)  # cap at ~30 fps

            time.sleep(CAMERA_RECONNECT_SECONDS)

    def _process_frame(self, frame) -> Tuple[any, List[Tuple[str, float, list]]]:
        results = self._model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)
        annotated = results[0].plot()
        detections: List[Tuple[str, float, list]] = []

        for box in results[0].boxes:
            cls_id = int(box.cls[0])
            label = self._model.names[cls_id]
            if label in TARGET_CLASSES:
                conf = float(box.conf[0])
                coords = box.xyxy[0].tolist()
                detections.append((label, conf, coords))

        return annotated, detections

    def _persist_detections(self, annotated_frame, detections: List[Tuple[str, float, list]]) -> None:
        now = time.time()
        for label, confidence, _ in detections:
            last = self._last_save.get(label, 0)
            if now - last < CAPTURE_COOLDOWN_SECONDS:
                continue
            self._last_save[label] = now
            image_path = self._save_capture(annotated_frame, label)
            event_repository.save_event(label, confidence, image_path)

    def _save_capture(self, frame, label: str) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"capture_{label}_{ts}.jpg"
        path = os.path.join(CAPTURES_DIR, filename)
        cv2.imwrite(path, frame)
        return f"/static/captures/{filename}"


# Module-level singleton
monitor = VideoMonitor()
