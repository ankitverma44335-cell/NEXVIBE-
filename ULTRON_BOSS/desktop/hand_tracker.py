"""Optional privacy-first webcam hand gesture tracker (OpenCV + MediaPipe).

Design rules:
- OFF by default. Camera is NEVER accessed until the user clicks 'HAND CAM'.
- Lazy imports cv2 and mediapipe so ULTRON BOSS runs at ~30 MB RAM without them.
- Returns normalized gestures: (rot_x_delta, rot_y_delta, zoom_scale).
"""
from __future__ import annotations

import importlib.util
import math
import threading
from dataclasses import dataclass


@dataclass
class HandGestureState:
    """Latest thread-safe gesture snapshot read by the 3D hologram widget."""

    active: bool = False
    target_yaw: float = 0.0      # radians (-pi..pi)
    target_pitch: float = 0.0    # radians (-pi/2..pi/2)
    target_zoom: float = 1.0     # 0.6 .. 1.9 (pinch-to-zoom)
    hands_detected: int = 0
    status_message: str = "Camera OFF"


def is_hand_tracking_available() -> bool:
    """Return True only when both opencv-python and mediapipe are installed."""
    return (
        importlib.util.find_spec("cv2") is not None
        and importlib.util.find_spec("mediapipe") is not None
    )


class HandGestureTracker:
    """Background webcam hand tracker that never blocks the Tkinter UI loop."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state = HandGestureState()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def get_state(self) -> HandGestureState:
        with self._lock:
            return HandGestureState(
                active=self._state.active,
                target_yaw=self._state.target_yaw,
                target_pitch=self._state.target_pitch,
                target_zoom=self._state.target_zoom,
                hands_detected=self._state.hands_detected,
                status_message=self._state.status_message,
            )

    def _update_state(self, **kwargs) -> None:
        with self._lock:
            for key, value in kwargs.items():
                setattr(self._state, key, value)

    def start(self) -> tuple[bool, str]:
        """Start tracking if optional dependencies are installed; otherwise report honestly."""
        if self.is_running:
            return True, "Hand camera already active."

        if not is_hand_tracking_available():
            msg = (
                "Hand gesture tracking requires optional free packages. "
                "Install on Windows 11 with: pip install opencv-python mediapipe"
            )
            self._update_state(active=False, status_message="Deps missing (cv2/mediapipe)")
            return False, msg

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="ultron-hand-cam", daemon=True)
        self._thread.start()
        return True, "Hand camera started (visible indicator ON). Pinch to zoom, move hand to rotate."

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None
        self._update_state(active=False, hands_detected=0, status_message="Camera OFF")

    def _run_loop(self) -> None:
        import cv2  # type: ignore[import-not-found]
        import mediapipe as mp  # type: ignore[import-not-found]

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            self._update_state(active=False, status_message="No webcam found")
            return

        # Lower capture resolution keeps CPU & RAM light on 4 GB Windows 11.
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

        mp_hands = mp.solutions.hands
        self._update_state(active=True, status_message="Camera ON — show hand")

        try:
            with mp_hands.Hands(
                max_num_hands=2,
                min_detection_confidence=0.6,
                min_tracking_confidence=0.5,
            ) as hands:
                while not self._stop_event.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        continue
                    frame = cv2.flip(frame, 1)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = hands.process(rgb)

                    hand_list = results.multi_hand_landmarks or []
                    if not hand_list:
                        self._update_state(hands_detected=0, status_message="Camera ON — no hand")
                        continue

                    # Primary hand index finger tip drives rotation
                    first = hand_list[0].landmark
                    ix, iy = first[8].x, first[8].y
                    tx, ty = first[4].x, first[4].y

                    yaw = (ix - 0.5) * math.pi * 2.0
                    pitch = (iy - 0.5) * math.pi * 0.9

                    # Pinch distance (single hand) or two-hand span drives zoom
                    if len(hand_list) >= 2:
                        second = hand_list[1].landmark
                        dx = first[8].x - second[8].x
                        dy = first[8].y - second[8].y
                        span = math.hypot(dx, dy)
                        zoom = max(0.65, min(1.85, 0.55 + span * 2.0))
                    else:
                        pinch = math.hypot(ix - tx, iy - ty)
                        zoom = max(0.65, min(1.85, 0.70 + pinch * 3.5))

                    self._update_state(
                        active=True,
                        hands_detected=len(hand_list),
                        target_yaw=yaw,
                        target_pitch=pitch,
                        target_zoom=zoom,
                        status_message=f"Tracking {len(hand_list)} hand(s)",
                    )
        finally:
            cap.release()
            self._update_state(active=False, hands_detected=0, status_message="Camera OFF")
