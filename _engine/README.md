# _engine

Shared code for every video from 02 onward. Each video script imports `studio.py` and keeps only what is specific to that video.

- `Glyphs`: draws the view as a grid of characters (fireworks, mint tea)
- `paint_mesh`: small 3D renderer for paper with printed code (crane)
- `text_cells`: places a word, Arabic included, on the character grid
- `glow`, `CodePanel`, `run`: glow, the scrolling code panel and the export

`run()` handles the command line for every video:
```
python fireworks.py        # → export/fireworks.mp4
python fireworks.py 4 9    # quick stills at 4 s and 9 s
```
Fonts: Cairo and JetBrains Mono, under the SIL Open Font License (`fonts/OFL.txt`).
