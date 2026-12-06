# tooling · الأدوات

Renderer for Mr. Abouelnaga's shortcut reels: one config in, one 1080x1920 mp4 out.

## Run

```bash
# needs python3, Pillow, numpy, ffmpeg, and the Noto Arabic + DejaVu fonts
python3 tooling/render.py \
  --config tooling/templates/shortcut-series/r3.json \
  --out out/r3.mp4
```

Output: `out/r3.mp4` (silent picture) and `out/r3_final.mp4` (picture + mixed audio, loudness-normalised to -14 LUFS).

Useful flags: `--preview DIR --times 6,13,19` writes PNG stills at those seconds, `--crf`, `--preset`.

## Layout

```
engine.py                  drawing + motion primitives (bidi text, keycaps, keyboard,
                           pills, check badge, capture frames)
render.py                  scene list, timing from the narration, audio build, ffmpeg mux
templates/shortcut-series/ spec.md + r1.json r2.json r3.json (one per reel)
assets/                    logo.png, intro.wav, captures/<shortcut>/before.png + after.png
```

Config paths are relative to this `tooling/` folder.

## Assets

`assets/` is committed, so a fresh clone renders with no local files:

- `assets/logo.png` - the shield logo on a white background
- `assets/intro.wav` - the brand intro line, ~4.9s, ending on «تعالى»
- `assets/captures/<shortcut>/before.png` and `after.png` - the two Calc screenshots

## Per-reel config

| field | meaning |
|---|---|
| `narr` | narration wav (one continuous take; lines split at the real pauses) |
| `nlines` | the spoken lines, in order - they drive card timing |
| `keys` | the shortcut, one keycap per entry |
| `hl` | which keyboard keys light up |
| `crop4`, `crop5` | before/after screen capture: `[path, left, top, right, bottom]` |
| `cards` | the on-screen copy per card (1 hook, 2 what it does, 3 press, 4 example, 5 result, 6 try it, 7 end card) |

Captions are written per reel and posted with it; the shape is in `spec.md`.
