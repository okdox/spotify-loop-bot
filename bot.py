"""Spotify loop bot: keeps your chosen music playing on repeat on a named Spotify Connect device."""
import logging
import os
import sys
import time

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()

SCOPE = "user-read-playback-state user-modify-playback-state user-read-currently-playing"
CACHE = os.environ.get("TOKEN_CACHE", ".spotify_cache")

# What to play: a playlist/album/artist URI, OR comma-separated track URIs.
PLAY = [p.strip() for p in os.environ.get("PLAY", "").split(",") if p.strip()]
DEVICE_NAME = os.environ.get("DEVICE_NAME", "LoopBot")
# "context" = loop the whole playlist/album/list, "track" = loop one song, "off"
REPEAT = os.environ.get("REPEAT", "context").lower()
SHUFFLE = os.environ.get("SHUFFLE", "false").lower() == "true"
VOLUME = os.environ.get("VOLUME")  # optional 0-100
POLL = int(os.environ.get("POLL_SECONDS", "20"))
# If true, the bot restarts playback when it's paused/stopped or playing something else.
ENFORCE = os.environ.get("ENFORCE", "true").lower() == "true"
# If true, the bot stands by while you're playing music on another device (phone, PC...).
YIELD_TO_ME = os.environ.get("YIELD_TO_ME", "true").lower() == "true"
# Seconds of nothing playing before the bot starts the loop again.
RESUME_AFTER = int(os.environ.get("RESUME_AFTER", "60"))

_idle_since = None
_standing_by = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("loopbot")


def client() -> spotipy.Spotify:
    auth = SpotifyOAuth(
        scope=SCOPE,
        cache_path=CACHE,
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=auth, requests_timeout=15, retries=3)


def is_context(uri: str) -> bool:
    return uri.split(":")[1] in ("playlist", "album", "artist") if uri.count(":") >= 2 else False


def start(sp, device_id):
    # Desktop apps must be made the active player before they accept "play".
    try:
        sp.transfer_playback(device_id=device_id, force_play=False)
        time.sleep(2)
    except Exception as e:
        log.warning("Could not switch to %s first: %s", DEVICE_NAME, e)
    kwargs = {"device_id": device_id}
    if len(PLAY) == 1 and is_context(PLAY[0]):
        kwargs["context_uri"] = PLAY[0]
    else:
        kwargs["uris"] = PLAY
    sp.start_playback(**kwargs)
    time.sleep(2)
    sp.repeat(REPEAT, device_id=device_id)
    sp.shuffle(SHUFFLE, device_id=device_id)
    if VOLUME:
        sp.volume(int(VOLUME), device_id=device_id)
    log.info("Started playback on %s (repeat=%s shuffle=%s)", DEVICE_NAME, REPEAT, SHUFFLE)


def tick(sp):
    global _idle_since, _standing_by
    device = next((d for d in sp.devices().get("devices", []) if d["name"].lower() == DEVICE_NAME.lower()), None)
    if not device:
        log.warning("Device %r not visible to Spotify yet. Is the speaker service running?", DEVICE_NAME)
        return
    pb = sp.current_playback()
    on_target = bool(pb and (pb.get("device") or {}).get("id") == device["id"])
    playing = bool(pb and pb.get("is_playing"))

    # You're listening somewhere else: stay out of the way.
    if playing and not on_target and YIELD_TO_ME:
        if not _standing_by:
            log.info("You're playing on %s. Standing by.", (pb.get("device") or {}).get("name"))
            _standing_by = True
        _idle_since = None
        return
    _standing_by = False

    if playing and on_target:
        _idle_since = None
        if ENFORCE and len(PLAY) == 1 and is_context(PLAY[0]):
            ctx = (pb.get("context") or {}).get("uri")
            if ctx != PLAY[0]:
                start(sp, device["id"])
                return
        if ENFORCE and pb.get("repeat_state") != REPEAT:
            sp.repeat(REPEAT, device_id=device["id"])
            log.info("Re-applied repeat=%s", REPEAT)
        return

    if not ENFORCE:
        return

    # Nothing is playing (or YIELD_TO_ME is off): resume after the wait.
    wait = RESUME_AFTER if YIELD_TO_ME else 0
    if _idle_since is None:
        _idle_since = time.time()
        if wait:
            log.info("Nothing playing. Resuming loop in %ss.", wait)
    if time.time() - _idle_since >= wait:
        start(sp, device["id"])
        _idle_since = None


def main():
    if not PLAY:
        sys.exit("Set PLAY in .env (a playlist/album URI or comma-separated track URIs).")
    sp = client()
    log.info("Logged in as %s", sp.current_user()["id"])
    if "--auth-only" in sys.argv:
        log.info("Auth complete. Token saved to %s", CACHE)
        return
    backoff = POLL
    while True:
        try:
            tick(sp)
            backoff = POLL
        except Exception as e:  # keep running no matter what
            log.error("Tick failed: %s", e)
            backoff = min(backoff * 2, 300)
        time.sleep(backoff)


if __name__ == "__main__":
    main()
