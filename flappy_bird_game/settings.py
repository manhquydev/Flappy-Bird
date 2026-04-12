from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GameConfig:
    screen_width: int = 960
    screen_height: int = 540
    target_fps: int = 60
    gravity: float = 1750.0
    jump_velocity: float = -520.0
    pipe_speed: float = 220.0
    pipe_spawn_sec: float = 1.5
    pipe_gap: int = 180
    pipe_width: int = 92
    floor_height: int = 92
    bird_start_x: int = 280
    bird_start_y: int = 260
    preview_width: int = 200
    preview_height: int = 150


@dataclass(frozen=True)
class GestureConfig:
    playability_profile: str = "high_end"  # high_end | low_end
    gesture_mode: str = "pinch_release"  # pinch_release | fist_open
    cam_width: int = 256
    cam_height: int = 192
    transition_frames: int = 3
    pinch_transition_frames: int = 2
    neutral_grace_frames: int = 2
    finger_smoothing_window: int = 5
    jump_cooldown_sec: float = 0.14
    reset_open_hold_sec: float = 0.6
    lost_hand_grace_sec: float = 0.22
    pinch_close_threshold: float = 0.045
    pinch_open_threshold: float = 0.065
    max_hands: int = 1
    min_detection_confidence: float = 0.6
    min_tracking_confidence: float = 0.5
