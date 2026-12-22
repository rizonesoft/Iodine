#!/usr/bin/env bash
# The browsers for the tests, on GitHub's machine: install.sh chromium firefox webkit
# It can hang there, so each try has a limit. apt runs as root: only root can end it, and a cut-off
# try would keep the lock from the next one.
set -u
cd "$(dirname "$0")" && npm ci --ignore-scripts || exit 1
root() { if [ "$(id -u)" = 0 ]; then "$@"; else sudo env "PATH=$PATH" "$@"; fi; }
for try in 1 2 3; do
  if root timeout --kill-after=10 "${LIMIT:-300}" npx playwright-core install-deps "$@" &&
     timeout --kill-after=10 "${LIMIT:-300}" npx playwright-core install "$@"; then exit 0; fi
  echo "try $try did not finish"
  root dpkg --configure -a
done
exit 1
