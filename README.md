# Flappy Bird + Camera Hand Gesture (Python)

## Runtime Requirements

- Python `3.10` (recommended for `mediapipe==0.10.9`)
- Webcam (for gesture mode)
- Windows/macOS/Linux desktop with display and audio support

## Python 3.10 Setup Notes (Windows)

Some packaging scripts call `py -3.10`. On a new machine, ensure:

```powershell
py -3.10 --version
```

If this fails:

1. Install Python 3.10 (official installer from python.org, or Scoop package `python310`)
2. Reopen terminal and re-run `py -3.10 --version`
3. If installed via Scoop and still not detected by `py`, run:

```powershell
reg import "$env:USERPROFILE\scoop\apps\python310\current\install-pep-514.reg"
```

## Quick Start (Windows)

```powershell
.\scripts\setup-python310-venv-and-run.ps1
```

## Quick Start (macOS/Linux)

```bash
chmod +x scripts/setup-python310-venv-and-run.sh
./scripts/setup-python310-venv-and-run.sh
```

## Manual Setup (All Platforms)

```bash
python3.10 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Controls & Gesture Rules

- Default gesture jump: pinch-release (thumb + index close -> open), stable 2 frames
- Legacy gesture jump: fist (0-1 fingers) -> open hand (4-5 fingers), profile-dependent smoothing/debounce (`gesture_mode="fist_open"`)
- Jump cooldown: 0.14s (`high_end`), 0.18s (`low_end`)
- Game over reset: open hand hold 0.6s (or press Space)
- Spacebar fallback: jump/start/reset without webcam

## Playability Profiles

Switch in [`flappy_bird_game/settings.py`](flappy_bird_game/settings.py):

- `playability_profile="high_end"` (default): faster response for stable 30-60 FPS webcams
- `playability_profile="low_end"`: stronger smoothing/debounce for noisy/low-FPS webcams

Typical behavior:

- `high_end`: transition `2`, pinch transition `2`, smoothing `5`, cooldown `0.14`, hand-loss grace `0.22`
- `low_end`: transition `3`, pinch transition `3`, smoothing `7`, cooldown `0.18`, hand-loss grace `0.32`

## Distribution For Other Machines

### Option A: Source Package (recommended default)

Build distributable source zip:

```powershell
.\scripts\build-source-zip-package.ps1
```

Share the zip and ask users to run setup from `README.md` on their machine.

### Option B: Windows EXE (no Python required on target PC)

Build EXE with PyInstaller:

```powershell
.\scripts\build-windows-exe-with-pyinstaller.ps1
```

Output app folder:

```text
dist/FlappyBirdGesture/FlappyBirdGesture.exe
```

If launching EXE fails with missing runtime DLL errors on a clean PC, install Microsoft Visual C++ Redistributable (x64, 2015-2022).

## Release Pipeline (Recommended Before Sharing)

Run full release flow:

```powershell
.\scripts\build-release-all.ps1
```

Useful flags:

```powershell
.\scripts\build-release-all.ps1 -SkipExe
.\scripts\build-release-all.ps1 -PythonVersion 3.10 -AppName FlappyBirdGesture
```

Validate latest source zip:

```powershell
.\scripts\validate-source-package.ps1
```

## Verification Checklist (Before Sharing Build)

- Launch game and confirm FPS >= 55 during active gesture tracking
- Confirm webcam preview appears top-right at 200x150
- Confirm skeleton and finger count render on preview
- Confirm jump triggers reliably on pinch-release (or closed -> open in legacy mode)
- Confirm Spacebar fallback works with webcam disabled
- Confirm game-over reset works by open-hand hold and by Space
- Validate source zip extraction and required files via `validate-source-package.ps1`
- For Windows EXE build, run `dist/FlappyBirdGesture/FlappyBirdGesture.exe` on a clean target machine

## Notes & Fallbacks

- Webcam stream runs at 256x192 for performance
- If webcam is unavailable, game still runs with keyboard fallback
- If image/sound assets are missing, procedural placeholders are used
- If `cv2` or `mediapipe` is missing, the game starts in keyboard-only mode
