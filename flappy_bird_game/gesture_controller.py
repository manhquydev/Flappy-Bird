from __future__ import annotations

import threading
import time

import numpy as np
import pygame

from .settings import GestureConfig

try:
    import cv2
except Exception:  # pragma: no cover - runtime dependency fallback
    cv2 = None

try:
    import mediapipe as mp
except Exception:  # pragma: no cover - runtime dependency fallback
    mp = None


class HandGestureController:
    def __init__(self, cfg: GestureConfig) -> None:
        self.cfg = cfg
        self._lock = threading.Lock()
        self._running = False
        self._available = False
        self._thread: threading.Thread | None = None

        self._jump_queued = False
        self._last_jump_t = 0.0
        self._closed_frames = 0
        self._open_frames = 0
        self._pose_state = "unknown"
        self._finger_count = 0
        self._open_hold = False
        self._preview_rgb = np.zeros((cfg.cam_height, cfg.cam_width, 3), dtype=np.uint8)

    def start(self) -> None:
        if self._running:
            return
        if cv2 is None or mp is None:
            self._available = False
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def is_available(self) -> bool:
        return self._available

    def poll_jump(self) -> bool:
        with self._lock:
            jumped = self._jump_queued
            self._jump_queued = False
        return jumped

    def is_open(self) -> bool:
        with self._lock:
            return self._open_hold

    def get_finger_count(self) -> int:
        with self._lock:
            return self._finger_count

    def get_preview_surface(self, preview_w: int, preview_h: int) -> pygame.Surface:
        with self._lock:
            frame = self._preview_rgb.copy()
        if cv2 is None:
            surface = pygame.Surface((preview_w, preview_h))
            surface.fill((30, 30, 30))
            return surface
        resized = cv2.resize(frame, (preview_w, preview_h), interpolation=cv2.INTER_LINEAR)
        return pygame.image.frombuffer(resized.tobytes(), (preview_w, preview_h), "RGB").copy()

    def _run_loop(self) -> None:
        if cv2 is None or mp is None:
            self._available = False
            return
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            self._available = False
            return
        self._available = True
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg.cam_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg.cam_height)
        cap.set(cv2.CAP_PROP_FPS, 30)
        mp_hands = mp.solutions.hands
        with mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=self.cfg.max_hands,
            model_complexity=0,
            min_detection_confidence=self.cfg.min_detection_confidence,
            min_tracking_confidence=self.cfg.min_tracking_confidence,
        ) as hands:
            while self._running:
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.01)
                    continue
                frame = cv2.flip(frame, 1)
                frame = cv2.resize(frame, (self.cfg.cam_width, self.cfg.cam_height))
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = hands.process(rgb)
                finger_count = 0
                if result.multi_hand_landmarks:
                    hand_landmarks = result.multi_hand_landmarks[0]
                    label = "Right"
                    if result.multi_handedness:
                        label = result.multi_handedness[0].classification[0].label
                    finger_count = self._count_fingers(hand_landmarks.landmark, label)
                    self._draw_manual_skeleton(frame, hand_landmarks.landmark)
                self._update_state(finger_count)
                cv2.putText(
                    frame,
                    f"Fingers: {finger_count}",
                    (6, 18),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.48,
                    (235, 245, 255),
                    1,
                    cv2.LINE_AA,
                )
                with self._lock:
                    self._preview_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    self._finger_count = finger_count
        cap.release()

    def _update_state(self, finger_count: int) -> None:
        now = time.perf_counter()
        if finger_count <= 1:
            self._closed_frames += 1
            self._open_frames = 0
            self._open_hold = False
            if self._closed_frames >= self.cfg.transition_frames:
                self._pose_state = "closed"
            return
        if finger_count >= 4:
            self._open_frames += 1
            self._closed_frames = 0
            self._open_hold = self._open_frames >= self.cfg.transition_frames
            if self._open_frames >= self.cfg.transition_frames:
                if self._pose_state == "closed" and now - self._last_jump_t >= self.cfg.jump_cooldown_sec:
                    with self._lock:
                        self._jump_queued = True
                    self._last_jump_t = now
                self._pose_state = "open"
            return
        self._closed_frames = 0
        self._open_frames = 0
        self._open_hold = False

    def _count_fingers(self, lm: list, handedness: str) -> int:
        tips = [4, 8, 12, 16, 20]
        pips = [3, 6, 10, 14, 18]
        count = 0
        thumb_tip = lm[tips[0]]
        thumb_ip = lm[pips[0]]
        if handedness == "Right":
            count += int(thumb_tip.x < thumb_ip.x)
        else:
            count += int(thumb_tip.x > thumb_ip.x)
        for tip_idx, pip_idx in zip(tips[1:], pips[1:]):
            count += int(lm[tip_idx].y < lm[pip_idx].y)
        return count

    def _draw_manual_skeleton(self, frame: np.ndarray, landmarks: list) -> None:
        if mp is None or cv2 is None:
            return
        h, w, _ = frame.shape
        pts: list[tuple[int, int]] = []
        for lm in landmarks:
            x = int(lm.x * w)
            y = int(lm.y * h)
            pts.append((x, y))
            cv2.circle(frame, (x, y), 3, (70, 220, 110), -1)
        for start, end in mp.solutions.hands.HAND_CONNECTIONS:
            cv2.line(frame, pts[start], pts[end], (70, 170, 240), 1)
