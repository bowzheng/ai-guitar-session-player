# Build and test Virtual Guitar

## Repository map

| Directory | Purpose |
| --- | --- |
| `src/au` | Audio Unit entry point, Cocoa panel, parameters and bundle metadata |
| `src/engine` | Real-time string processing, keyboard fingering and per-string display state |
| `src/cli` | Offline C++ renderer, real-time command-line host, Python score and MIDI tools, protocol and default preferences |
| `vendor` | Pinned GRM Guitar and cppgrm sources with their licenses |
| `skill/virtual-guitar` | Codex instructions for the installed player |
| `scripts` | Build helpers, package installer and optional Logic patch utilities |
| `examples` | Scores, articulation studies and performance comparisons |
| `tests` | Protocol, performance, installation, host and reference checks |
| `docs` | Guides, the panel screenshot and the listening study |

Run the following commands from the repository root. Use a C++23-capable Apple Clang for the AU and Python 3.9 or newer for tests. Build on the target CPU architecture. By default, generated files go into the ignored `build/` folder. To keep builds on another drive, set an absolute path before compiling and use the same setting when running scripts from source.

```bash
export VG_BUILD_DIR="/Volumes/Your SSD/Virtual Guitar/Build"
mkdir -p "$VG_BUILD_DIR"
export TMPDIR="$VG_BUILD_DIR"
bash scripts/build-tools.sh
bash scripts/build-au.sh
```

The player binaries live in `$VG_BUILD_DIR/bin`. For offline AU builds, set `VG_SDK_ARCHIVE` to an absolute path to the verified `AudioUnitSDK.tar.gz` with a top-level `AudioUnitSDK` directory. The build script checks the archive against its pinned digest. Online builds use AudioUnitSDK 1.4.0 and check the Git revision. Use separate build folders for different architectures and SDKs.

## Package a Mac installer

```bash
bash install.sh --package
version=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' src/au/Info.plist)
bash tests/install.sh "$VG_BUILD_DIR/Virtual-Guitar-$version-$(uname -m).zip"
```

Packaging builds both parts without installing them. Share the matching architecture ZIP with the source revision. The outer archive contains the installer, skill, licenses, instructions and a signed component archive. The latter keeps bundle metadata intact when transported on exFAT. Installation stages new files beside each destination and verifies the component before replacing the existing copy. A failure during replacement restores the previous installation.

The package test runs in a temporary home and Codex directory. It substitutes process and registrar responses to test Logic launching mid-install, late registration, stale versions, failed validation and rollback without replacing your real AU. It also checks independent installs, an unmanaged skill conflict, repeat installation, preferences, the local media path and MIDI playback. Run `bash install.sh --check` separately in a macOS login session to test the actual installed AU with Apple’s validator. See [the installation guide](Install.md) for the user workflow.

## Regression checks

```bash
bash tests/run.sh
python3 -B tests/check_realtime.py "$VG_BUILD_DIR/Realtime01"
bash tests/au/run.sh "$VG_BUILD_DIR/Host" --host
```

The first command builds both command-line binaries and checks reproducibility, chord shapes, note editing, bends, articulations and the description vocabulary. The second compares CC and keyswitch playback at 44.1 and 48 kHz with two buffer sizes. Add `--stress` for the longer timing check. The AU checks use the currently installed component and require a macOS login session. Verify the component version in the auval report. Use a new output directory for each real-time test.

The optional `bash tests/reference/check.sh "$VG_BUILD_DIR/Reference"` requires NumPy. It renders the original pickup, amp and room comparisons. A normal install skips the development test suite.

User projects, audio, generated MIDI, SDK downloads and binary archives stay outside version control. The [listening study](Listening.md) documents the original reference sessions.
