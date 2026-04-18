# scripts/

Helper scripts for the Shower Music Controller project. None of these run on
the ESP32 — they're developer tools you run on your computer once.

---

## Setup

```bash
cd scripts
pip install -r requirements.txt
```

For `breadboard_diagram.py`, you also need the system `cairo` library:

```bash
# macOS
brew install cairo

# Linux (Debian/Ubuntu)
sudo apt install libcairo2
```

---

## Scripts

### `get_token.py` — Spotify OAuth token

Runs a one-time OAuth flow to obtain the Spotify refresh token you paste into
`spotify-controller/secrets.h`. You only ever need to do this once (or when
rotating credentials).

```bash
export SPOTIFY_CLIENT_ID=your_client_id
export SPOTIFY_CLIENT_SECRET=your_client_secret
python3 get_token.py
```

1. Opens the printed `AUTH_URL` in a browser.
2. Log in to Spotify and approve.
3. The refresh token is printed to the terminal and written to
   `.refresh_token` at the repo root (gitignored).
4. Copy the token value into `spotify-controller/secrets.h` as
   `SECRET_REFRESH_TOKEN`.

After the first flash you can also update the token without reflashing via
the boot-time setup portal (hold PLAY for 5 s while powering on).

---

### `shower_remote_guide.py` — PDF build guide

Regenerates `docs/Shower_Music_Controller_Guide.pdf` — the full build guide
with wiring tables, BOM, drilling diagrams, and troubleshooting.

```bash
python3 shower_remote_guide.py
```

Output: `../docs/Shower_Music_Controller_Guide.pdf`

Reference images (`arduino_pinout.jpeg`, `charge_port_pinout.jpeg`) are read
from `project-images/` at the repo root. Edit the script to update any section of the guide.

---

### `breadboard_diagram.py` — Breadboard wiring diagram

Regenerates `docs/breadboard_wiring.jpg` — the annotated breadboard wiring
diagram used in the build guide.

```bash
python3 breadboard_diagram.py
```

Output: `../docs/breadboard_wiring.jpg`

The script builds the diagram as an SVG string in memory, converts it to JPEG
via cairosvg + Pillow, and writes directly to `docs/`. No `.svg` file is kept.
