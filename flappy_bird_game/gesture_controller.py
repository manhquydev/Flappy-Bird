from __future__ import annotations

import math
import sys
import threading
import time
from collections import deque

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
        self._gesture_mode = cfg.gesture_mode if cfg.gesture_mode in {"pinch_release", "fist_open"} else "pinch_release"
        self._apply_playability_profile()
        self._lock = threading.Lock()
        self._running = False
        self._available = False
        self._thread: threading.Thread | None = None

        self._jump_queued = False
        self._reset_queued = False
        self._last_jump_t = 0.0
        self._closed_frames = 0
        self._open_frames = 0
        self._pinch_closed_frames = 0
        self._pinch_open_frames = 0
        self._neutral_frames = 0
        self._pose_state = "unknown"
        self._finger_count = 0
        self._open_hold = False
        self._open_hold_start_t = 0.0
        self._reset_hold_latched = False
        self._last_seen_hand_t = 0.0
        self._finger_history: deque[int] = deque(maxlen=self._finger_smoothing_window)
        self._preview_rgb = np.zeros((cfg.cam_height, cfg.cam_width, 3), dtype=np.uint8)

    def _apply_playability_profile(self) -> None:
        profile = str(self.cfg.playability_profile).strip().lower()
        if profile not in {"high_end", "low_end"}:
            profile = "high_end"
        self._playability_profile = profile

        self._transition_frames = self.cfg.transition_frames
        self._pinch_transition_frames = self.cfg.pinch_transition_frames
        self._neutral_grace_frames = self.cfg.neutral_grace_frames
        self._finger_smoothing_window = self.cfg.finger_smoothing_window
        self._jump_cooldown_sec = self.cfg.jump_cooldown_sec
        self._reset_open_hold_sec = self.cfg.reset_open_hold_sec
        self._lost_hand_grace_sec = self.cfg.lost_hand_grace_sec
        self._pinch_close_threshold = self.cfg.pinch_close_threshold
        self._pinch_open_threshold = self.cfg.pinch_open_threshold

        if profile == "low_end":
            self._transition_frames = max(self._transition_frames, 3)
            self._pinch_transition_frames = max(self._pinch_transition_frames, 3)
            self._neutral_grace_frames = max(self._neutral_grace_frames, 3)
            self._finger_smoothing_window = max(self._finger_smoothing_window, 7)
            self._jump_cooldown_sec = max(self._jump_cooldown_sec, 0.18)
            self._reset_open_hold_sec = max(self._reset_open_hold_sec, 0.65)
            self._lost_hand_grace_sec = max(self._lost_hand_grace_sec, 0.32)
            self._pinch_close_threshold = min(self._pinch_close_threshold, 0.040)
            self._pinch_open_threshold = max(self._pinch_open_threshold, 0.080)
        else:
            self._transition_frames = min(self._transition_frames, 2)
            self._pinch_transition_frames = min(self._pinch_transition_frames, 2)
            self._neutral_grace_frames = min(self._neutral_grace_frames, 2)
            self._finger_smoothing_window = min(max(3, self._finger_smoothing_window), 5)
            self._jump_cooldown_sec = min(self._jump_cooldown_sec, 0.14)
            self._reset_open_hold_sec = min(self._reset_open_hold_sec, 0.60)
            self._lost_hand_grace_sec = min(self._lost_hand_grace_sec, 0.22)
            self._pinch_close_threshold = max(self._pinch_close_threshold, 0.045)
            self._pinch_open_threshold = min(self._pinch_open_threshold, 0.065)

        self._transition_frames = max(1, int(self._transition_frames))
        self._pinch_transition_frames = max(1, int(self._pinch_transition_frames))
        self._neutral_grace_frames = max(0, int(self._neutral_grace_frames))
        self._finger_smoothing_window = max(1, int(self._finger_smoothing_window))

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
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
        self._available = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None

    def is_available(self) -> bool:
        return self._available

    def poll_jump(self) -> bool:
        with self._lock:
            jumped = self._jump_queued
            self._jump_queued = False
        return jumped

    def poll_reset(self) -> bool:
        with self._lock:
            queued = self._reset_queued
            self._reset_queued = False
        return queued

    def clear_reset_event(self) -> None:
        with self._lock:
            self._reset_queued = False

    def reset_reset_hold_state(self) -> None:
        self._open_hold_start_t = 0.0
        self._reset_hold_latched = False
        with self._lock:
            self._open_hold = False
            self._reset_queued = False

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

    def _open_capture(self):
        if cv2 is None:
            return None
        backend_candidates: list[int | None]
        if sys.platform.startswith("win"):
            msmf = getattr(cv2, "CAP_MSMF", None)
            backend_candidates = [cv2.CAP_DSHOW, msmf, None]
        elif sys.platform == "darwin":
            avf = getattr(cv2, "CAP_AVFOUNDATION", None)
            backend_candidates = [avf, None]
        else:
            v4l2 = getattr(cv2, "CAP_V4L2", None)
            backend_candidates = [v4l2, None]
        for backend in backend_candidates:
            if backend is None:
                cap = cv2.VideoCapture(0)
            else:
                cap = cv2.VideoCapture(0, backend)
            if cap is not None and cap.isOpened():
                return cap
            if cap is not None:
                cap.release()
        return None

    def _configure_capture(self, cap) -> None:
        if cv2 is None or cap is None:
            return
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg.cam_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg.cam_height)
        cap.set(cv2.CAP_PROP_FPS, 30)

    def _reopen_capture(self, cap):
        if cap is not None:
            cap.release()
        self._available = False
        new_cap = self._open_capture()
        if new_cap is None:
            return None
        self._configure_capture(new_cap)
        self._available = True
        return new_cap

    def _run_loop(self) -> None:
        if cv2 is None or mp is None:
            self._available = False
            self._running = False
            return
        cap = self._open_capture()
        if cap is None:
            self._available = False
        else:
            self._available = True
            self._configure_capture(cap)
        read_failures = 0
        mp_hands = mp.solutions.hands
        with mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=self.cfg.max_hands,
            model_complexity=0,
            min_detection_confidence=self.cfg.min_detection_confidence,
            min_tracking_confidence=self.cfg.min_tracking_confidence,
        ) as hands:
            while self._running:
                if cap is None:
                    time.sleep(0.2)
                    cap = self._open_capture()
                    if cap is None:
                        continue
                    self._configure_capture(cap)
                    self._available = True
                    read_failures = 0
                ok, frame = cap.read()
                if not ok:
                    read_failures += 1
                    if read_failures >= 15:
                        cap = self._reopen_capture(cap)
                        read_failures = 0
                        if cap is None:
                            time.sleep(0.2)
                    else:
                        time.sleep(0.01)
                    continue
                read_failures = 0
                frame = cv2.flip(frame, 1)
                frame = cv2.resize(frame, (self.cfg.cam_width, self.cfg.cam_height))
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = hands.process(rgb)
                now = time.perf_counter()
                finger_count = 0
                pinch_ratio = 1.0
                if result.multi_hand_landmarks:
                    hand_landmarks = result.multi_hand_landmarks[0]
                    label = "Right"
                    if result.multi_handedness:
                        label = result.multi_handedness[0].classification[0].label
                    raw_fingers = self._count_fingers(hand_landmarks.landmark, label)
                    self._finger_history.append(raw_fingers)
                    finger_count = int(np.median(np.array(self._finger_history, dtype=np.int32)))
                    pinch_ratio = self._pinch_ratio(hand_landmarks.landmark)
                    self._draw_manual_skeleton(frame, hand_landmarks.landmark)
                    self._last_seen_hand_t = now
                    self._update_state_with_hand(finger_count, pinch_ratio, now)
                else:
                    self._update_state_no_hand(now)
                cv2.putText(
                    frame,
                    f"Fingers: {finger_count}  {self._gesture_mode}/{self._playability_profile}",
                    (6, 18),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (235, 245, 255),
                    1,
                    cv2.LINE_AA,
                )
                if self._gesture_mode == "pinch_release":
                    cv2.putText(
                        frame,
                        f"Pinch: {pinch_ratio:.3f}",
                        (6, 36),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.42,
                        (235, 245, 255),
                        1,
                        cv2.LINE_AA,
                    )
                with self._lock:
                    self._preview_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    self._finger_count = finger_count
        if cap is not None:
            cap.release()
        self._available = False
        self._running = False

    def _update_state_no_hand(self, now: float) -> None:
        if now - self._last_seen_hand_t <= self._lost_hand_grace_sec:
            return
        self._closed_frames = 0
        self._open_frames = 0
        self._pinch_closed_frames = 0
        self._pinch_open_frames = 0
        self._neutral_frames = 0
        self._pose_state = "unknown"
        self._open_hold_start_t = 0.0
        self._reset_hold_latched = False
        self._finger_history.clear()
        self._reset_hold_state(False, now)
        with self._lock:
            self._finger_count = 0

    def _update_state_with_hand(self, finger_count: int, pinch_ratio: float, now: float) -> None:
        self._update_reset_hold(finger_count, now)
        if self._gesture_mode == "pinch_release":
            self._update_pinch_state(pinch_ratio, now)
            return
        self._update_fist_state(finger_count, now)

    def _update_fist_state(self, finger_count: int, now: float) -> None:
        if finger_count <= 1:
            self._closed_frames += 1
            self._open_frames = max(0, self._open_frames - 1)
            self._neutral_frames = 0
            if self._closed_frames >= self._transition_frames:
                self._pose_state = "closed"
            return
        if finger_count >= 4:
            self._open_frames += 1
            self._closed_frames = max(0, self._closed_frames - 1)
            self._neutral_frames = 0
            if self._open_frames >= self._transition_frames:
                if self._pose_state == "closed" and now - self._last_jump_t >= self._jump_cooldown_sec:
                    with self._lock:
                        self._jump_queued = True
                    self._last_jump_t = now
                self._pose_state = "open"
            return
        self._neutral_frames += 1
        if self._neutral_frames <= self._neutral_grace_frames:
            self._closed_frames = max(0, self._closed_frames - 1)
            self._open_frames = max(0, self._open_frames - 1)
            return
        self._closed_frames = 0
        self._open_frames = 0

    def _update_pinch_state(self, pinch_ratio: float, now: float) -> None:
        if pinch_ratio <= self._pinch_close_threshold:
            self._pinch_closed_frames += 1
            self._pinch_open_frames = max(0, self._pinch_open_frames - 1)
            if self._pinch_closed_frames >= self._pinch_transition_frames:
                self._pose_state = "closed"
            return
        if pinch_ratio >= self._pinch_open_threshold:
            self._pinch_open_frames += 1
            self._pinch_closed_frames = max(0, self._pinch_closed_frames - 1)
            if self._pinch_open_frames >= self._pinch_transition_frames:
                if self._pose_state == "closed" and now - self._last_jump_t >= self._jump_cooldown_sec:
                    with self._lock:
                        self._jump_queued = True
                    self._last_jump_t = now
                self._pose_state = "open"
            return
        self._pinch_closed_frames = max(0, self._pinch_closed_frames - 1)
        self._pinch_open_frames = max(0, self._pinch_open_frames - 1)

    def _update_reset_hold(self, finger_count: int, now: float) -> None:
        if finger_count >= 4:
            if self._open_hold_start_t <= 0.0:
                self._open_hold_start_t = now
                self._reset_hold_latched = False
            hold_ready = now - self._open_hold_start_t >= self._reset_open_hold_sec
            self._reset_hold_state(hold_ready, now)
            if hold_ready and not self._reset_hold_latched:
                with self._lock:
                    self._reset_queued = True
                self._reset_hold_latched = True
            return
        self._open_hold_start_t = 0.0
        self._reset_hold_latched = False
        self._reset_hold_state(False, now)

    def _reset_hold_state(self, is_open_hold: bool, now: float) -> None:
        _ = now
        with self._lock:
            self._open_hold = is_open_hold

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

    def _pinch_ratio(self, lm: list) -> float:
        thumb_tip = lm[4]
        index_tip = lm[8]
        wrist = lm[0]
        middle_mcp = lm[9]
        pinch_dist = math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)
        hand_scale = math.hypot(wrist.x - middle_mcp.x, wrist.y - middle_mcp.y)
        if hand_scale <= 1e-6:
            return 1.0
        return pinch_dist / hand_scale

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
