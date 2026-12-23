#!/bin/bash
# Shared by the source checkout and the extracted Mac installer.
require_logic_closed() {
    local rc=0
    pgrep -x -u "$UID" 'Logic Pro' >/dev/null || rc=$?
    case "$rc" in
        1) return 0 ;;
        0) echo "Logic Pro is running. Save your projects, quit Logic Pro with Command-Q and run the installer again. Closing a project window leaves Logic running." >&2 ;;
        *) echo "Cannot check whether Logic Pro is running. Retry from Terminal in your macOS login session." >&2 ;;
    esac
    return 1
}

check_component() {
    local plist="$1/Contents/Info.plist"
    [[ -f "$plist" ]] || { echo "No Virtual Guitar installation found at $1." >&2; return 1; }
    /usr/bin/codesign --verify --strict --deep "$1" || return 1
    [[ "$(plutil -extract CFBundleIdentifier raw "$plist")" == com.bowzheng.VirtualGuitar &&
       "$(plutil -extract AudioComponents.0.type raw "$plist")" == aumu &&
       "$(plutil -extract AudioComponents.0.subtype raw "$plist")" == Vg04 &&
       "$(plutil -extract AudioComponents.0.manufacturer raw "$plist")" == BwZg ]] ||
        { echo "Unexpected Virtual Guitar component identity." >&2; return 1; }
}

check_registered_au() {
    local component="$1" expected actual log attempt status
    check_component "$component" || return 1
    expected=$(plutil -extract CFBundleShortVersionString raw "$component/Contents/Info.plist") || return 1
    echo "Checking Virtual Guitar $expected with Apple's auval…"
    # Registration can lag behind the directory rename. A passing test of
    # an older registered version does not validate this installation.
    for attempt in 1 2 3 4; do
        status=0
        log=$(LC_ALL=C auval -v aumu Vg04 BwZg 2>&1) || status=$?
        actual=$(awk '/^Component Version:/ {print $3; exit}' <<< "$log")
        if [[ $status == 0 && -n "$expected" && "$actual" == "$expected" &&
              "$log" == *"AU VALIDATION SUCCEEDED."* ]]; then
            echo "Virtual Guitar $actual passed Audio Unit validation."
            return 0
        fi
        if (( attempt < 4 )); then sleep "$attempt"; fi
    done
    echo "Audio Unit validation failed. Expected $expected, registered ${actual:-unknown}." >&2
    tail -n 12 <<< "$log" >&2
    echo "Quit Logic Pro and retry from Terminal. See the installation guide for the steps to rescan Virtual Guitar." >&2
    return 1
}

logic_instructions() {
    echo "In Logic Pro, choose AU Instruments → Bowen Zheng → Virtual Guitar → Mono."
    echo "If the instrument is missing, select Virtual Guitar in Settings → Plug-in Manager, click Reset & Rescan Selection, then quit Logic Pro with Command-Q and reopen it."
}
