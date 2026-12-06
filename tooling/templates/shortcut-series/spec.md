# Shortcut-series template · FINAL (approved 6 Dec 2026)

This is Mr. Abouelnaga's approved final version of the template: "احفظ بقى القالب ده النهائي، في كل حاجة". Every shortcut reel and every story in this series is built from exactly this - same intro, same close, same explanation style, same tooling.

## Frame
- 1080 x 1920, 30 fps, H.264 CRF 20, yuv420p, AAC 192k.
- White field. Navy bar 13px + orange rule 9px across the top.
- Logo top-left, 214px wide, 44/54 inset.
- Handle `mr.aboennaga.im`, 28px grey, centred at y=1750.
- Content sits between y=300 and y=1660; nothing important above y=300 or below y=1660.

## Palette
navy `#0E4963`, orange `#F58B20`, ink `#1C2E38`, red `#C0392B` (problem), green `#1E8449` (result), grey `#9AA6AE`.

## Type
Noto Kufi Arabic Bold for headings, Noto Sans Arabic Bold for body, DejaVu Sans Bold for Latin (keycaps, shortcut names). Headings 74-80px, body 46-52px, labels 44-52px. Never smaller than 34px on screen.

## Structure — 7 cards
1. **Hook** — label `اختصار كيبورد`, the shortcut as keycaps, one-line promise, a dim keyboard.
2. **What it does** — heading, ONE bullet line (never two: a second bullet crowds the block and collides with the first when it wraps), keyboard with the keys lit.
3. **Press** — `اضغط`, keycaps that physically press, keyboard press, the instruction line.
4. **Example** — `مثال`, the problem in red, the before capture with a `قبل` chip.
5. **Result** — `النتيجة`, the payoff in green, the capture cross-wipes from before to after, a white flash, a green check badge pops. This is the beat that earns the save.
6. **Try it** — `جرّبها`, one line of where to use it, keycaps, then the save pill `احفظ الفيديو` (bookmark icon) landing at 0.5s.
7. **End card** — logo, name, tagline `المعلومة في جيبك`, orange underline sweep. The spoken close is the question the viewer answers; the save pill `احفظ الفيديو` has already landed on card 6.

## Card copy rules (approved)
- One bullet per card. Two bullets collide when either one wraps.
- Write `لآخر` with the madda (U+0622), never `لأخر`.
- Never claim a selection skips empty cells. A selection runs from the active cell to the last used cell and includes the blank cells inside it.
- The on-screen copy says the same thing as the narration, word for word where it fits.
- The brand intro plays complete before card 1: the hook word at the end of the intro is never trimmed.

## Timing
- Timing comes from the narration, not from fixed card lengths: the spoken lines are split at the real pauses (RMS envelope, -40 dBFS, 0.18s minimum), and card N starts when line N starts.
- Pauses longer than 0.42s are capped at 0.24s (tighter pacing, same voice).
- Brand intro: 4.3s (logo fill, hold, shrink into the header). The intro audio's dead tail is trimmed and faded.
- Tail after the last word: 0.7s.
- Target length 24-26s.

## Motion
- Entrances 0.30-0.45s ease-out, 18-26px rise, staggered 0.08-0.10s per element.
- Keycaps pop with a back-ease (0.65 → 1.0 scale).
- The press card gets a ring pulse and a 4-frame white flash.
- The result capture gets a 2.5% punch-in after the wipe.
- Nothing sits still for more than ~1.2s.

## Audio
- Intro cleaned: highpass 85, lowpass 13k, afftdn nr=9, +2dB at 3.2k, limiter.
- Bed: low noise floor, whoosh on every card change, click on the key press, riser into the result, settle on the result.
- Final mix loudnorm I=-14, TP=-1.5, LRA=11.

## Caption shape
`<shortcut in one line>: <what it does> — احفظ الفيديو، وقولي: <one short Egyptian-Arabic question>`

The question is about the viewer's own work (how many sheets, keyboard vs mouse, cell by cell or the whole sheet), never about the account.
