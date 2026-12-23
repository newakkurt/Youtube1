"""NetCmd-Site (Cisco / Huawei / Aruba komut karsiliklari) icerik kaynagi.

Workflow, NetCmd-Site reposunu `netcmd/` klasorune ceker; bu modul oradaki
data/commands.json + data/i18n.json dosyalarindan icerik uretir.
"""
import json
import os
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _dir():
    cands = [os.environ.get("NETCMD_DIR", ""), str(HERE / "netcmd"), str(HERE.parent / "NetCmd-Site")]
    for c in cands:
        if c and (Path(c) / "data" / "commands.json").exists():
            return Path(c)
    return None


def load_commands():
    d = _dir()
    if not d:
        return []
    try:
        cmds = json.loads((d / "data" / "commands.json").read_text(encoding="utf-8"))
        i18n = json.loads((d / "data" / "i18n.json").read_text(encoding="utf-8"))
        en_items = i18n.get("items", {}) if isinstance(i18n, dict) else {}
    except Exception as exc:
        print("NetCmd verisi okunamadi:", str(exc)[:150])
        return []
    out = []
    for c in cmds if isinstance(cmds, list) else []:
        if not isinstance(c, dict) or not c.get("slug"):
            continue
        en = (en_items.get(c["slug"]) or {}).get("en") or {}
        out.append({
            "slug": c["slug"],
            "title": c.get("title", ""),
            "title_en": en.get("title") or c.get("title", ""),
            "cat": c.get("cat", ""),
            "note": c.get("note", ""),
            "note_en": en.get("note") or c.get("note", ""),
            "cisco": c.get("cisco") or {},
            "huawei": c.get("huawei") or {},
            "aruba": c.get("aruba") or {},
        })
    return out


def available():
    return bool(load_commands())


def pick_command(used=None):
    cmds = load_commands()
    if not cmds:
        return None
    used = set(used or [])
    fresh = [c for c in cmds if c["slug"] not in used] or cmds
    return random.choice(fresh)


def _lines(block):
    items = block.get("cmds") or []
    return "; ".join(str(x) for x in items) if items else "-"


def prompt_block(cmd):
    return (
        f"Topic: {cmd['title_en']} (category: {cmd['cat']})\n"
        f"Cisco ({cmd['cisco'].get('mode', 'CLI')}): {_lines(cmd['cisco'])}\n"
        f"Huawei ({cmd['huawei'].get('mode', 'CLI')}): {_lines(cmd['huawei'])}\n"
        f"Aruba ({cmd['aruba'].get('mode', 'CLI')}): {_lines(cmd['aruba'])}\n"
        f"Note: {cmd['note_en']}"
    )
