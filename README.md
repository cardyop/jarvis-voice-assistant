# Jarvis

A voice assistant for Linux, powered by Claude Code.

Say **"it's hammer time"**, speak your request in English or Hindi, then say **"over and out"**. Jarvis replies aloud. It can open apps and websites, play YouTube, change the volume, set reminders, take notes, search the web, and hand bigger jobs such as files and code to Claude Code.

## Install

You need Linux and your own [Claude](https://claude.com/claude-code) account or Anthropic API key. There is no Windows or Mac version.

**Ubuntu 24.04 or newer, Debian 12 or newer, Linux Mint 22 or newer:** download `jarvis-debian-ubuntu.deb` from the [latest release](https://github.com/cardyop/jarvis-voice-assistant/releases/latest), then install it:

```bash
sudo apt install ~/Downloads/jarvis-debian-ubuntu.deb
```

Then open **Jarvis** from your app menu.

**Any other Linux:** download `jarvis-linux.tar.gz` from the same page, then:

```bash
tar xzf ~/Downloads/jarvis-linux.tar.gz
./jarvis-1.0.0/setup.sh
```

Either way, a setup window opens in your web browser. It checks your computer, connects Claude, tests your microphone and installs Jarvis. About 1 GB is downloaded. Later, open **Jarvis** from the app menu to switch it on or off, change settings or relearn your voice.

The setup window is served by a small program on your own computer. It cannot be reached from the network or from other websites, and it closes itself when it is not used for 10 minutes.

### Without the setup window

```bash
git clone https://github.com/cardyop/jarvis-voice-assistant.git
cd jarvis-voice-assistant
./install.sh
```

The installer asks for your API key. Press Enter to skip the key if you are already signed in to Claude Code.

## What it runs on

- Linux with systemd, and PipeWire or PulseAudio (`parec` and `paplay`)
- Python 3.11 or newer with `venv`, plus `curl`, `jq`, `unzip` and `notify-send`
- About 2.5 GB of free disk space while installing, and up to 3 GB of memory
- Optional: `yt-dlp` (YouTube), `gtk-launch` (apps), `wpctl` (volume), `xdg-terminal-exec` (showing Claude Code's work)

It was built on [Omarchy](https://omarchy.org). Switching desktops and stopping YouTube use Omarchy's Hyprland setup and will not work elsewhere. The browser, reminders and screen lock have fallbacks for other desktops. The setup window and installation have been tested on Ubuntu 24.04 in a container, not on every desktop.

## Your API key

The key is saved only on your computer, in `~/.config/jarvis/settings.env`, readable only by your user. It is outside this folder, so it cannot be committed by accident. To change it, edit that file and run `systemctl --user restart jarvis`. API use is billed to your own account.

You can also choose a microphone and list your projects there, or do all of this in the setup window. See `settings.env.example`.

## Use

```
jarvis on | off | toggle | status | log
jarvis voice          # how many voice lessons it has had
jarvis voice learn    # forget the voice it knows and learn a new one
jarvis voice anyone   # answer everybody
```

## Your voice only

Jarvis learns your voice from the first 3 requests it answers, so make those yourself, somewhere quiet. After that it checks the start phrase, the end phrase and the whole request, and ignores other people. If it stops recognising you, run `jarvis voice learn`. `jarvis log` shows how well each check matched.

This is a convenience, not a lock: a recording of you, or someone who sounds very like you, can get through. It has been tested mostly with computer-made voices.

## Privacy and safety

- Listening and transcription happen on your computer. Audio is not uploaded.
- Your voice is kept as a list of numbers in `~/.local/share/jarvis/voice.json`, readable only by your user. No recordings are kept.
- The words of each request are sent to Claude. Recent requests and the last Claude Code result are kept in `~/.local/share/jarvis`, and Claude Code keeps its own conversation history.
- **Jarvis can hand your request to Claude Code, which can change files and run commands** in auto permission mode. It is told to ask aloud before anything hard to undo, but that is an instruction, not a guarantee. Until it has learned your voice, or after `jarvis voice anyone`, anyone who can speak near your microphone can use it.

## Tests

`test.py` plays computer-made speech through the real pipeline without the microphone or Claude. Run tests from a separate copy of the installed folder, because some overwrite `job.json`, which a running Jarvis reads aloud. `voice_test.py` checks that strangers are ignored, and needs a [Piper voice with many speakers](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/libritts_r/medium). `brain_test.py` and `code_test.py` use your Claude account, and `extra_test.py` stops any running Jarvis job.

## Remove

```bash
jarvis off
rm -r ~/.local/share/jarvis ~/.config/jarvis ~/.local/bin/jarvis ~/.config/systemd/user/jarvis.service
rm -f ~/.config/autostart/jarvis.desktop ~/.local/share/applications/jarvis-setup.desktop
sudo apt remove jarvis-voice-assistant   # only if you installed the .deb
```

## Making a release

Put the new number in `VERSION` and in the folder name above, then run `./build-release.sh`. It writes the downloads to `dist/`.

## Credits

Speech by [Vosk](https://alphacephei.com/vosk/), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Piper](https://github.com/rhasspy/piper). Voice recognition by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) with a [3D-Speaker](https://github.com/modelscope/3D-Speaker) model. These and their models have their own licences.
