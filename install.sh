#!/bin/bash
# Installs Jarvis for the current user. Safe to run again: your settings are kept.
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd)
APP=$HOME/.local/share/jarvis CONF=$HOME/.config/jarvis

missing=()
for c in python3 curl jq unzip sha256sum parec paplay notify-send systemctl systemd-run; do command -v $c >/dev/null || missing+=("$c"); done
if ((${#missing[@]})); then echo "Please install these first: ${missing[*]}"; exit 1; fi
command -v claude >/dev/null || { echo "Please install Claude Code first: https://claude.com/claude-code"; exit 1; }
for c in yt-dlp gtk-launch wpctl hyprctl; do command -v $c >/dev/null || echo "Note: $c is missing, so the feature that needs it will not work."; done

mkdir -p "$APP/models/whisper" "$CONF" "$HOME/.local/bin" "$HOME/.config/systemd/user"
cp "$SRC"/*.py "$APP/"
echo "Installing Python packages..."
[ -x "$APP/venv/bin/python" ] || python3 -m venv "$APP/venv"
"$APP/venv/bin/python" -m pip install -q -r "$SRC/requirements.txt"

fetch() { # url, file, sha256 (optional)
    [ -s "$2" ] && return
    echo "Downloading $(basename "$2")..."
    curl -fL --retry 3 --progress-bar -o "$2.part" "$1"
    if [ -n "${3:-}" ] && ! echo "$3  $2.part" | sha256sum -c --quiet; then rm -f "$2.part"; echo "The download did not match its checksum."; exit 1; fi
    mv "$2.part" "$2"
}
M=$APP/models
W=https://huggingface.co/Systran/faster-whisper-small/resolve/main
V=https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx
fetch $W/model.bin "$M/whisper/model.bin" 3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671
for f in config.json tokenizer.json vocabulary.txt; do fetch $W/$f "$M/whisper/$f"; done
fetch $V "$M/voice.onnx" 149984ff0aedb53d9d5a0051f5ce5d0532bca5237d7a8f16ec624d4d98904dd1
fetch $V.json "$M/voice.onnx.json"
fetch https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx "$M/speaker.onnx" 98daf9bcf1c8abf3db374fec4c27a5eda7c58705bb3f180d057b085a72a88bb5
if [ ! -d "$M/vosk" ]; then
    fetch https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip "$M/vosk.zip" 20663dcac4d5cb783a579c54d98339344a688e4ec6e1b4a4b059fd1235454cc7
    unzip -q "$M/vosk.zip" -d "$M"; mv "$M/vosk-model-small-en-in-0.4" "$M/vosk"; rm "$M/vosk.zip"
fi

if [ ! -e "$CONF/settings.env" ]; then
    key=""
    if [ -t 0 ]; then
        echo "Paste your Anthropic API key, or just press Enter if you are signed in to Claude Code."
        read -rsp "API key (hidden): " key; echo
    fi
    (umask 077; while IFS= read -r line; do
        if [ "$line" = "ANTHROPIC_API_KEY=" ]; then printf '%s%s\n' "$line" "$key"; else printf '%s\n' "$line"; fi
    done < "$SRC/settings.env.example" > "$CONF/settings.env")
fi
chmod 600 "$CONF/settings.env"

install -m 755 "$SRC/jarvis" "$HOME/.local/bin/jarvis"
install -m 644 "$SRC/jarvis.service" "$HOME/.config/systemd/user/jarvis.service"
systemctl --user daemon-reload
systemctl --user enable jarvis
systemctl --user restart jarvis
echo "Jarvis is starting. Say \"it's hammer time\", your request, then \"over and out\"."
echo "It learns your voice from the first 3 requests, then answers only you. To let anyone use it: jarvis voice anyone"
echo "If the jarvis command is not found, add ~/.local/bin to your PATH."
