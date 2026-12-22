#!/usr/bin/env bash
# Installs Home Assistant's test harness plus what the tested components need,
# at the exact versions that this Home Assistant release pins.
set -euo pipefail
python -m pip install -q pytest-homeassistant-custom-component
constraints=$(python -c "import homeassistant, pathlib; print(pathlib.Path(homeassistant.__file__).parent / 'package_constraints.txt')")
python -m pip install -q -c "$constraints" home-assistant-frontend habluetooth PyTurboJPEG
