# reels
Motion and editing pipeline for Mr. Abouelnaga reels | خط إنتاج الموشن والمونتاج لريلز مستر أبو النجا

## الفهرس · Index

| Path | What it is · إيه ده | Used for · بيتسخدم في إيه |
|---|---|---|
| `01-source-photos/` | الصور الأصلية قبل التحريك | raw material before any motion |
| `02-clips/` | المقاطع المولّدة | motion clips after animation |
| `03-captions/` | النصوص والعناوين على الشاشة | on-screen text and caption copy |
| `04-exports/` | النسخ النهائية الجاهزة للنشر | the mp4s that actually get posted |
| `excel-work-videos/` | فيديوهات الشغل المنشورة | published lessons and reels, grouped by series |
| `tooling/` | الأدوات والقالب | the renderer, the template spec and the per-reel configs |
| `TASKS.md` | الناقص | what is still open, one line each |

Inside `excel-work-videos/`: `lessons/` (Excel Ep1-5 + Power Query), `formula-reels/`, `interview-reels/`, `ir-log-course/`, `document-control/`, `workbooks/`.

## القالب الحالي · The active template

Shortcut series, 1080x1920, 24-26s, one Excel keyboard shortcut per reel.

- spec: `tooling/templates/shortcut-series/spec.md`
- configs: `tooling/templates/shortcut-series/r1.json`, `r2.json`, `r3.json`
- code: `tooling/render.py` (entry), `tooling/engine.py` (drawing + motion)

## إزاي نعمل ريل جديد · How a new reel is made

1. Copy a config: `cp tooling/templates/shortcut-series/r3.json tooling/templates/shortcut-series/r4.json`.
2. Change `keys`, `hl`, `nlines` and `cards` in the copy. `nlines` drives the timing, so keep one line per card.
3. Drop the narration wav next to the reel's working files and point `narr` at it.
4. Take two screenshots of the sheet - before and after the shortcut - and point `crop4` / `crop5` at them with the crop box.
5. Run it:

```bash
python3 tooling/render.py --config tooling/templates/shortcut-series/r4.json --out out/r4.mp4
```

Nothing else changes between reels. The template is fixed; only the config changes.

## ملاحظات · Notes

- `tooling/assets/` holds the logo, the brand intro audio and the screen captures. They are not committed here yet - see `TASKS.md`.
- Every reel is reviewed by Mr. Abouelnaga before it is posted. Nothing is published automatically.
