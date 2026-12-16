# Freefall on macOS 12 (Monterey) and Intel Macs

This fork patches Freefall to run on macOS 12.3+ and Intel. Upstream supports
macOS 14+ and Apple silicon only. Tested on a 2015 iMac (Intel, macOS 12.7.6).

## What changed

- Minimum OS lowered to macOS 12.3 (ScreenCaptureKit needs 12.3).
- SwiftUI and AppKit APIs from macOS 13/14 replaced with fallbacks
  (`app/Sources/FreefallClient/Compat.swift`).
- Intel (x86_64) build via `FREEFALL_ARCH=x86_64 app/scripts/bundle.sh`.
- Voice service picker: OpenAI, Deepgram, Groq, Google (Settings > Voice).
- OpenRouter models that require reasoning are retried instead of failing.
- Small pauses between key events so Return right after typing isn't dropped.

## Install

1. Brain (Python 3.11+; on-device speech needs 3.12/3.13):
   `scripts/install.sh --brain`
2. App: GitHub Actions builds it on every push to `macos12-intel-compat`.
   Download `Freefall-intel-macos12.zip` from the `macos12-intel-build`
   pre-release. The app is unsigned: **right-click > Open** on first launch.
3. Add an API key in Settings > Models (the key slot follows the selected
   provider). Keys are stored in the Keychain under service `ai.freefall.app`.

## Permissions: redo after EVERY new build

Each build is ad-hoc signed, so macOS treats it as a new app and the old
Accessibility / Input Monitoring grants stop working. Symptom: the pointer
moves and Chrome opens, but nothing is typed.

1. Quit Freefall.
2. Run:
   ```bash
   tccutil reset Accessibility ai.freefall.app
   tccutil reset ListenEvent ai.freefall.app
   ```
3. System Settings > Privacy & Security: remove Freefall from Accessibility
   and Input Monitoring.
4. Open Freefall, grant both when prompted, then quit and reopen it.
5. Confirm Settings > Privacy in Freefall shows Accessibility granted.

Don't touch the mouse or keyboard while a task runs.

## Safety confirmations

Typing text that ends in Return asks for approval (60 s countdown); declining
or timing out stops the task ("command failed or denied"). Settings > Safety
can turn confirmations off for testing. Turn them back on afterwards.

## Debugging

- Brain log: `~/Library/Logs/Freefall/brain.log`
- Per-run logs: set `log_sessions = true` and `runs_dir = "~/freefall-runs"`
  in `~/.config/freefall/config.toml`, then:
  ```bash
  tail -n 8 ~/freefall-runs/$(ls -t ~/freefall-runs | head -1)
  ```

## Known limits

- Chrome's address bar isn't exposed to accessibility, so "press Return"
  after typing there is treated as risky and asks for confirmation.
- Not verified: Deepgram/Groq voice with real keys; on-device speech on
  Python 3.11.
- Unofficial. Not affiliated with upstream.
