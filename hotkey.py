"""Global shortcut: X11 (pynput), GNOME Wayland (gsettings), other Wayland (XDG portal)."""
import ast, os, re, subprocess, threading

stop_current = lambda: None
GS = "org.gnome.settings-daemon.plugins.media-keys"
GPATH = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/clippedbytux/"

def parse(combo):
    *mods, key = combo.split("+")
    if not re.fullmatch(r"[A-Z0-9]|F([1-9]|1[0-2])", key) or set(mods) - {"Ctrl","Alt","Shift","Meta"} \
            or (not mods and len(key) == 1):
        raise ValueError("Use F1-F12, or Ctrl/Alt/Shift/Super plus a letter or number")
    return mods, key.lower()

def register(combo, callback, failed):
    global stop_current
    mods, key = parse(combo)
    stop_current(); stop_current = lambda: None
    wayland = os.environ.get("XDG_SESSION_TYPE") == "wayland" or "WAYLAND_DISPLAY" in os.environ
    if wayland:
        import extras
        stopper = extras.evdev_hotkey(mods, key, callback)
        if stopper:
            stop_current = stopper
            return
    if wayland and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", ""):
        return gnome(mods, key)
    if wayland:
        return portal(mods, key, callback, failed)
    from pynput import keyboard
    names = {"Ctrl": "<ctrl>", "Alt": "<alt>", "Shift": "<shift>", "Meta": "<cmd>"}
    seq = [names[m] for m in mods] + [f"<{key}>" if len(key) > 1 else key]
    listener = keyboard.GlobalHotKeys({"+".join(seq): callback})
    listener.start()
    stop_current = listener.stop

def gnome(mods, key):
    run = lambda *a: subprocess.run(["gsettings", *a], check=True, capture_output=True, text=True).stdout
    old = run("get", GS, "custom-keybindings").strip()
    paths = [] if old.startswith("@as") else ast.literal_eval(old)
    if GPATH not in paths:
        run("set", GS, "custom-keybindings", str(paths + [GPATH]))
    names = {"Ctrl": "<Control>", "Alt": "<Alt>", "Shift": "<Shift>", "Meta": "<Super>"}
    binding = "".join(names[m] for m in mods) + (key.upper() if len(key) > 1 else key)
    for k, v in (("name", "Save clip"), ("command", "/usr/bin/clippedbytux --clip"), ("binding", binding)):
        run("set", f"{GS}.custom-keybinding:{GPATH}", k, v)

def portal(mods, key, callback, failed):
    global stop_current
    from jeepney import DBusAddress, MatchRule, new_method_call, message_bus
    from jeepney.io.blocking import open_dbus_connection
    conn = open_dbus_connection()
    stop_current = conn.close
    addr = DBusAddress("/org/freedesktop/portal/desktop", "org.freedesktop.portal.Desktop",
                       "org.freedesktop.portal.GlobalShortcuts")
    def signal(member, interface):
        rule = MatchRule(type="signal", member=member, interface=interface)
        conn.send_and_get_reply(message_bus.AddMatch(rule))
        return conn.filter(rule, bufsize=10)
    def work():
        try:
            responses = signal("Response", "org.freedesktop.portal.Request")
            activated = signal("Activated", "org.freedesktop.portal.GlobalShortcuts")
            def request(method, sig, body):
                conn.send_and_get_reply(new_method_call(addr, method, sig, body))
                code, result = conn.recv_until_filtered(responses.queue, timeout=120).body
                if code:
                    raise OSError("the desktop refused or cancelled the shortcut")
                return result
            session = request("CreateSession", "a{sv}", ({"handle_token": ("s", "cbt1"),
                "session_handle_token": ("s", "cbt")},))["session_handle"][1]
            trigger = "+".join([{"Ctrl": "CTRL", "Alt": "ALT", "Shift": "SHIFT", "Meta": "LOGO"}[m]
                                for m in mods] + [key.upper() if len(key) > 1 else key])
            props = {"description": ("s", "Save clip"), "preferred_trigger": ("s", trigger)}
            request("BindShortcuts", "oa(sa{sv})sa{sv}", (session, [("clip-" + trigger, props)], "",
                    {"handle_token": ("s", "cbt2")}))
            while True:
                conn.recv_until_filtered(activated.queue)
                callback()
        except Exception as e:
            if conn.sock.fileno() != -1:  # not closed by a rebind
                failed(f"Shortcut unavailable: {e}")
    threading.Thread(target=work, daemon=True).start()
