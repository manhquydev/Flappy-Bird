# Flappy Bird + Camera Hand Gesture (Python)

## Runtime Requirements

- Python `3.10` (recommended for `mediapipe==0.10.9`)
- Webcam (for gesture mode)
- Windows/macOS/Linux desktop with display and audio support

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

- Gesture jump: fist (0-1 fingers) -> open hand (4-5 fingers), stable 3 frames
- Jump cooldown: 0.3s
- Spacebar fallback: jump/start/reset without webcam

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

## Verification Checklist (Before Sharing Build)

- Launch game and confirm FPS >= 55 during active gesture tracking
- Confirm webcam preview appears top-right at 200x150
- Confirm skeleton and finger count render on preview
- Confirm jump triggers only on closed -> open transition
- Confirm Spacebar fallback works with webcam disabled
- Confirm game-over reset works by open hand and by Space

## Notes & Fallbacks

- Webcam stream runs at 256x192 for performance
- If webcam is unavailable, game still runs with keyboard fallback
- If image/sound assets are missing, procedural placeholders are used
- If `cv2` or `mediapipe` is missing, the game starts in keyboard-only mode
