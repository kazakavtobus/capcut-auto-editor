# TikTok Factory — Glass Lab

Separate visual prototype based on the 10.6.1 source tree. No project, media, token, export or render access. No update channel changes. Buttons and counts are demonstration interactions only. Real QML refraction is supplied by the unmodified Apache-2.0 LiquidGlass Qt port, pinned to 9effb52bcb9d36e8048666b935f9d4ac46b99b47. See vendor/qt/LICENSE and NOTICE. The original source includes its own proof harness.

## Run

Python 3.12 and PySide6==6.11.2. Compile the two shaders with pyside6-qsb as in vendor/qt/README.md (Linux recommended; qsb Windows has a known dialog issue upstream). Copy generated .qsb files into vendor/qt/LiquidGlass/shaders. Then run python glass_lab/run.py. The independent CI builds shader bytecode on Linux, captures an upstream optical proof and our montage, and tests a separate portable Windows executable. The portable app is not an updater or installer.

The native frame is retained in this experiment; the main application is untouched. No actual audio is played; waveform and preview cards are fixtures. The finished production migration is not part of this branch.
