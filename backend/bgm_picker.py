"""Round-robin background music picker for Lankan Diary & Uni Gang LK videos."""

from pathlib import Path

BGM_TRACKS_DIR = Path(r"E:\fb-content-hub\backend\assets\bgm_tracks")
BGM_FALLBACK = Path(r"E:\fb-content-hub\backend\assets\bgm_ambient.wav")
BGM_INDEX_FILE = Path(r"E:\fb-content-hub\backend\assets\.bgm_index")


def pick_next_bgm() -> Path:
    """Return the next background music track in round-robin order."""
    tracks = []
    if BGM_TRACKS_DIR.exists():
        tracks = sorted(
            p for p in BGM_TRACKS_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac"}
        )
    if not tracks:
        return BGM_FALLBACK

    idx = 0
    try:
        if BGM_INDEX_FILE.exists():
            idx = int(BGM_INDEX_FILE.read_text(encoding="utf-8").strip() or "0")
    except Exception:
        idx = 0

    chosen = tracks[idx % len(tracks)]
    try:
        BGM_INDEX_FILE.write_text(str((idx + 1) % len(tracks)), encoding="utf-8")
    except Exception:
        pass
    return chosen
