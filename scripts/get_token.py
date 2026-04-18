#!/usr/bin/env python3
"""
get_token.py - OAuth helper to obtain a Spotify refresh token.

Usage:
    1. Create a Spotify app at https://developer.spotify.com/dashboard
    2. Add redirect URI:  http://127.0.0.1:8888/callback
    3. Export your app's credentials (or put them in a local .env that
       you don't commit):
           export SPOTIFY_CLIENT_ID=...
           export SPOTIFY_CLIENT_SECRET=...
    4. Run:
           python3 get_token.py
    5. Open the printed AUTH_URL in a browser, approve, and you'll be
       redirected to localhost where this script captures the code.
    6. The refresh token is printed to stdout AND written to
       .refresh_token at the repo root (gitignored).
    7. Paste it into spotify-controller/secrets.h as SECRET_REFRESH_TOKEN.

No credentials are embedded in this file. If the required env vars
aren't set, the script prompts for them interactively.
"""
import os
import pathlib
import sys
import urllib.parse
import getpass
from http.server import HTTPServer, BaseHTTPRequestHandler

try:
    from spotipy.oauth2 import SpotifyOAuth
except ImportError:
    sys.exit("Missing dependency: pip install spotipy")

# Write credential files to repo root (covered by .gitignore there)
CREDS_DIR = pathlib.Path(__file__).parent.parent

client_id     = os.environ.get("SPOTIFY_CLIENT_ID")     or input("SPOTIFY_CLIENT_ID: ").strip()
client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET") or getpass.getpass("SPOTIFY_CLIENT_SECRET: ").strip()

if not client_id or not client_secret:
    sys.exit("client_id and client_secret are required.")

auth_manager = SpotifyOAuth(
    client_id     = client_id,
    client_secret = client_secret,
    redirect_uri  = "http://127.0.0.1:8888/callback",
    scope         = "user-read-playback-state user-modify-playback-state",
    open_browser  = False,
    cache_path    = str(CREDS_DIR / ".spotify-token-cache"),
)

auth_url = auth_manager.get_authorize_url()
(CREDS_DIR / ".auth_url").write_text(auth_url)
print(f"AUTH_URL: {auth_url}", flush=True)
print("Open the URL above in a browser, approve, then return here.", flush=True)
print("Waiting for Spotify login...", flush=True)

# Local server captures the OAuth callback automatically
received = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "code" in params:
            received.append(params["code"][0])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<h2>Done! You can close this tab.</h2>")

    def log_message(self, *args):
        pass  # silence server logs


server = HTTPServer(("127.0.0.1", 8888), Handler)
server.handle_request()  # blocks until one request comes in

if not received:
    sys.exit("No auth code received.")

token_info = auth_manager.get_access_token(received[0])
refresh_token = token_info["refresh_token"]
(CREDS_DIR / ".refresh_token").write_text(refresh_token)
print(f"\nREFRESH_TOKEN: {refresh_token}", flush=True)
print(f"\nAlso written to: {CREDS_DIR / '.refresh_token'}", flush=True)
print("Paste this into ../spotify-controller/secrets.h as SECRET_REFRESH_TOKEN.")
