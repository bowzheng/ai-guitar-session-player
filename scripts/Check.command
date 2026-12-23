#!/bin/bash
# Check the installed AU without rebuilding, reinstalling or opening Logic.
set -eu
cd "$(dirname "$0")"
exec bash ./Install.command --check
