from __future__ import annotations

import time
from pathlib import Path

import pygame

from .assets import (
    load_background_layers,
    load_bird_frames,
    load_ground,
    load_pipe_surfaces,
    load_sound,
    scale_layers_to_screen,
)
from .entities import Bird, ParallaxScroller, PipeManager, bird_bob_y
from .gesture_controller import HandGestureController
from .settings import GameConfig, GestureConfig


class FlappyGestureGame:
    def __init__(self) -> None:
        self.cfg = GameConfig()
        self.gesture_cfg = GestureConfig()
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
        self.screen = pygame.display.set_mode((self.cfg.screen_width, self.cfg.screen_height))
        pygame.display.set_caption("Flappy Bird Gesture Control")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 30)
        self.small_font = pygame.font.SysFont("consolas", 20)
        self.tiny_font = pygame.font.SysFont("consolas", 16)
        self.asset_dir = Path("assets")

        self.bird = Bird(load_bird_frames(self.asset_dir), self.cfg)
        self.bg_layers = scale_layers_to_screen(load_background_layers(self.asset_dir), self.cfg)
        self.parallax = ParallaxScroller([24.0, 52.0, 92.0])
        self.pipe_manager = PipeManager(self.cfg)
        self.pipe_top, self.pipe_bottom = load_pipe_surfaces(self.asset_dir, self.cfg)
        self.pipe_top_mask = pygame.mask.from_surface(self.pipe_top)
        self.pipe_bottom_mask = pygame.mask.from_surface(self.pipe_bottom)
        self.ground = load_ground(self.asset_dir, self.cfg)
        self.ground_mask = pygame.mask.from_surface(self.ground)
        self.flap_sound = load_sound(self.asset_dir / "flap.wav")
        self.hit_sound = load_sound(self.asset_dir / "hit.wav")

        self.gesture = HandGestureController(self.gesture_cfg)
        self.gesture.start()
        self.state = "ready"
        self.score = 0
        self.best = 0
        self.play_start = 0.0
        self.ready_t = 0.0
        self.ground_scroll = 0.0
        self.game_over_t = 0.0

    def _start_play(self) -> None:
        self.state = "playing"
        self.play_start = time.perf_counter()
        self.score = 0
        self.bird.jump()
        self.flap_sound.play()

    def _reset_to_ready(self) -> None:
        self.state = "ready"
        self.bird.reset()
        self.pipe_manager.reset()
        self.parallax.reset()
        self.ground_scroll = 0.0
        self.ready_t = 0.0

    def _lose(self) -> None:
        self.hit_sound.play()
        self.state = "game_over"
        self.best = max(self.best, self.score)
        self.game_over_t = time.perf_counter()
        self.gesture.reset_reset_hold_state()

    def _check_collision(self) -> bool:
        bird_surface, bird_rect = self.bird.get_surface_and_rect()
        bird_mask = pygame.mask.from_surface(bird_surface)
        for pipe in self.pipe_manager.pipes:
            top_rect, bottom_rect = self.pipe_manager.pipe_rects(pipe)
            if bird_mask.overlap(self.pipe_top_mask, (top_rect.x - bird_rect.x, top_rect.y - bird_rect.y)):
                return True
            if bird_mask.overlap(self.pipe_bottom_mask, (bottom_rect.x - bird_rect.x, bottom_rect.y - bird_rect.y)):
                return True
        ground_rect = pygame.Rect(0, self.cfg.screen_height - self.cfg.floor_height, self.ground.get_width(), self.cfg.floor_height)
        if bird_mask.overlap(self.ground_mask, (ground_rect.x - bird_rect.x, ground_rect.y - bird_rect.y)):
            return True
        return bird_rect.top < -30

    def _draw_overlay(self, title: str, subtitle: str) -> None:
        overlay = pygame.Surface((self.cfg.screen_width, self.cfg.screen_height), pygame.SRCALPHA)
        overlay.fill((5, 8, 20, 120))
        self.screen.blit(overlay, (0, 0))
        t = self.font.render(title, True, (255, 255, 255))
        s = self.small_font.render(subtitle, True, (232, 236, 244))
        self.screen.blit(t, t.get_rect(center=(self.cfg.screen_width // 2, self.cfg.screen_height // 2 - 24)))
        self.screen.blit(s, s.get_rect(center=(self.cfg.screen_width // 2, self.cfg.screen_height // 2 + 18)))

    def _draw(self, fps: float) -> None:
        self.parallax.blit(self.screen, self.bg_layers)
        for pipe in self.pipe_manager.pipes:
            top_rect, bottom_rect = self.pipe_manager.pipe_rects(pipe)
            self.screen.blit(self.pipe_top, top_rect)
            self.screen.blit(self.pipe_bottom, bottom_rect)
        ground_x = -int(self.ground_scroll) % (self.ground.get_width() // 2)
        y = self.cfg.screen_height - self.cfg.floor_height
        self.screen.blit(self.ground, (ground_x - self.ground.get_width() // 2, y))
        self.screen.blit(self.ground, (ground_x, y))
        bird_surface, bird_rect = self.bird.get_surface_and_rect()
        self.screen.blit(bird_surface, bird_rect)

        score = self.font.render(str(self.score), True, (255, 248, 218))
        self.screen.blit(score, score.get_rect(center=(self.cfg.screen_width // 2, 36)))
        self.screen.blit(self.tiny_font.render(f"FPS: {fps:.1f}", True, (255, 255, 255)), (12, 10))

        preview_box = pygame.Rect(self.cfg.screen_width - self.cfg.preview_width - 16, 10, self.cfg.preview_width, self.cfg.preview_height)
        pygame.draw.rect(self.screen, (18, 24, 38), preview_box.inflate(8, 34), border_radius=8)
        if self.gesture.is_available():
            preview = self.gesture.get_preview_surface(self.cfg.preview_width, self.cfg.preview_height)
            self.screen.blit(preview, preview_box)
            fingers = self.gesture.get_finger_count()
            label = f"Hand: {fingers} fingers"
        else:
            pygame.draw.rect(self.screen, (32, 34, 45), preview_box)
            label = "Webcam unavailable"
        self.screen.blit(self.tiny_font.render(label, True, (230, 236, 244)), (preview_box.x, preview_box.bottom + 8))
        guide = "Jump: fist->open (default) | Pinch-release optional | Space fallback"
        self.screen.blit(self.tiny_font.render(guide, True, (245, 245, 245)), (12, self.cfg.screen_height - 26))

        if self.state == "ready":
            self._draw_overlay("Flappy Bird Gesture", "Fist->open to jump, open-hold to reset, or SPACE")
        if self.state == "game_over":
            self._draw_overlay("Game Over", f"Score {self.score} | Best {self.best} | Open-hold or SPACE to reset")

    def run(self) -> None:
        running = True
        while running:
            dt = min(0.05, self.clock.tick(self.cfg.target_fps) / 1000.0)
            fps = self.clock.get_fps()
            jump_input = self.gesture.poll_jump()
            space_pressed = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    space_pressed = True
            if space_pressed:
                jump_input = True

            if self.state in {"ready", "playing"} and jump_input:
                if self.state == "ready":
                    self._start_play()
                else:
                    self.bird.jump()
                    self.flap_sound.play()
            if self.state == "game_over":
                can_reset = time.perf_counter() - self.game_over_t > 0.5
                reset_input = space_pressed
                if can_reset:
                    reset_input = reset_input or self.gesture.poll_reset()
                if can_reset and reset_input:
                    self._reset_to_ready()

            if self.state == "playing":
                self.bird.update(dt)
                self.pipe_manager.update(dt)
                self.parallax.update(dt)
                self.ground_scroll += self.cfg.pipe_speed * dt
                self.score = int(time.perf_counter() - self.play_start)
                if self._check_collision():
                    self._lose()
            elif self.state == "ready":
                self.ready_t += dt
                self.parallax.update(dt * 0.6)
                self.bird.y = bird_bob_y(self.cfg.bird_start_y, self.ready_t)

            self._draw(fps)
            pygame.display.flip()

        self.gesture.stop()
        pygame.quit()
