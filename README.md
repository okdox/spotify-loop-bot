# 🎵 Spotify Loop Bot

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Spotify](https://img.shields.io/badge/Spotify-Web%20API-1DB954?logo=spotify&logoColor=white)
![DigitalOcean](https://img.shields.io/badge/Hosted%20on-DigitalOcean-0080FF?logo=digitalocean&logoColor=white)

A small bot that keeps a Spotify playlist playing on loop 24/7 on a cloud server, so music keeps running on my account even when my computer is off.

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

## Why the official app?

I first used librespot (an open-source Spotify Connect client). It connected fine, but Spotify refused to send audio decryption keys to my account ("audio key error"), so every track skipped after a few seconds. Running the official client on the server avoids that.

## Setup (short version)

Requires Spotify Premium.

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

Personal project. Not affiliated with Spotify.
