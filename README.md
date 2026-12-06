# reels
Motion and editing pipeline for Mr. Abouelnaga reels | خط إنتاج الموشن والمونتاج لريلز مستر أبو النجا

## عن المستودع · About

عربي: المستودع فيه حاجتين: أرشيف فيديوهات الإكسيل اللي اتنشرت (103 فيديو + 2 وركبوك تدريب) في `excel-work-videos/`، وأدوات خط الإنتاج اللي بتعمل الريلز (سكربتات الرندر والتيمبليت) في `tooling/`. ومجلدات مراحل الشغل (`01-source-photos` لحد `04-exports`) موجودة وفاضية لحد ما الشغل الجديد يتحفظ فيها.

English: Two things live here: the archive of the published Excel videos (103 videos + 2 training workbooks) in `excel-work-videos/`, and the pipeline tooling that renders the reels (renderer scripts + the shortcut-series template) in `tooling/`. The working-stage folders (`01-source-photos` through `04-exports`) are in place and empty until new work is saved into them.

## شجرة المجلدات · Folder tree

```
.
├── excel-work-videos/          105 files, 390.9 MB   video archive + workbooks
│   ├── lessons/                6 mp4, 80.9 MB        long lessons
│   ├── ir-log-course/          6 mp4, 68.2 MB        IR Log course
│   ├── interview-reels/        19 mp4, 34.9 MB       interview reels
│   ├── formula-reels/          65 mp4, 126.3 MB      formula reels
│   ├── document-control/       7 mp4, 80.0 MB        document-control explainers
│   └── workbooks/              2 xlsx, 0.5 MB        training workbooks
├── tooling/                    5 files, 36.5 KB      pipeline scripts + template
│   ├── render.py                                     scenes, timing, audio, ffmpeg mux
│   ├── engine.py                                     drawing and motion primitives
│   ├── 1-README.md                                   how to run the renderer
│   ├── README.md                                     older note, superseded by 1-README.md
│   └── templates/shortcut-series/spec.md             the locked shortcut-series template
├── 01-source-photos/           empty, README only
├── 02-clips/                   empty, README only
├── 03-captions/                empty, README only
└── 04-exports/                 empty, README only
```

## excel-work-videos · أرشيف الفيديوهات

| Folder | Files | Size | Contents |
|---|---|---|---|
| `lessons/` | 6 mp4 | 80.9 MB | `Excel_Lesson_Ep1_v3` … `Ep5` + `PowerQuery_Lesson` — الدروس الطويلة |
| `ir-log-course/` | 6 mp4 | 68.2 MB | `IR_Log_Course_Part1` … `Part6` (What Is IR Log → Request Lifecycle) |
| `interview-reels/` | 19 mp4 | 34.9 MB | `Excel_Interview_Reel_01_of_19` … `19_of_19` |
| `formula-reels/` | 65 mp4 | 126.3 MB | 43 numbered `Excel-reel-NN-FUNCTION` cuts (the 01–49 series), 10 from the Dec 2 batch (`Excel_Reel_Dec02_01` … `10`), 12 named v1/v2 cuts (`R06`–`R12`, XLOOKUP, INDIRECT, MAXIFS, TEXTJOIN_FILTER, NETWORKDAYS_WORKDAY) |
| `document-control/` | 7 mp4 | 80.0 MB | Transmittal vs Submittal, Concept → IFC, and the maps explainer (final 2 parts + 3 source parts) |
| `workbooks/` | 2 xlsx | 0.5 MB | `IR_Log_Training_Workbook.xlsx`, `IR_PowerQuery_Demo_Workbook.xlsx` |

## tooling · خط الإنتاج

The renderer turns one JSON config into one 1080x1920 mp4:

```bash
python3 tooling/render.py \
  --config tooling/templates/shortcut-series/r3.json \
  --out out/r3.mp4
```

Flags, dependencies and the per-reel config fields are in [`tooling/1-README.md`](tooling/1-README.md). The frame, palette, type, 7-card structure, timing, motion and audio rules for the shortcut series are locked in [`tooling/templates/shortcut-series/spec.md`](tooling/templates/shortcut-series/spec.md).

`tooling/README.md` still says nothing has been added yet; that note is out of date, `1-README.md` is the real one.

## مراحل الشغل · Working stages

| Folder | عربي | English |
|---|---|---|
| `01-source-photos/` | الصور الأصلية قبل التحريك | Original photos before motion |
| `02-clips/` | المقاطع المولّدة | Generated motion clips |
| `03-captions/` | النصوص والعناوين على الشاشة | Captions and on-screen text |
| `04-exports/` | النسخ النهائية الجاهزة للنشر | Final exports ready to publish |

## الناقص · Known gaps

Tracked as issues:

- [#1](https://github.com/mr-aboennaga/reels/issues/1) — 49-series: episodes 04, 22, 24, 33, 38, 41 missing from `formula-reels/`
- [#2](https://github.com/mr-aboennaga/reels/issues/2) — first FILTER short (overdue documents from the log) missing
- [#3](https://github.com/mr-aboennaga/reels/issues/3) — charts explainer (6-minute cut) missing
- [#4](https://github.com/mr-aboennaga/reels/issues/4) — maps explainer: the ~2-minute cut missing
- [#5](https://github.com/mr-aboennaga/reels/issues/5) — maps explainer stored twice in `document-control/` (final render + source parts, 47.2 MB)
