# Nota theme registry

Community colour themes for [Nota](https://github.com/nota-daw/nota). Each theme is one Nota theme
file in [`themes/`](themes). CI checks every file and turns them into a single `index.json`,
published on GitHub Pages:

    https://nota-daw.github.io/nota-themes-registry/index.json

Nota downloads only this file. **Settings ▸ Downloads ▸ Themes** shows each theme as a preview
card; **Install** saves it into the user's themes folder, and it appears in **Appearance**.

## Submit a theme

**From Nota.** Connect GitHub in **Settings ▸ Connections**, then right-click your theme's card in
**Appearance** ▸ **Submit to theme registry…**. Nota forks this repository into your account, adds
your theme on a branch and opens a pull request. You don't need write access here.

**By hand.** Fork, add `themes/<id>.json` (the file Nota wrote into your themes folder) and open a
pull request.

A maintainer reviews the theme and merges it; the next publish puts it in `index.json`.

## What gets in

- **A valid Nota theme file** — `python3 scripts/registry.py validate` passes. It checks the rules
  of the released Nota: `formatVersion` 1–3, every colour token the released Nota defines (no
  more, no fewer), `#RRGGBB` colours (translucency only where Nota allows it), the optional `font`
  and `radius` of formats 2 and 3, and a file under 256 KB.
- **The file name is the id.** `themes/midnight-oil.json` holds `"id": "midnight-oil"`. Ids are
  lowercase letters and digits in dash-separated groups. The built-in ids (`studio-dark`,
  `studio-light`, `ember-graphite`, `ember-paper`) and `system` are taken.
- **One theme per id.** A published id is never replaced by a different theme; send changes to
  your own theme as a pull request that edits its file.
- **Readable.** Text must stay legible on its surfaces. Nota shows readability warnings on the
  card; a maintainer may ask you to fix them.
- **Your own work, shared freely.** By submitting you agree that the theme is published under
  [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/), so anyone can wear and adapt it.

## When Nota adds a colour

A new Nota release can add colour tokens. The weekly job validates every theme against the
released catalogue; a theme that misses a new token fails until its file gets the new colour.
Nota itself skips such a theme in Downloads until it is fixed.

## Tools

    python3 scripts/registry.py validate [ID ...]
    python3 scripts/registry.py build --out dist

The catalogue is read from Studio Dark on the nota repo's `main` branch. To check against a local
build, set `NOTA_THEME_CATALOGUE` to a theme file path, for example
`../nota/src/managed/Nota.App/Theme/Themes/studio-dark.json`.

## index.json

```jsonc
{
  "schema": 1,
  "generated": "2026-12-04T12:00:00Z",
  "themes": [
    { "id": "midnight-oil", "name": "Midnight Oil", "kind": "dark", "theme": { /* the theme file */ } }
  ]
}
```
