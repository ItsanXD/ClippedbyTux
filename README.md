# ClippedbyTux

<p align="center"><img src="icon.png" width="180" alt="ClippedbyTux icon: a penguin wearing a headset"></p>

A Linux game clipping app, written in Python with
Qt. It keeps the last minute of your screen and sound in memory, and saves it
when you say **"Tux, clip that"**, press a shortcut or click **Clip now**. It
is **not** an auto-clipper: nothing is saved unless you ask.

It has a **dark, customisable design** with your own outline colors, profile,
favorites and folders. Voice recognition runs offline on your PC.

## Features

- Clips of 15, 30, 45 or 60 seconds, saved as MP4
- Separate volumes for voice chat (Discord), game/desktop audio and microphone
- Voice activation with your own name, plus voice samples to help it hear you
- Optional: people in your voice chat can say the phrase too (off by default)
- Optional Liquid Glass theme with its own sounds
- Global shortcut, set inside the app (default `Ctrl+Alt+C`)
- Built-in player with rename, and adjustable app sound volume
- List, grid and compact layouts, favorites, and folders with custom icons
- Profile with avatar and a croppable banner image
- First-run visual tour and tray icon

## How it works

[gpu-screen-recorder](https://git.dec05eba.com/gpu-screen-recorder) holds a
replay buffer with three audio tracks. When you clip, ffmpeg trims it to your
chosen length and mixes the tracks at your volumes. [Vosk](https://alphacephei.com/vosk/)
listens for your phrase. Voice samples do not retrain the model: they add the
wording it heard from you as an accepted phrase.

## Supported distros

| Distro | Status |
| --- | --- |
| Arch Linux | Tested |
| CachyOS, EndeavourOS, Manjaro, Garuda | (Untested) |
| Fedora, Nobara | (Untested) |
| Ubuntu 24.04+, Linux Mint 22+, Pop!_OS 24.04+ | (Untested) |
| Debian 13+ | (Untested) |

Outside Arch, the installer gets the recorder as a Flatpak unless one is already
installed. Fedora may need the full FFmpeg from RPM Fusion for thumbnails and
playback. Atomic distros such as Bazzite are not supported.

## Install

```sh
git clone https://github.com/ItsanXD/ClippedbyTux.git
cd ClippedbyTux
bash install.sh
```

The same commands work on every distro above. The installer adds the packages, downloads the English voice model and creates an
app menu entry. It needs PipeWire with `pipewire-pulse`. Install `git` first if you don't have it.

### Shortcuts on Wayland

The installer can add you to the `input` group so the shortcut works on any
compositor. **This lets any program you run read your keystrokes, including
passwords.** If you say no, the app uses your desktop's own shortcut support,
which not every desktop has.

## Usage

Open **ClippedbyTux** from your app menu. Closing the window keeps it recording
in the tray. Press `F11` for full screen. Change everything under **Settings**.

## Files

| What | Where |
| --- | --- |
| Clips and voice samples | `~/Videos/Clips` (changeable) |
| Settings | `~/.config/ClippedbyTux/ClippedbyTux.conf` |
| Library, voice model, recorder log | `~/.local/share/clippedbytux` |

## Troubleshooting

- **No clips:** read the message at the top of the app and `recorder.log`.
- **Voice chat slider does nothing:** pick another *Voice chat app* in Settings.
- **Name not recognised:** the model only knows dictionary words and common names.

## Uninstall

```sh
sudo rm -r /usr/lib/clippedbytux /usr/bin/clippedbytux /usr/share/applications/clippedbytux.desktop
rm -r ~/.local/share/clippedbytux
```

If you joined the `input` group only for this: `sudo gpasswd -d $USER input`.

## Limitations

No search or separate music volume yet.

## AI Disclaimer

ClippedbyTux was made with AI assistance. Its code and this README were largely
written with Claude, an AI model by Anthropic.

## Credits

The icon is based on Tux, the Linux mascot, created by Larry Ewing
(lewing@isc.tamu.edu) using The GIMP.
