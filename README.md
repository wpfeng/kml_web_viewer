# KML/KMZ Map Viewer & Editor

A lightweight, browser-based tool for viewing local KML/KMZ files on global base maps, drawing simple features (points, lines, polygons), editing layer styles, and exporting results as KML or PNG. Built entirely on open-source libraries: Flask (Python backend) + Leaflet / leaflet-draw / togeojson / JSZip / html2canvas (frontend, loaded via CDN).

## Features

- **Global base maps**: OpenStreetMap, Esri Satellite, Esri Topo, CartoDB Dark (switchable)
- **Open local KML/KMZ**: parsed locally in the browser (files are never uploaded)
  - KMZ embedded images (`GroundOverlay`) supported, including `rotation`
  - KML referencing local PNGs: multi-select them together, or set a local data directory
  - `NetworkLink` supported (e.g., USGS earthquake feeds/event pages), KML and KMZ targets, nested links up to 3 levels
  - NaN/background areas of PNG overlays can be auto-made transparent (corner-color detection with adjustable tolerance)
- **Draw & edit**: markers, polylines, polygons, rectangles; edit vertices and delete
- **Style editing**: click a feature to change stroke color/width/opacity, fill color/opacity, and point radius; apply to one feature or all layers; styles are written into exported KML
- **Layer panel**: per-layer visibility checkboxes and per-file removal (memory released on removal)
- **Export**: KML (browser download or save to server directory) and map snapshot PNG (2x resolution, WYSIWYG)

## Requirements

- Python 3.8 or newer
- Internet access (base map tiles and frontend CDN libraries)
- A modern browser (Chrome / Edge / Firefox)

## Python Dependencies

`serve.py` needs **only one third-party package**; everything else comes from the Python standard library.

| Module | Type | Install command | Used for |
|---|---|---|---|
| `flask` | Third-party (required) | `pip install flask` | Local HTTP server: serves the page, saves KML, reads local images, proxies remote KML/KMZ |
| `argparse` | Standard library | — (bundled) | `--host` / `--port` command-line arguments |
| `os`, `re`, `datetime` | Standard library | — (bundled) | Paths, safe filenames, timestamped exports |
| `urllib.parse`, `urllib.request` | Standard library | — (bundled) | `/api/proxy` remote KML/KMZ download |

Frontend libraries (Leaflet, leaflet-draw, togeojson, JSZip, html2canvas, leaflet-imageoverlay-rotated) are plain JavaScript loaded from public CDNs — **no `pip` or `npm` installation is needed** for them.

## Installation

1. Make sure Python 3.8+ is installed (`python --version`). On Windows, install from [python.org](https://www.python.org/downloads/) and tick **"Add Python to PATH"**.
2. Install the only required package:
   ```bash
   pip install flask
   ```
   (Optional, for a clean environment: `python -m venv .venv && source .venv/bin/activate` — `.venv\Scripts\activate` on Windows — then run the pip command.)
3. Place `index.html`, `serve.py`, and this `README.md` in the same folder, e.g. `kml_editor/`.

## Running

```bash
python serve.py                # default http://127.0.0.1:5000
python serve.py --host 0.0.0.0 --port 8080   # share on LAN
```

Then open the printed URL in a browser.

> Zero-install alternative: double-click `index.html` to use it without Flask. Everything works except server-side saving (`/api/save`), local image lookup (`/api/localfile`), and the download proxy (`/api/proxy`).

## Configuration

All configuration lives in `serve.py`:

| Item | Location | Default | Description |
|---|---|---|---|
| Listen host/port | CLI args `--host`, `--port` | `127.0.0.1:5000` | Use `0.0.0.0` to allow LAN access |
| Save directory | `SAVE_DIR` | `./saved_kml/` | Where "Save KML to server" writes files |
| Proxy whitelist | `PROXY_ALLOWED_SUFFIXES` | `(".usgs.gov", "usgs.gov")` | Domains the `/api/proxy` endpoint may fetch (for `NetworkLink` targets that block browser CORS). Add suffixes as needed, e.g. `".noaa.gov"` |

Server API endpoints:

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Serves `index.html` |
| `/api/save` | POST | Saves posted KML text into `SAVE_DIR` (optional `filename` field) |
| `/api/list` | GET | Lists KML files already in `SAVE_DIR` |
| `/api/localfile?path=...` | GET | Reads a local image by absolute path (for KML image `href`s) |
| `/api/proxy?url=...` | GET | Fetches a remote KML/KMZ from whitelisted domains |

Frontend options (panel in the page):

- **Overlay opacity slider** — overall transparency of loaded PNG overlays
- **NaN/background auto-transparency** — checkbox + color tolerance (default 10; increase to 20–30 for JPEG-compressed or resampled backgrounds)
- **Local data directory** — absolute folder path used to resolve relative image `href`s in KML (requires Flask)

## Usage notes

- **NaN transparency is applied at load time**: after toggling the checkbox or changing tolerance, reload the file.
- **Hidden layers are excluded** from both PNG and KML exports (WYSIWYG).
- **Markers** are converted to colored circle symbols when a style is applied (default pin icons cannot be recolored).
- **Duplicate file names replace** the previously loaded layer instead of stacking; use "Clear all" to release all memory.
- Exported KML keeps feature styles (`<Style>`), names, descriptions, and ground overlays (`href` unchanged).

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Blank page or missing controls | No internet access for CDN libraries/tiles; check network |
| KML opens but shows nothing | It may contain only a `NetworkLink` to a CORS-blocked host; run via Flask and add the host to `PROXY_ALLOWED_SUFFIXES` |
| PNG overlay not showing | Image `href` unresolved; multi-select the image with the KML, or fill in the local data directory |
| NaN areas not fully transparent | Increase color tolerance; or the NaN color is not at image corners (contact maintainer for a color-picker tool) |
| PNG export missing tiles | Some tile servers block CORS; switch base map and retry |
| Port already in use | Start with another port: `python serve.py --port 8080` |

## Memory management

Blob URLs from KMZ extraction and NaN processing are registered and released when a file is removed or "Clear all" is clicked. Large canvases (NaN processing, PNG export) are freed immediately after use.
