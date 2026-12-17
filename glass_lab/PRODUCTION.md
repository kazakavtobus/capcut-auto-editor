# Glass production integration candidate

The approved prototype Main.qml is unchanged. Production.qml uses the same visual components with live local data and existing workers. The caption table can edit and save real verified lyrics. Advanced media import, precise subtitle alignment and profile preview, exact profile controls, project export controls, logs and storage settings still open the existing native window. Telegram sends use existing confirmation. No stable release publication. Use --classic for the original interface.

## Migration checkpoint
Glass now exposes file/folder media import, clip preview and enable/disable, selected project render and MP4 playback, export date/refresh/archive and pending statuses, and the live task log with retry. Native workers and confirmation dialogs remain in use. Advanced media management, subtitle alignment, exact profiles, Telegram connection and storage settings still require migration. Stable channel untouched.

## Settings and profile migration
Glass includes folder/account/model settings, visibility controls, actual profile font status and font/ZIP/LUT selection, Telegram configuration and standalone MP4 delivery, and manual lyric distribution/SRT import. Existing confirmation dialogs are retained. Advanced waveform/timing alignment and detailed media management remain classic tools. No real Telegram transmission in CI.

## Timing and media migration
Glass uses actual time-proportional subtitle segments, waveform, editable edges, cursor-based start/end marks and stable song IDs. Unverified auto-export routes to Glass caption editor. Media rename and trash operations, song rename/removal and original audio recovery are exposed directly. Optional WhisperX and editing captions within already-created projects remain classic-only; Windows proof must be checked before release.

## Project caption editing
Existing project subtitle editing and optional WhisperX are now wired to Glass. Saving verifies the on-disk draft revision, preserves segment IDs, validates timing, updates the shared verified song library, and invalidates outdated export receipts without deleting MP4 files. WhisperX is optional and its result is not persisted without user confirmation. Windows build and full production batch tests remain required.

## User feedback fixes
Separate large library models from frequent playback/status updates; no full disk refresh on ordinary tab changes, no rebuilding hidden classic export cards. Thumbnails load asynchronously at bounded size. Glass scrollbars, account visibility, settings layout, song double-click and top-bar background control corrected. Green Music restores the stronger emerald/lime overlay from 10.4.1 with a new renderer cache identity. Adding a song still selects it for montage, and library import now confirms success. No benchmark on the user's actual library yet.

## Subtitle drag feedback
Whole-block dragging and larger edge handles, shared-boundary trimming without overlap, stable press snapshots and 1×–8× timeline zoom with horizontal scrolling. Adjacent captions are shortened if necessary (minimum 20 ms); their text is not changed. Actual mouse interaction still needs Windows user verification.

## Window dragging fix
Production title bar and brand header now use an explicit global-coordinate mouse drag with press ownership, a movement threshold, double-click maximize, and restoration from maximized state. Startup centers the window on the cursor monitor's work area. Packaged smoke asserts that the production bridge actually changes window coordinates; native mouse interaction and multi-monitor/DPI behavior still need physical Windows verification. Manual moving does not implement Windows edge snapping.

## 11.0 release and update channel
Version 11.0.0 uses the stable GitHub Releases channel. The existing installer AppId, directory and LocalAppData storage are retained; later versions install into the current directory. Glass checks releases asynchronously and offers the verified installer with download progress; unsaved subtitles and active work block updating. The integration branch publishes a new immutable stable release only after the Windows checks and installer SHA-256 verification; older published releases are not replaced. Every new release requires a version bump. Actual installation/update on the user's PC remains to be verified.
