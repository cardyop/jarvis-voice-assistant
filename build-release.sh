#!/bin/bash
# Builds the files for a release into dist/: a .deb for Ubuntu, Debian and Mint, and a .tar.gz for any other Linux.
set -euo pipefail
cd "$(dirname "$0")"
V=$(cat VERSION) OUT=$PWD/dist WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct)}
FILES=(jarvis.py actions.py job.py gui.py gui.html jarvis install.sh jarvis.service jarvis-setup.desktop jarvis-autostart.desktop requirements.txt settings.env.example VERSION LICENSE README.md)
pack() { tar --owner=0 --group=0 --numeric-owner --sort=name --mtime="@$SOURCE_DATE_EPOCH" "$@"; }
put() { mkdir -p "$1"; install -m 644 "${FILES[@]}" "$1/"; chmod 755 "$1"/{install.sh,jarvis,gui.py}; }
umask 022
mkdir -p "$OUT"; rm -f "$OUT"/jarvis-* "$OUT/SHA256SUMS"

T=$WORK/tar/jarvis-$V
put "$T"; install -m 755 setup.sh "$T/setup.sh"
pack -C "$WORK/tar" -czf "$OUT/jarvis-linux.tar.gz" "jarvis-$V"

D=$WORK/deb
put "$D/usr/share/jarvis-voice-assistant"
mkdir -p "$D/usr/bin" "$D/usr/share/applications" "$D/usr/share/doc/jarvis-voice-assistant" "$WORK/control"
printf '#!/bin/sh\nexec python3 /usr/share/jarvis-voice-assistant/gui.py "$@"\n' > "$D/usr/bin/jarvis-setup"; chmod 755 "$D/usr/bin/jarvis-setup"
install -m 644 jarvis-setup.desktop "$D/usr/share/applications/"
install -m 644 LICENSE "$D/usr/share/doc/jarvis-voice-assistant/copyright"
cat > "$WORK/control/control" <<END
Package: jarvis-voice-assistant
Version: $V
Architecture: all
Maintainer: cardyop <cardyop@users.noreply.github.com>
Installed-Size: $(du -sk "$D" | cut -f1)
Depends: python3 (>= 3.11), python3-venv, curl, jq, unzip, util-linux, pulseaudio-utils, libnotify-bin, xdg-utils, systemd
Recommends: yt-dlp, libgtk-3-bin, wireplumber
Section: utils
Priority: optional
Homepage: https://github.com/cardyop/jarvis-voice-assistant
Description: Voice assistant for Linux, powered by Claude Code
 Say "it's hammer time", your request, then "over and out". Jarvis replies
 aloud, opens apps and websites, and hands bigger jobs to Claude Code.
 .
 This package adds the setup window. Open Jarvis from the app menu to finish.
END
echo 2.0 > "$WORK/debian-binary"
pack -C "$WORK/control" -czf "$WORK/control.tar.gz" ./control
pack -C "$D" -czf "$WORK/data.tar.gz" .
(cd "$WORK" && ar rcD "$OUT/jarvis-debian-ubuntu.deb" debian-binary control.tar.gz data.tar.gz)
(cd "$OUT" && sha256sum jarvis-* > SHA256SUMS)
ls -l "$OUT"
