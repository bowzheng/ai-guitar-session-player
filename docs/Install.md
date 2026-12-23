# Install or update Virtual Guitar

The audio plug-in runs in Logic Pro on macOS 14 or later. The bundled Codex skill also needs Python 3.9 or later to generate MIDI and audio. You can play the plug-in without Codex or Python.

[Download the Apple silicon installer](https://github.com/bowzheng/ai-guitar-session-player/releases/download/v0.5.4/Virtual-Guitar-0.5.4-arm64.zip) · [Source code for 0.5.4](https://github.com/bowzheng/ai-guitar-session-player/tree/v0.5.4)

## Using the Mac installer

1. Unzip the **arm64** package on your Apple silicon Mac. On Intel, follow the source instructions below.
2. Save your projects and quit Logic Pro. Double-click **Install.command** inside the extracted **Virtual Guitar** folder. Keep the folder contents together until installation finishes.
3. Wait for **Virtual Guitar 0.5.4 passed Audio Unit validation**. Reopen Logic Pro. Create a software instrument track and choose **AU Instruments → Bowen Zheng → Virtual Guitar → Mono**.

For an upgrade, run the installer from the new package. Keep the previous installer in case you want to switch back. The installer works offline. It installs the plug-in and skill for the current user, preserves the skill's preferences and take directory, and leaves Logic projects, patches and presets untouched.

The component is signed locally. The package is not notarized by Apple. If macOS blocks a downloaded build, use a trusted source checkout and build locally. An installation that reports an unmanaged skill or a different component at the destination has stopped to protect that installation.

## Installation checks

Save your work and quit Logic Pro with **Command-Q** before installing or upgrading the AU. Keep it closed until validation finishes. Closing the project window alone leaves Logic running. The installer checks before it starts and again just before replacing the component. It never quits Logic for you. You can use `--tools` or build a package while Logic is open.

The installer checks the bundle signature and AU identifiers, then runs Apple’s `auval` against the registered instrument. It retries if macOS still reports a previous version. If validation fails or the version stays wrong, it rolls back the component and leaves the existing player in place. For an upgrade from Git, the checkout stays at the fetched revision. Retry with `bash install.sh` after resolving the issue.

## If a guitar is silent or unavailable

1. Double-click **Check.command** in the extracted installer folder, or run `bash install.sh --check` from a checkout. This checks the installed component and reports the version macOS loads without replacing files. You can also run `bash update.sh --check` without fetching code.
2. If the check fails, quit Logic and run the installer again from your normal macOS login session. If it passes but Logic still shows a yellow warning or lists an old version, open **Logic Pro → Settings → Plug-in Manager**. Select **Virtual Guitar** under **Bowen Zheng** (formerly **Bow Zheng**).
3. Click **Reset & Rescan Selection** for that instrument. After the scan, quit Logic with **Command-Q** and reopen the project. Check that the version matches and play a region containing guitar notes. The system check cannot verify Logic’s own plug-in list or your track meters.

## Installing from source

A source checkout contains `install.sh` at its root. Open Terminal there and run `bash install.sh` to build and install both parts. Install Apple's Command Line Tools first with `xcode-select --install` if needed. The first plug-in build retrieves Apple's pinned AudioUnitSDK. To update a clean Git checkout on main, run `bash update.sh`. For a source ZIP, unpack the new version and run `bash install.sh` there.

For a partial install, add `--plugin` or `--tools` to the command. The same flags work with `bash update.sh` and with `bash Install.command` inside a binary package. Use the same choice for later upgrades.

## Locations

- Audio Unit — `~/Library/Audio/Plug-Ins/Components/Virtual Guitar.component`
- Codex skill — `$CODEX_HOME/skills/virtual-guitar`, using `~/.codex` by default
- Player preferences — `scripts/preferences.json` inside the installed skill
- Optional media directory — put an existing absolute directory path in `takes-root.txt` inside the skill. This setting is local to each Mac.

Open a new Codex session for the updated skill. Try asking it to play a two-bar funk loop with Em9 and A13 at 100 BPM. For a keyboard or existing MIDI region, open the instrument in Logic and start with Auto input.
