#!/bin/bash
# Arch Linux. Run once: bash install.sh
set -e
cd "$(dirname "$0")"
sudo pacman -S --needed base-devel gpu-screen-recorder python-pyqt6 python-jeepney ffmpeg libpulse pipewire-pulse glib2 qt6-svg qt6-wayland unzip curl
D="$HOME/.local/share/clippedbytux"; mkdir -p "$D"
python -m venv --system-site-packages "$D/venv"
"$D/venv/bin/pip" install vosk pynput
if [ ! -d "$D/model" ]; then
  curl -L -o /tmp/vosk.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  unzip -oq /tmp/vosk.zip -d "$D" && mv "$D/vosk-model-small-en-us-0.15" "$D/model"
fi
sudo install -Dm644 app.py core.py hotkey.py icon.svg -t /usr/lib/clippedbytux
printf '%s\n' '#!/bin/sh' 'exec "$HOME/.local/share/clippedbytux/venv/bin/python" /usr/lib/clippedbytux/app.py "$@"' | sudo tee /usr/bin/clippedbytux >/dev/null
sudo chmod 755 /usr/bin/clippedbytux
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=ClippedbyTux' 'Exec=clippedbytux' 'Icon=/usr/lib/clippedbytux/icon.svg' 'Categories=AudioVideo;' | sudo tee /usr/share/applications/clippedbytux.desktop >/dev/null
echo "Done. Open ClippedbyTux from your app menu."
