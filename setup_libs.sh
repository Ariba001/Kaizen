#!/bin/bash
# Installs the libraries for the data and AI levels into the libs/ folder.
# Nothing else on your computer changes. To remove them, delete libs/.
set -e
cd "$(dirname "$0")"
uv venv --quiet --python /usr/bin/python3 libs
uv pip install --compile-bytecode --python libs/bin/python -r requirements.txt
# This PyTorch is the smaller one, for the processor only.
uv pip install --compile-bytecode --python libs/bin/python torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu
# Matplotlib searches for fonts, which takes a second. Do it once and keep the list.
fonts="$(echo libs/lib/python3*/site-packages)/kaizen_fonts"
MPLCONFIGDIR="$PWD/$fonts" libs/bin/python -c "import matplotlib.font_manager"
