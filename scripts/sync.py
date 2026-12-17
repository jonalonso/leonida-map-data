#!/usr/bin/env python3
"""Copia diaria de los datos de Open GTA 6 Map que usa la app Leonida Map.

Baja mobile/version.json del original y, si algo cambió, los archivos que la app lee.
Todo se valida en una carpeta temporal antes de tocar la copia: si el original falla,
desaparece o devuelve algo roto, el script termina con error y la copia buena se queda igual.

Uso: python3 scripts/sync.py            (datos + teselas)
     python3 scripts/sync.py --no-tiles (solo datos)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

UPSTREAM = "https://gta6.fbritoferreira.com/"
TILES_URL = "https://github.com/fbritoferreira/gta6/releases/download/tiles/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Las mismas rutas que DataUpdater.kt lee del original.
FILES = [
    "mobile/geojson/all.geojson",
    "mobile/geojson/districts.geojson",
    "data/categories.json",
    "data/l10n-es.json",
    "mobile/sprite.json",
    "mobile/sprite.png",
    "mobile/sprite@2x.json",
    "mobile/sprite@2x.png",
]
VERSION = "mobile/version.json"
TILES = {"day": "leonida-day.pmtiles", "night": "leonida-night.pmtiles"}
TILES_STATE = "tiles-state.json"
MIN_FEATURES = 1000


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "leonida-map-data-sync"})
    with urllib.request.urlopen(req, timeout=120) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status} {url}")
        return r.read()


def fetch_to(url: str, path: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "leonida-map-data-sync"})
    with urllib.request.urlopen(req, timeout=600) as r, open(path, "wb") as out:
        shutil.copyfileobj(r, out, 1 << 20)


def validate(path: str, data: bytes) -> None:
    if not data:
        raise ValueError(f"{path}: vacío")
    if path.endswith(".png"):
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"{path}: no es PNG")
        return
    doc = json.loads(data)
    if path.endswith("all.geojson"):
        n = len(doc.get("features", []))
        current = os.path.join(ROOT, path)
        old = len(json.load(open(current)).get("features", [])) if os.path.exists(current) else 0
        if n < MIN_FEATURES or n < old // 2:
            raise ValueError(f"{path}: {n} ubicaciones (antes {old}); parece roto")


def sync_data() -> bool:
    remote_raw = fetch(UPSTREAM + VERSION)
    remote = json.loads(remote_raw)
    hashes = remote.get("files") or {}
    missing = [p for p in FILES if p not in hashes]
    if missing:
        raise ValueError(f"version.json no trae {missing}")

    local_path = os.path.join(ROOT, VERSION)
    local = json.load(open(local_path)) if os.path.exists(local_path) else {"files": {}}
    if remote.get("generated", "") < local.get("generated", ""):
        raise ValueError(f"el original es más viejo ({remote.get('generated')}) que la copia ({local.get('generated')})")
    changed = [p for p in FILES if hashes[p] != local["files"].get(p) or not os.path.exists(os.path.join(ROOT, p))]
    if not changed:
        print("datos: sin cambios")
        return False

    with tempfile.TemporaryDirectory() as tmp:
        for p in changed:
            data = fetch(UPSTREAM + p)
            validate(p, data)
            dest = os.path.join(tmp, p)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            open(dest, "wb").write(data)
        # Todo bajó y es válido: recién ahora se reemplaza la copia.
        for p in changed:
            dest = os.path.join(ROOT, p)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(os.path.join(tmp, p), dest)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    open(local_path, "wb").write(remote_raw)
    print(f"datos: {len(changed)} archivos actualizados: {', '.join(changed)}")
    return True


def sync_tiles() -> bool:
    version = json.load(open(os.path.join(ROOT, VERSION)))
    state_path = os.path.join(ROOT, TILES_STATE)
    state = json.load(open(state_path)) if os.path.exists(state_path) else {}
    updated = False
    for key, name in TILES.items():
        want = ((version.get("tiles") or {}).get(key) or {}).get("hash")
        if not want or state.get(key) == want:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, name)
            fetch_to(TILES_URL + name, path)
            size = os.path.getsize(path)
            with open(path, "rb") as f:
                magic = f.read(7)
            if magic != b"PMTiles" or size < 10_000_000:
                raise ValueError(f"{name}: no parece un PMTiles válido ({size} bytes)")
            subprocess.run(["gh", "release", "upload", "tiles", path, "--clobber"], cwd=ROOT, check=True)
            sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
        state[key] = want
        state[key + "_sha256"] = sha
        updated = True
        print(f"teselas: {name} subido ({size} bytes)")
    if updated:
        json.dump(state, open(state_path, "w"), indent=1, sort_keys=True)
    else:
        print("teselas: sin cambios")
    return updated


if __name__ == "__main__":
    try:
        sync_data()
        if "--no-tiles" not in sys.argv:
            sync_tiles()
    except Exception as e:  # la copia buena queda como estaba
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
