# 🎵 Spotify Loop Bot

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Spotify](https://img.shields.io/badge/Spotify-Web%20API-1DB954?logo=spotify&logoColor=white)
![DigitalOcean](https://img.shields.io/badge/Hosted%20on-DigitalOcean-0080FF?logo=digitalocean&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

A small bot that keeps a Spotify playlist playing on loop 24/7 on a cloud server, so music keeps running on my account even when my computer is off.

<p align="center">
  <img src="screenshot.jpg" alt="Spotify showing loopbot as the active device, playing a song" width="320">
</p>

## How it works

```mermaid
flowchart LR
    subgraph Server["☁️ Cloud server (always on)"]
        Bot["🤖 bot.py<br/>(Docker)"]
        App["🎧 Spotify app<br/>(virtual screen + speaker)"]
    end
    API["Spotify Web API"]
    Phone["📱 My phone / PC"]
    Bot -- "check status / play / repeat" --> API
    API -- "controls" --> App
    Phone -- "when I listen, the bot stands by" --> API
```

- **Player:** the official Spotify desktop app runs on a Linux cloud server (DigitalOcean, 2 GB RAM) on a virtual screen (Xvfb) with a virtual sound card (PulseAudio). It shows up in Spotify as a device.
- **Bot (`bot.py`):** a Python script using the Spotify Web API (via [spotipy](https://spotipy.readthedocs.io/)). Every few seconds it checks what's playing:
  - If nothing is playing, it starts the chosen playlist on the server device, in order, with repeat on.
  - If I'm listening on another device (phone, PC), it stands by and doesn't interrupt.
  - When I stop, it resumes the loop after a short wait.
- **Deployment:** the bot runs in Docker with `restart: unless-stopped`; the player runs as systemd user services, so everything comes back after a reboot.

## The problem I hit (and how I solved it)

1. **First try: librespot.** I ran librespot, an open-source Spotify Connect client, on the server. It logged in and showed up as a device, but songs skipped after 5 to 10 seconds.
2. **Wrong guess: playback speed.** I thought audio sent to `/dev/null` was playing faster than real time, so I rate-limited it with `pv`. Songs still skipped.
3. **Reading the logs.** Every track said `error audio key 0 1` and then `Skipping to next track`. Spotify was refusing to send the decryption key for each song. This is a known issue that hits some (mostly newer) accounts, with no fix on librespot's side.
4. **The fix: run the real app.** I installed the official Spotify desktop app on the server with a virtual screen (Xvfb) and a virtual sound card (PulseAudio). The official client gets its keys normally.
5. **One more wall: memory.** On a 512 MB server the app sat on its loading screen forever. Upgrading to 2 GB fixed it.
6. **Last detail.** The Web API returned `404` when told to play on an idle desktop app, so the bot now transfers playback to the device first, then presses play.

## Setup (short version)

Requires Spotify Premium. **New to this? Follow the full beginner guide: [SETUP_GUIDE.md](SETUP_GUIDE.md).**

1. Create an app at the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) with redirect URI `http://127.0.0.1:8888/callback`.
2. Copy `.env.example` to `.env` and fill in your client ID, secret and playlist.
3. On your computer: `pip install -r requirements.txt` then `python bot.py --auth-only`. Move the created `.spotify_cache` into a `data/` folder.
4. Create an Ubuntu server with at least 2 GB RAM and copy this folder to it.
5. On the server: `bash setup-spotify-app.sh`, then log in to Spotify once through VNC over an SSH tunnel (`ssh -L 5901:localhost:5900 root@SERVER_IP`, connect a VNC viewer to `localhost:5901`).
6. Start the bot: `docker compose up -d --build`.

## Settings (`.env`)

| Setting | What it does |
| --- | --- |
| `PLAY` | Playlist/album URI, or comma-separated track URIs |
| `DEVICE_NAME` | Spotify device to play on (case-insensitive) |
| `REPEAT` | `context` loops the whole playlist, `track` loops one song |
| `SHUFFLE` | `true` / `false` |
| `YIELD_TO_ME` | Stand by while I'm playing on another device |
| `RESUME_AFTER` | Seconds of silence before resuming the loop |
| `POLL_SECONDS` | How often the bot checks |

## Built with

Python, spotipy, Docker, systemd, Xvfb, PulseAudio, DigitalOcean.

## License

[MIT](LICENSE)

Personal listening-automation project. Not affiliated with Spotify.
