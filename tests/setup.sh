#!/usr/bin/env bash
# Installs Home Assistant with its official test package, plus what the tested
# components need, at the exact versions that this Home Assistant release pins.
#
# Usage: tests/setup.sh [stable|beta|dev|<version>]   (default: stable)
set -euo pipefail
version=${1:-stable}
case "$version" in
  stable) python -m pip install -q --upgrade pytest-homeassistant ;;
  beta)
    # Only this package may be a pre-release. It pins the matching Home Assistant.
    # With no beta out, this is the stable release.
    python -m pip install -q --upgrade --pre --no-deps pytest-homeassistant
    python -m pip install -q pytest-homeassistant
    ;;
  dev)
    # Both come from one commit, so that they match
    core=$(mktemp -d)
    git clone -q --depth 1 --branch dev https://github.com/home-assistant/core "$core"
    python -m pip install -q "$core" "$core/packages/pytest-homeassistant"
    ;;
  *) python -m pip install -q "pytest-homeassistant==$version" ;;
esac
constraints=$(python -c "import homeassistant, pathlib; print(pathlib.Path(homeassistant.__file__).parent / 'package_constraints.txt')")
python -m pip install -q -c "$constraints" home-assistant-frontend habluetooth PyTurboJPEG
python -c "from homeassistant.const import __version__; print('Home Assistant', __version__)"
