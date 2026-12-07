# الناقص · Open tasks

One line each, with what closes it. Newest at the top.

| # | Task | Closes when |
|---|---|---|
| 1 | ✅ Done (`d7543c6`) — the binary assets are committed in `tooling/assets/`: `logo.png`, `intro.wav`, `captures/{sf10,pgdn,cshspace}/{before,after}.png` | `python3 tooling/render.py --config tooling/templates/shortcut-series/r3.json` runs from a fresh clone with no local files |
| 2 | ✅ Done — reel 4 (Ctrl+Shift+End) is built and live at https://www.instagram.com/mr_aboennaga/reel/DgmUeMdOz2Z/, config in `tooling/templates/shortcut-series/r4.json` | closed |
| 3 | Caption bank: the approved caption shape plus the variations that worked, in `03-captions/` | `03-captions/shortcut-series.md` lists the shape and the last three captions used |
| 4 | Performance log: reach, saves and shares per reel in one CSV | `04-exports/performance.csv` has every posted shortcut reel with its numbers, so template tuning is based on data |
| 5 | `tooling/check.py`: verify an export before posting (1080x1920, 24-26s, -14 LUFS, intro hook present) | running it on an mp4 prints pass/fail for each rule |
| 6 | Replace the placeholder READMEs in `01-source-photos/`, `02-clips/`, `03-captions/`, `04-exports/` with what actually goes in each | each folder says in one paragraph what belongs there and the naming rule |
| 7 | Decide the folder rule for published reels: keep them in `excel-work-videos/` or move finished ones to `04-exports/` | one rule written in the root README and applied to the files already here |
| 8 | Shortcut reels go out one a day at 07:00 Cairo, never in batches: reel 2 (Ctrl+Shift+PageDown) is live 7 Dec at https://www.instagram.com/mr_aboennaga/reel/DgopkJ0u-aw/, reel 3 (Ctrl+Shift+Space) on 8 Dec, then one new reel a day | every posted shortcut reel is live and its URL is recorded in `04-exports/shortcut-series.md` |

**Commits:** go through the GitHub web UI. The upload page prefixes filenames with a number (`1-before.png`); rename it in the editor's File name field and commit. Text files can be edited the same way. No personal access token is needed.
