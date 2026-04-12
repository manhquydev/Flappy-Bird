from __future__ import annotations

import random
from pathlib import Path
from typing import Iterable

import pygame

from .settings import GameConfig


class SilentSound:
    def play(self) -> None:
        return


def load_sound(path: Path) -> pygame.mixer.Sound | SilentSound:
    if not path.exists():
        return SilentSound()
    try:
        return pygame.mixer.Sound(str(path))
    except pygame.error:
        return SilentSound()


def load_image_or_none(path: Path) -> pygame.Surface | None:
    if not path.exists():
        return None
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except pygame.error:
        return None


def _draw_bird_surface(color: tuple[int, int, int], wing_up: bool) -> pygame.Surface:
    surface = pygame.Surface((52, 40), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, color, (4, 6, 34, 26))
    pygame.draw.circle(surface, (255, 255, 255), (30, 16), 5)
    pygame.draw.circle(surface, (22, 22, 22), (31, 16), 2)
    pygame.draw.polygon(surface, (245, 130, 40), [(36, 18), (50, 14), (36, 22)])
    wing = [(18, 20), (35, 18), (20, 10)] if wing_up else [(18, 20), (35, 20), (20, 28)]
    pygame.draw.polygon(surface, (250, 220, 70), wing)
    return surface


def load_bird_frames(asset_dir: Path) -> list[pygame.Surface]:
    frame_paths = [asset_dir / "bird_1.png", asset_dir / "bird_2.png", asset_dir / "bird_3.png"]
    loaded = [load_image_or_none(path) for path in frame_paths]
    if all(frame is not None for frame in loaded):
        return [frame for frame in loaded if frame is not None]
    return [
        _draw_bird_surface((252, 216, 80), wing_up=True),
        _draw_bird_surface((252, 216, 80), wing_up=False),
        _draw_bird_surface((252, 216, 80), wing_up=True),
    ]


def _draw_layer(base: tuple[int, int, int], accent: tuple[int, int, int], density: int) -> pygame.Surface:
    surface = pygame.Surface((1920, 540), pygame.SRCALPHA)
    surface.fill(base)
    rng = random.Random(42 + density)
    for _ in range(density):
        x = rng.randint(0, 1919)
        y = rng.randint(0, 539)
        size = rng.randint(6, 40)
        pygame.draw.circle(surface, accent, (x, y), size, width=1)
    return surface


def load_background_layers(asset_dir: Path) -> list[pygame.Surface]:
    layer_names = ["background_far.png", "background_mid.png", "background_front.png"]
    loaded = [load_image_or_none(asset_dir / name) for name in layer_names]
    if all(img is not None for img in loaded):
        return [img for img in loaded if img is not None]
    return [
        _draw_layer((28, 36, 84), (80, 92, 155), 22),
        _draw_layer((32, 55, 106), (118, 142, 206), 30),
        _draw_layer((45, 86, 146), (180, 217, 255), 36),
    ]


def load_pipe_surfaces(asset_dir: Path, cfg: GameConfig) -> tuple[pygame.Surface, pygame.Surface]:
    body = load_image_or_none(asset_dir / "pipe.png")
    if body is None:
        body = pygame.Surface((cfg.pipe_width, cfg.screen_height), pygame.SRCALPHA)
        pygame.draw.rect(body, (80, 202, 106), (0, 0, cfg.pipe_width, cfg.screen_height))
        pygame.draw.rect(body, (53, 156, 74), (0, 0, cfg.pipe_width, cfg.screen_height), 6)
    body = pygame.transform.smoothscale(body, (cfg.pipe_width, cfg.screen_height))
    body_up = pygame.transform.flip(body, False, True)
    return body_up, body


def load_ground(asset_dir: Path, cfg: GameConfig) -> pygame.Surface:
    ground = load_image_or_none(asset_dir / "ground.png")
    if ground is None:
        ground = pygame.Surface((cfg.screen_width * 2, cfg.floor_height), pygame.SRCALPHA)
        ground.fill((216, 188, 118))
        for x in range(0, ground.get_width(), 28):
            pygame.draw.line(ground, (190, 154, 90), (x, 0), (x + 12, cfg.floor_height), 4)
        pygame.draw.rect(ground, (158, 122, 66), (0, 0, ground.get_width(), 16))
    return pygame.transform.smoothscale(ground, (cfg.screen_width * 2, cfg.floor_height))


def scale_layers_to_screen(layers: Iterable[pygame.Surface], cfg: GameConfig) -> list[pygame.Surface]:
    result: list[pygame.Surface] = []
    for layer in layers:
        if layer.get_height() != cfg.screen_height:
            scale_w = max(cfg.screen_width * 2, int(layer.get_width() * cfg.screen_height / layer.get_height()))
            layer = pygame.transform.smoothscale(layer, (scale_w, cfg.screen_height))
        if layer.get_width() < cfg.screen_width * 2:
            layer = pygame.transform.smoothscale(layer, (cfg.screen_width * 2, cfg.screen_height))
        result.append(layer)
    return result

