#!/usr/bin/env python3
"""Nota theme registry tool (stdlib only).

  validate [ID ...]   check every theme in themes/ (or only the given ids) against the
                      theme-file rules of the released Nota
  build [--out DIR]   validate, then write DIR/index.json (what Nota downloads) and index.html

The colour-token catalogue comes from the built-in Studio Dark theme of the released Nota
(the nota repo's main branch), because every theme must define exactly those tokens. Set
NOTA_THEME_CATALOGUE to a local theme file (or another URL) to check against a different build.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "themes"

SCHEMA_VERSION = 1
MAX_FILE_BYTES = 256 * 1024
MAX_NAME = 40
MAX_FAMILY = 100
MIN_ROUNDNESS, MAX_ROUNDNESS = 0, 2
MIN_STEP, MAX_STEP = 0, 24
RADIUS_STEPS = {"card", "group", "field", "cell", "valueBar", "switch", "fine"}
FORMATS = {1, 2, 3}
# Ids Nota keeps for itself: the built-in themes and the "follow system" choice.
RESERVED_IDS = {"system", "studio-dark", "studio-light", "ember-graphite", "ember-paper"}
# Tokens that may be translucent (NotaThemes.AlphaTokens); every other colour must be opaque.
ALPHA_TOKENS = {"ShadowBevel", "ShadowPopover", "ShadowModal", "Well", "WellTrack", "KnobTrack",
                "DeviceSectionEdge", "Bevel"}
TOP_LEVEL = {"formatVersion", "id", "name", "kind", "font", "radius", "colors"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
HEX_RE = re.compile(r"^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
CATALOGUE_URL = "https://raw.githubusercontent.com/nota-daw/nota/main/src/managed/Nota.App/Theme/Themes/studio-dark.json"
UA = "nota-themes-registry"


def catalogue() -> list[str]:
    source = os.environ.get("NOTA_THEME_CATALOGUE", CATALOGUE_URL)
    if "://" in source:
        req = urllib.request.Request(source, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    else:
        data = json.loads(Path(source).read_text(encoding="utf-8"))
    tokens = list(data["colors"])
    if not tokens:
        raise SystemExit(f"no colour tokens in {source}")
    return tokens


def theme_files(ids: list[str] | None = None) -> list[Path]:
    files = sorted(THEMES.glob("*.json"))
    if ids:
        wanted = set(ids)
        files = [p for p in files if p.stem in wanted]
        missing = wanted - {p.stem for p in files}
        if missing:
            raise SystemExit(f"no theme file for {sorted(missing)}")
    return files


def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and not math.isnan(v)


def validate_theme(path: Path, tokens: list[str]) -> tuple[list[str], dict | None]:
    errs: list[str] = []

    def err(msg: str) -> None:
        errs.append(f"{path.name}: {msg}")

    raw = path.read_bytes()
    if len(raw) > MAX_FILE_BYTES:
        err(f"larger than {MAX_FILE_BYTES // 1024} KB")
        return errs, None
    try:
        t = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        err(f"not valid UTF-8 JSON ({e})")
        return errs, None
    if not isinstance(t, dict):
        err("must be a JSON object")
        return errs, None

    version = t.get("formatVersion")
    if not (isinstance(version, int) and not isinstance(version, bool) and version in FORMATS):
        err("formatVersion must be 1, 2 or 3")
        version = 0

    tid = t.get("id")
    if not isinstance(tid, str) or not ID_RE.match(tid) or len(tid) > 50:
        err("id must be lowercase letters and digits in dash-separated groups, at most 50 characters")
    elif tid in RESERVED_IDS:
        err(f"id '{tid}' is reserved for Nota")
    elif path.stem != tid:
        err(f"file name must be '{tid}.json'")

    name = t.get("name")
    if not isinstance(name, str) or not name.strip() or len(name) > MAX_NAME:
        err(f"name must be 1–{MAX_NAME} characters")

    if t.get("kind") not in ("dark", "light"):
        err("kind must be 'dark' or 'light'")

    unknown = set(t) - TOP_LEVEL
    if unknown:
        err(f"unknown field(s) {sorted(unknown)}")

    colors = t.get("colors")
    if not isinstance(colors, dict):
        err("colors must be an object")
    else:
        known = set(tokens)
        for key, value in colors.items():
            if key not in known:
                err(f"colors.{key} is not a Nota colour token")
            elif not isinstance(value, str) or not HEX_RE.match(value):
                err(f"colors.{key} must be #RRGGBB or #AARRGGBB")
            elif len(value) == 9 and value[1:3].upper() != "FF" and key not in ALPHA_TOKENS:
                err(f"colors.{key} must be opaque")
        for key in tokens:
            if key not in colors:
                err(f"colors.{key} is missing")

    if ("font" in t or "radius" in t) and version == 1:
        err("font and radius need formatVersion 2 or later")
    font = t.get("font")
    if font is not None:
        if not isinstance(font, dict):
            err("font must be an object")
        else:
            for key in set(font) - {"family", "values"}:
                err(f"unknown field font.{key}")
            if "values" in font and version < 3:
                err("font.values needs formatVersion 3")
            for key in ("family", "values"):
                if key in font and (not isinstance(font[key], str) or not font[key].strip()
                                    or len(font[key].strip()) > MAX_FAMILY):
                    err(f"font.{key} must be 1–{MAX_FAMILY} characters")
            if "family" not in font and "values" not in font:
                err("font needs a family or values typeface")
    radius = t.get("radius")
    if radius is not None:
        if not isinstance(radius, dict):
            err("radius must be an object")
        else:
            for key in set(radius) - {"scale", "steps"}:
                err(f"unknown field radius.{key}")
            if "scale" in radius and not (is_number(radius["scale"]) and MIN_ROUNDNESS <= radius["scale"] <= MAX_ROUNDNESS):
                err(f"radius.scale must be a number from {MIN_ROUNDNESS} to {MAX_ROUNDNESS}")
            steps = radius.get("steps", {})
            if not isinstance(steps, dict):
                err("radius.steps must be an object")
            else:
                for key, value in steps.items():
                    if key not in RADIUS_STEPS:
                        err(f"radius.steps.{key} is not one of {sorted(RADIUS_STEPS)}")
                    elif not (is_number(value) and MIN_STEP <= value <= MAX_STEP):
                        err(f"radius.steps.{key} must be a number from {MIN_STEP} to {MAX_STEP}")

    return errs, (t if not errs else None)


def load(ids: list[str] | None = None) -> tuple[list[str], list[dict]]:
    tokens = catalogue()
    errs: list[str] = []
    themes: list[dict] = []
    for path in theme_files(ids):
        e, theme = validate_theme(path, tokens)
        errs += e
        if theme is not None:
            themes.append(theme)
    return errs, themes


def cmd_validate(args) -> int:
    errs, themes = load(args.ids)
    for e in errs:
        print("error:", e)
    print(f"{len(theme_files(args.ids))} theme(s), {len(errs)} error(s)")
    return 1 if errs else 0


def cmd_build(args) -> int:
    errs, themes = load()
    if errs:
        for e in errs:
            print("error:", e)
        return 1
    themes.sort(key=lambda t: (t["name"].lower(), t["id"]))
    index = {
        "schema": SCHEMA_VERSION,
        "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "themes": [{"id": t["id"], "name": t["name"], "kind": t["kind"], "theme": t} for t in themes],
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "index.html").write_text(_html(themes), encoding="utf-8")
    print(f"wrote {out / 'index.json'} ({len(themes)} themes)")
    return 0


def _html(themes: list[dict]) -> str:
    from html import escape

    def swatch(t: dict) -> str:
        c = t["colors"]
        return "".join(f"<span style='background:{escape(c[k][:7])}'></span>"
                       for k in ("BgApp", "Panel", "SurfaceCard", "Accent") if k in c)

    rows = "\n".join(
        f"<tr><td>{escape(t['name'])}</td><td><code>{escape(t['id'])}</code></td><td>{escape(t['kind'])}</td>"
        f"<td class=s>{swatch(t)}</td></tr>"
        for t in themes)
    return ("<!doctype html><meta charset=utf-8><title>Nota theme registry</title>"
            "<style>body{font:14px system-ui;margin:2em}td,th{padding:4px 10px;text-align:left}"
            ".s span{display:inline-block;width:18px;height:18px;border:1px solid #8884}</style>"
            "<h1>Nota theme registry</h1><p>Community colour themes installable from Nota "
            "(Settings ▸ Downloads ▸ Themes). Machine-readable: <a href='index.json'>index.json</a>.</p>"
            f"<table><tr><th>Theme</th><th>Id</th><th>Kind</th><th>Colours</th></tr>{rows}</table>\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("ids", nargs="*")
    v.set_defaults(fn=cmd_validate)
    b = sub.add_parser("build")
    b.add_argument("--out", default=str(ROOT / "dist"))
    b.set_defaults(fn=cmd_build)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
