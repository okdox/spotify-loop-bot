#!/bin/bash
# Installs the official Spotify app on this server (virtual screen + virtual speaker).
# Run as root:  bash setup-spotify-app.sh
set -e

echo "== Turning off the old speaker =="
systemctl disable --now loopbot-speaker 2>/dev/null || true

echo "== Adding 2 GB of swap (extra memory) =="
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo "== Installing programs (takes a few minutes) =="
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y xvfb x11vnc openbox pulseaudio dbus-user-session snapd
snap install spotify

echo "== Creating a 'music' user to run Spotify =="
id music >/dev/null 2>&1 || useradd -m -s /bin/bash music
loginctl enable-linger music
UIDM=$(id -u music)
sleep 3

D=/home/music/.config/systemd/user
mkdir -p "$D"

cat > "$D/xvfb.service" <<'EOF'
[Unit]
Description=Virtual screen
[Service]
ExecStart=/usr/bin/Xvfb :99 -screen 0 1280x800x24 -nolisten tcp
Restart=always
[Install]
WantedBy=default.target
EOF

cat > "$D/openbox.service" <<'EOF'
[Unit]
Description=Window manager
After=xvfb.service
Requires=xvfb.service
[Service]
Environment=DISPLAY=:99
ExecStartPre=/bin/sleep 2
ExecStart=/usr/bin/openbox
Restart=always
[Install]
WantedBy=default.target
EOF

cat > "$D/vnc.service" <<'EOF'
[Unit]
Description=Screen viewer (only reachable through SSH)
After=xvfb.service
Requires=xvfb.service
[Service]
ExecStartPre=/bin/sleep 2
ExecStart=/usr/bin/x11vnc -display :99 -localhost -forever -shared -nopw -quiet
Restart=always
[Install]
WantedBy=default.target
EOF

cat > "$D/spotify.service" <<'EOF'
[Unit]
Description=Spotify app
After=xvfb.service openbox.service pulseaudio.service
Requires=xvfb.service
Wants=pulseaudio.service
[Service]
Environment=DISPLAY=:99
ExecStartPre=/bin/sleep 5
ExecStart=/snap/bin/spotify
Restart=always
RestartSec=10
[Install]
WantedBy=default.target
EOF

chown -R music:music /home/music/.config
export XDG_RUNTIME_DIR=/run/user/$UIDM
sudo -u music XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR systemctl --user daemon-reload
sudo -u music XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR systemctl --user enable --now pulseaudio.socket pulseaudio.service xvfb.service openbox.service vnc.service spotify.service

sleep 10
echo
echo "== Status =="
sudo -u music XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR systemctl --user --no-pager --plain list-units xvfb.service openbox.service vnc.service spotify.service pulseaudio.service
echo
echo "Done. Next: log in to Spotify through the screen viewer (see the steps in chat)."
