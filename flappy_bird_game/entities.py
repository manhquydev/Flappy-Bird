from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from .settings import GameConfig


@dataclass
class PipePair:
    x: float
    gap_center_y: float
    scored: bool = False


class Bird:
    def __init__(self, frames: list[pygame.Surface], cfg: GameConfig) -> None:
        self.frames = frames
        self.cfg = cfg
        self.reset()

    def reset(self) -> None:
        self.x = float(self.cfg.bird_start_x)
        self.y = float(self.cfg.bird_start_y)
        self.velocity = 0.0
        self.anim_t = 0.0
        self.rotation = 0.0

    def jump(self) -> None:
        self.velocity = self.cfg.jump_velocity

    def update(self, dt: float) -> None:
        self.velocity += self.cfg.gravity * dt
        self.y += self.velocity * dt
        self.anim_t += dt * 12.0
        self.rotation = max(-28.0, min(72.0, self.velocity * 0.08))

    def current_frame(self) -> pygame.Surface:
        idx = int(self.anim_t) % len(self.frames)
        return self.frames[idx]

    def get_surface_and_rect(self) -> tuple[pygame.Surface, pygame.Rect]:
        frame = self.current_frame()
        rotated = pygame.transform.rotozoom(frame, -self.rotation, 1.0)
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        return rotated, rect

    def mask(self) -> pygame.mask.Mask:
        rotated, _ = self.get_surface_and_rect()
        return pygame.mask.from_surface(rotated)


class PipeManager:
    def __init__(self, cfg: GameConfig) -> None:
        self.cfg = cfg
        self.spawn_timer = 0.0
        self.pipes: list[PipePair] = []
        self.rng = random.Random()

    def reset(self) -> None:
        self.spawn_timer = 0.0
        self.pipes.clear()

    def _new_gap_center(self) -> float:
        top_margin = 90
        bottom_margin = self.cfg.floor_height + 90
        return float(self.rng.randint(top_margin, self.cfg.screen_height - bottom_margin))

    def update(self, dt: float) -> None:
        self.spawn_timer += dt
        while self.spawn_timer >= self.cfg.pipe_spawn_sec:
            self.spawn_timer -= self.cfg.pipe_spawn_sec
            self.pipes.append(PipePair(float(self.cfg.screen_width + 80), self._new_gap_center()))
        for pipe in self.pipes:
            pipe.x -= self.cfg.pipe_speed * dt
        self.pipes = [pipe for pipe in self.pipes if pipe.x + self.cfg.pipe_width > -30]

    def pipe_rects(self, pipe: PipePair) -> tuple[pygame.Rect, pygame.Rect]:
        gap_half = self.cfg.pipe_gap / 2
        top_h = int(pipe.gap_center_y - gap_half)
        top_rect = pygame.Rect(int(pipe.x), top_h - self.cfg.screen_height, self.cfg.pipe_width, self.cfg.screen_height)
        bottom_y = int(pipe.gap_center_y + gap_half)
        bottom_rect = pygame.Rect(int(pipe.x), bottom_y, self.cfg.pipe_width, self.cfg.screen_height)
        return top_rect, bottom_rect

    def score_crossed(self, bird_x: float, time_score: int) -> int:
        for pipe in self.pipes:
            if not pipe.scored and pipe.x + self.cfg.pipe_width < bird_x:
                pipe.scored = True
        return max(time_score, sum(1 for pipe in self.pipes if pipe.scored))


class ParallaxScroller:
    def __init__(self, speeds: list[float]) -> None:
        self.offsets = [0.0 for _ in speeds]
        self.speeds = speeds

    def reset(self) -> None:
        for idx in range(len(self.offsets)):
            self.offsets[idx] = 0.0

    def update(self, dt: float) -> None:
        for idx, speed in enumerate(self.speeds):
            self.offsets[idx] += speed * dt

    def blit(self, screen: pygame.Surface, layers: list[pygame.Surface]) -> None:
        for idx, layer in enumerate(layers):
            width = layer.get_width()
            x = -int(self.offsets[idx]) % width
            screen.blit(layer, (x - width, 0))
            screen.blit(layer, (x, 0))


def bird_bob_y(base_y: float, t: float) -> float:
    return base_y + math.sin(t * 4.2) * 12.0

