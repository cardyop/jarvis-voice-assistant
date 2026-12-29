# Jarvis

A voice assistant for Linux, powered by Claude Code.

Say **"it's hammer time"**, speak your request in English or Hindi, then say **"over and out"**. Jarvis replies aloud. It can open apps and websites, play YouTube, change the volume, set reminders, take notes, search the web, and hand bigger jobs such as files and code to Claude Code.

## What you need

- Linux with systemd, and PipeWire or PulseAudio (`parec` and `paplay`)
- Python 3.11 or newer with `venv`, plus `curl`, `unzip` and `notify-send`
- [Claude Code](https://claude.com/claude-code), with a sign-in or your own Anthropic API key
- About 1.5 GB of disk space, and up to 3 GB of memory
- Optional: `yt-dlp` (YouTube), `gtk-launch` (apps), `wpctl` (volume), `xdg-terminal-exec` (showing Claude Code's work)

It was built on [Omarchy](https://omarchy.org). Switching desktops and stopping YouTube use Omarchy's Hyprland setup and will not work elsewhere. The browser, reminders and screen lock have fallbacks for other desktops, but those have not been tested there.

## Install

```bash
git clone https://github.com/cardyop/jarvis-voice-assistant.git
cd jarvis-voice-assistant
./install.sh
```

The installer downloads about 600 MB of speech models and asks for your API key. Press Enter to skip the key if you are already signed in to Claude Code.

## Your API key

The key is saved only on your computer, in `~/.config/jarvis/settings.env`, readable only by your user. It is outside this folder, so it cannot be committed by accident. To change it, edit that file and run `systemctl --user restart jarvis`. API use is billed to your own account.

You can also choose a microphone and list your projects there. See `settings.env.example`.

## Use

```
jarvis on | off | toggle | status | log
```

## Privacy and safety

- Listening and transcription happen on your computer. Audio is not uploaded.
- The words of each request are sent to Claude. Recent requests and the last Claude Code result are kept in `~/.local/share/jarvis`, and Claude Code keeps its own conversation history.
- **Jarvis can hand your request to Claude Code, which can change files and run commands** in auto permission mode. It is told to ask aloud before anything hard to undo, but that is an instruction, not a guarantee. Anyone who can speak near your microphone can use it.

## Tests

`test.py` plays computer-made speech through the real pipeline without the microphone or Claude. Run tests from a separate copy of the installed folder, because some overwrite `job.json`, which a running Jarvis reads aloud. `brain_test.py` and `code_test.py` use your Claude account, and `extra_test.py` stops any running Jarvis job.

## Remove

```bash
jarvis off
rm -r ~/.local/share/jarvis ~/.config/jarvis ~/.local/bin/jarvis ~/.config/systemd/user/jarvis.service
```

## Credits

Speech by [Vosk](https://alphacephei.com/vosk/), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Piper](https://github.com/rhasspy/piper). These and their models have their own licences.
