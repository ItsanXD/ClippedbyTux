#!/bin/bash
# Arch Linux. Run once: bash install.sh
set -e
cd "$(dirname "$0")"
sudo pacman -S --needed base-devel gpu-screen-recorder python-pyqt6 python-jeepney ffmpeg libpulse pipewire-pulse glib2 qt6-svg qt6-wayland qt6-multimedia qt6-multimedia-ffmpeg unzip curl
D="$HOME/.local/share/clippedbytux"; mkdir -p "$D"
python -m venv --system-site-packages "$D/venv"
"$D/venv/bin/pip" install vosk pynput
if [ ! -d "$D/model" ]; then
  curl -L -o /tmp/vosk.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  unzip -oq /tmp/vosk.zip -d "$D" && mv "$D/vosk-model-small-en-us-0.15" "$D/model"
fi
sudo install -Dm644 app.py core.py hotkey.py extras.py ui.py fx.py pages.py icon.png mark.png -t /usr/lib/clippedbytux
printf '%s\n' '#!/bin/sh' 'exec "$HOME/.local/share/clippedbytux/venv/bin/python" /usr/lib/clippedbytux/app.py "$@"' | sudo tee /usr/bin/clippedbytux >/dev/null
sudo chmod 755 /usr/bin/clippedbytux
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=ClippedbyTux' 'Exec=clippedbytux' 'Icon=/usr/lib/clippedbytux/icon.png' 'Categories=AudioVideo;' | sudo tee /usr/share/applications/clippedbytux.desktop >/dev/null
echo "On Wayland, a global shortcut needs permission to read the keyboard (the 'input' group)."
echo "Any program you run could then read your keystrokes too."
read -rp "Add you to the input group? [y/N] " a
if [ "$a" = y ]; then sudo usermod -aG input "$USER"; echo "Restart your PC to apply it."; fi
echo "Done. Open ClippedbyTux from your app menu."
