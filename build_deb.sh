#!/bin/sh
set -e
d=$(mktemp -d); chmod 755 $d
mkdir -p $d/DEBIAN $d/usr/bin $d/usr/lib/clippedbytux $d/usr/share/applications $d/usr/share/icons/hicolor/scalable/apps
cp app.py clipd.py hotkey.py icon.svg $d/usr/lib/clippedbytux/
cp icon.svg $d/usr/share/icons/hicolor/scalable/apps/clippedbytux.svg
printf '#!/bin/sh\nexec /usr/bin/python3 /usr/lib/clippedbytux/app.py "$@"\n' > $d/usr/bin/clippedbytux
chmod 755 $d/usr/bin/clippedbytux
printf '[Desktop Entry]\nType=Application\nName=ClippedbyTux\nExec=clippedbytux\nIcon=clippedbytux\nCategories=AudioVideo;\n' > $d/usr/share/applications/clippedbytux.desktop
printf 'Package: clippedbytux\nVersion: 0.1.0\nArchitecture: all\nMaintainer: ItsanXD\nDepends: python3, python3-pyqt6, python3-numpy, python3-pynput, python3-jeepney, pulseaudio-utils, ffmpeg, libglib2.0-bin\nDescription: Audio clipping app\n' > $d/DEBIAN/control
dpkg-deb --root-owner-group -b $d clippedbytux_0.1.0_all.deb
