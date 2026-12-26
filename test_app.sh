# installed package + real X server + real keypress
export HOME=$(mktemp -d) XDG_RUNTIME_DIR=$(mktemp -d) XDG_SESSION_TYPE=x11
unset WAYLAND_DISPLAY
pulseaudio -D --exit-idle-time=-1 2>/dev/null; sleep 1
pactl load-module module-null-sink sink_name=a >/dev/null; pactl set-default-sink a; pactl set-default-source a.monitor
Xvfb :99 >/dev/null 2>&1 & export DISPLAY=:99; sleep 1
clippedbytux >/tmp/app.log 2>&1 & sleep 5
xdotool key ctrl+alt+c; sleep 4
echo "after hotkey: $(ls $HOME/Clips 2>/dev/null | wc -l)"
clippedbytux --clip; sleep 4
echo "after --clip: $(ls $HOME/Clips 2>/dev/null | wc -l)"
cat /tmp/app.log
kill %1 %2; pulseaudio -k
