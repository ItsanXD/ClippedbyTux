#!/bin/bash
# Arch, Fedora, Nobara, Ubuntu, Mint, Pop!_OS, Debian. Run once: bash install.sh
set -e
cd "$(dirname "$0")"
. /etc/os-release
case " $ID ${ID_LIKE:-} " in
*" arch "*)
  sudo pacman -S --needed base-devel gpu-screen-recorder python-pyqt6 python-jeepney ffmpeg libpulse pipewire-pulse glib2 qt6-svg qt6-wayland qt6-multimedia qt6-multimedia-ffmpeg unzip curl ;;
*" fedora "*)
  if command -v rpm-ostree >/dev/null; then echo "Atomic Fedora (Bazzite, Silverblue) is not supported."; exit 1; fi
  sudo dnf install -y python3 python3-pyqt6 python3-jeepney python3-evdev pulseaudio-utils glib2 libnotify \
    qt6-qtwayland qt6-qtsvg qt6-qtmultimedia flatpak procps-ng unzip curl
  command -v ffmpeg >/dev/null || sudo dnf install -y ffmpeg-free ;;
*" debian "*|*" ubuntu "*)
  sudo apt-get update
  if ! apt-cache show python3-pyqt6 >/dev/null 2>&1; then
    echo "This release is too old. You need Ubuntu 24.04, Mint 22, Pop!_OS 24.04, Debian 13 or newer."; exit 1; fi
  sudo apt-get install -y python3-venv python3-pyqt6 python3-pyqt6.qtmultimedia python3-jeepney python3-evdev \
    pulseaudio-utils libglib2.0-bin libnotify-bin qt6-wayland libxcb-cursor0 gstreamer1.0-libav \
    gstreamer1.0-plugins-good ffmpeg flatpak procps unzip curl ;;
*)
  echo "Unsupported distro: $ID"; exit 1 ;;
esac
# Outside Arch, use the recorder's Flatpak unless one is already installed
if ! command -v gpu-screen-recorder >/dev/null; then
  sudo flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  sudo flatpak install --system -y flathub com.dec05eba.gpu_screen_recorder
fi
D="$HOME/.local/share/clippedbytux"; mkdir -p "$D"
python3 -m venv --system-site-packages "$D/venv"
"$D/venv/bin/pip" install vosk pynput
if [ ! -d "$D/model" ]; then
  curl -L -o /tmp/vosk.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  unzip -oq /tmp/vosk.zip -d "$D" && mv "$D/vosk-model-small-en-us-0.15" "$D/model"
fi
sudo install -Dm644 app.py core.py hotkey.py extras.py ui.py fx.py pages.py icon.png mark.png i18n.py theme.py -t /usr/lib/clippedbytux
printf '%s\n' '#!/bin/sh' 'exec "$HOME/.local/share/clippedbytux/venv/bin/python" /usr/lib/clippedbytux/app.py "$@"' | sudo tee /usr/bin/clippedbytux >/dev/null
sudo chmod 755 /usr/bin/clippedbytux
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=ClippedbyTux' 'Exec=clippedbytux' 'Icon=/usr/lib/clippedbytux/icon.png' 'Categories=AudioVideo;' | sudo tee /usr/share/applications/clippedbytux.desktop >/dev/null
echo "On Wayland, a global shortcut needs permission to read the keyboard (the 'input' group)."
echo "Any program you run could then read your keystrokes too."
read -rp "Add you to the input group? [y/N] " a
if [ "$a" = y ]; then sudo usermod -aG input "$USER"; echo "Restart your PC to apply it."; fi
echo "Done. Open ClippedbyTux from your app menu."
