# Setup guide

Step-by-step setup for Spotify Loop Bot, written for beginners. When a step says "type this", copy the gray box, paste it, and press Enter.

You'll rent a computer in the cloud that never turns off. It runs the official Spotify app on a virtual screen, and a small bot keeps your playlist looping on it. Nobody hears it, because cloud computers have no speakers.

**You need:**

- **Spotify Premium.** The bot won't work on a free account.
- **These project files**, downloaded with **Code → Download ZIP** and unzipped on your computer.
- **Python** on your computer ([python.org/downloads](https://www.python.org/downloads/)). Only needed once, for logging in.
- **A debit or credit card** for DigitalOcean. Prepaid and virtual cards usually get rejected.

## Why this uses the real Spotify app

The first version used **librespot**, a free, unofficial program that pretends to be a Spotify speaker. It logged in and showed up on the phone, but every song skipped after 5 to 10 seconds.

The server log showed why: `error audio key 0 1`, then `Skipping to next track`. Spotify encrypts every song, and a player has to ask Spotify for the key that unlocks each one. Spotify refused to send those keys to librespot for this account, so it couldn't play anything and jumped to the next song. This is a known problem that mostly hits newer Spotify accounts, and librespot has no fix for it.

Spotify always sends keys to its own app. So the server runs the **official Spotify app** on a virtual screen with a virtual sound card. It needs more memory (at least 2 GB), but songs play all the way through.

## Part 1: Connect the bot to your Spotify (on your computer, about 10 min)

1. Go to the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and log in.
2. Click **Create app**:
   - Name and description: anything, like "Loop Bot".
   - Redirect URI: `http://127.0.0.1:8888/callback` (then click **Add**).
   - Check **Web API**, agree to the terms and click **Save**.
3. Open the app, click **Settings**, and copy the **Client ID** and **Client secret**.
4. In the `spotify-loop-bot` folder, copy `.env.example` and name the copy `.env`. (On Windows, make sure it isn't saved as `.env.txt`.)
5. Open `.env` in Notepad or TextEdit and fill in:
   - `SPOTIPY_CLIENT_ID=` your Client ID
   - `SPOTIPY_CLIENT_SECRET=` your Client secret
   - `PLAY=` your playlist. In Spotify: **⋯ → Share → Copy link to playlist**. From `open.spotify.com/playlist/ABC123?si=...`, write `spotify:playlist:ABC123`.
   - `REPEAT=context` loops the whole playlist; `REPEAT=track` loops one song.
6. Open a terminal **inside the folder** (Windows: click the address bar, type `cmd`, press Enter. Mac: right-click the folder → **New Terminal at Folder**) and type (Mac: `pip3` / `python3`):

```
pip install -r requirements.txt
python bot.py --auth-only
```

7. A browser page opens. Click **Agree**. The terminal should say "Auth complete".
8. That saved your login in a hidden file called `.spotify_cache`. Move it into a `data` folder:
   - Windows: `mkdir data && move .spotify_cache data\`
   - Mac: `mkdir data && mv .spotify_cache data/`

## Part 2: Rent a server on DigitalOcean (about 10 min, about $12 a month)

> **Why not a free server?** Oracle Cloud's free AMD server has only 1 GB of memory, which isn't enough for the Spotify app, and its bigger free server uses an ARM processor, which Spotify's Linux app doesn't support.

1. Sign up at [digitalocean.com](https://www.digitalocean.com/).
2. Click **Create → Droplets**:
   - Region: closest to you.
   - Image: **Ubuntu**, newest version.
   - Size: **Basic → Regular →** the plan with **2 GB** of memory. Smaller plans get stuck on Spotify's loading screen.
   - Authentication: **Password** (write it down).
   - Hostname: `loopbot`. This becomes the device name in Spotify.
3. Click **Create Droplet** and copy its **IP address**.
4. Connect from a terminal on your computer, type `yes` if asked, then your password (nothing shows while you type it):

```
ssh root@YOUR_IP
```

## Part 3: Set up the server (about 20 min)

### Step 1: Send the folder to the server

In a **second** terminal on your computer, in the folder that *contains* `spotify-loop-bot`:

```
scp -r spotify-loop-bot root@YOUR_IP:~
```

Everything below is typed in the terminal connected to the server.

### Step 2: Install everything

```
curl -fsSL https://get.docker.com | sudo sh
cd ~/spotify-loop-bot
bash setup-spotify-app.sh
```

The script installs the official Spotify app, a virtual screen and a virtual sound card, adds 2 GB of backup memory, and makes everything start by itself when the server turns on. At the end, every line under "Status" should say **running**.

### Step 3: Log in to Spotify on the server (one time)

1. Install **TightVNC Viewer** (Viewer only, not the Server part).
2. In a new terminal on your computer, run this and keep it open:

```
ssh -L 5901:localhost:5900 root@YOUR_IP
```

3. In TightVNC Viewer, connect to `localhost:5901`. You'll see Spotify's login screen.
4. Log in. It can take a minute to load.
5. Close the viewer and that extra terminal. Spotify stays logged in.

### Step 4: Settings

Run `nano ~/spotify-loop-bot/.env` and make sure these lines are in it:

```
DEVICE_NAME=loopbot
REPEAT=context
SHUFFLE=false
RESUME_AFTER=15
POLL_SECONDS=10
```

Save with **Ctrl + O**, **Enter**, **Ctrl + X**. On your phone, Spotify's devices list should now show **loopbot**.

### Step 5: Start the bot

```
cd ~/spotify-loop-bot
sudo docker compose up -d --build
sudo docker compose logs -f
```

Wait for **Started playback on loopbot**, then press **Ctrl + C** (the bot keeps running). You can turn your computer off now.

## Everyday use

| You want to | Do this |
| --- | --- |
| Listen to your own music | Press play on your phone or PC. The bot stands by. |
| Go back to the loop | Pause or close Spotify. About 15 seconds later the loop resumes on loopbot. |
| Change the playlist | Edit `PLAY=` in `.env`, then `sudo docker compose up -d --force-recreate` |
| Pause the bot | `cd ~/spotify-loop-bot && sudo docker compose stop` |
| Turn it back on | `cd ~/spotify-loop-bot && sudo docker compose start` |
| See what it's doing | `cd ~/spotify-loop-bot && sudo docker compose logs --tail 20` |

## If something goes wrong

| Problem | What to do |
| --- | --- |
| Songs skip after a few seconds | That's the audio key block. Make sure you're using the Spotify app setup, not librespot. |
| loopbot isn't in Spotify's devices list | `sudo -u music XDG_RUNTIME_DIR=/run/user/$(id -u music) systemctl --user restart spotify`, wait 30 seconds, check again. |
| Spotify app is stuck loading | Run `free -h`. Under 2 GB total? Resize the droplet to 2 GB (Resize → CPU and RAM only). |
| Bot log says "Device not visible" | Copy the exact name from your phone's devices list into `DEVICE_NAME=`. |
| Bot log says "404 Not found" | Use the newest `bot.py`, then `sudo docker compose up -d --build`. |
| VNC says "loopback connections are not enabled" | TightVNC Server is running on your PC. Use `localhost:5901` and uninstall the Server part. |
| "Premium required" | Your Spotify account needs Premium. |

**Keep `.env`, the `data` folder and your server password private.** Anyone with them can control your Spotify or your server. They're listed in `.gitignore` so they never get uploaded here.
