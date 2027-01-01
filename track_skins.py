"""Content Manager style track skins: skins/cm_skins/<name> is copied into skins/default."""
import json, shutil
from pathlib import Path

def _folders(track):
    base = Path(track) / "skins"
    return base / "cm_skins", base / "default", base / "acm_backup", base / "acm_active.json"

def available(track):
    """[(folder, shown name)] for every skin of this track."""
    store = _folders(track)[0]
    if not store.is_dir(): return []
    found = []
    for skin in sorted((p for p in store.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        try: name = json.loads((skin / "ui_track_skin.json").read_text("utf-8-sig"), strict=False).get("name")
        except (OSError, ValueError, AttributeError): name = None
        found.append((skin.name, str(name or skin.name.replace("_", " "))))
    return found

def _record(track):
    try: return json.loads(_folders(track)[3].read_text("utf-8"))
    except (OSError, ValueError): return {"on": [], "files": []}

def active(track):
    return _record(track).get("on", [])

def apply(track, chosen):
    """Take the previous skins out, put the originals back, then copy in the chosen ones."""
    store, live, backup, record = _folders(track)
    for rel in _record(track).get("files", []):
        target, saved = live / rel, backup / rel
        if saved.is_file(): shutil.copy2(saved, target)
        elif target.is_file(): target.unlink()
    record.unlink(missing_ok=True)
    shutil.rmtree(backup, ignore_errors=True)
    copies = {}  # later skins win when two change the same file
    for skin in chosen:
        for source in sorted((store / skin).rglob("*")):
            rel = source.relative_to(store / skin).as_posix()
            if source.is_file() and rel.lower() not in ("ui_track_skin.json", "preview.png", "preview.jpg"):
                copies[rel] = source
    if not copies: return
    for rel in copies:  # keep originals safe before anything is overwritten
        if (live / rel).is_file():
            (backup / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(live / rel, backup / rel)
    record.write_text(json.dumps({"on": list(chosen), "files": list(copies)}), "utf-8")
    for rel, source in copies.items():
        (live / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source, live / rel)
