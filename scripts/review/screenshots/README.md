# Review page screenshots

Taken with headless Chrome from a running session on the heavy-box policy "h1 seed 2" (results
`experiments/d2-heavybox/h1-heavy-finetune/results/episodes_200.json`, set `heavy200_L2`), using the deep link
`/?idx=<clip>&frame=<frame>&view=<both|follow|top>&theme=<light|dark>&w=<width>`. Phone shots use `w=390` (headless Chrome
will not open a window narrower than 500 px, so the page lays itself out at 390 px inside a wider window and the shot is
cropped to 390). Palette-reduced PNGs to stay small. The clips are test sessions under `runs/review-sessions/`.

| file | size | what it shows |
|---|---|---|
| `success_desktop.png` | 1440 x 900 | A success (both ducks push), paused at 6.4 s, mid push. Both views, push bars, timeline, both questions on screen without scrolling. |
| `failure_desktop.png` | 1440 x 900 | A failure at 13 s: duck A pushes alone, duck B is off to the side (blank B strip, "not touching"). |
| `solo_desktop.png` | 1440 x 900 | A solo push (`--mode A_idle`: duck A stands still, duck B pushes alone), at 13 s. |
| `reveal_desktop.png` | 1440 x 1180 | The same success after saving: the answers, "you agree" badges, the metric's verdicts, both push shares. |
| `failure_desktop_dark_top.png` | 1440 x 900 | The failure in the dark theme, top view only (`V`): the whole target zone, box outline and duck labels. |
| `success_phone.png`, `failure_phone.png`, `solo_phone.png` | 390 x 844 | The phone layout (one column, view toggle `V`, large tap targets) for the three clips, first screen. |
| `reveal_phone.png` | 390 x 2300 | The whole phone page after saving (video, timeline, bars, questions, reveal), cropped tall to show it all. |
