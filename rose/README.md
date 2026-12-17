# أحبك — a rose made of "I love you"

<p align="center">
  <img src="preview/poster.jpg" alt="A 3D red rose whose petals are covered with the Arabic word أحبك, above its own source code" width="360">
</p>

A 3D rose that grows, opens and turns, and every petal is written with one word: أحبك, "I love you" in Arabic. Under it, the code that draws it scrolls by. One Python file, no 3D engine.

## How it works

- **The petals** come from a well-known parametric rose formula. It's one single surface: a spiral cut into petals with `mod()`, then curled at the edges. A `bloom` value opens it over time.
- **The word** is drawn once with the Cairo font, then mapped onto the surface as a repeating texture, laid out like bricks so it keeps the same size everywhere on the petals.
- **The renderer** is a small triangle rasterizer written from scratch and compiled with Numba: a z-buffer for depth, simple lighting with a highlight, and the text un-mirrored on the back of the petals so it always reads the right way.
- **The code panel** is the script reading its own file and highlighting itself with Pygments.

FFmpeg glues the frames into a 16 s, 1080×1920 video.

## Run it

You need Python 3 and FFmpeg.

```bash
brew install ffmpeg            # macOS
pip install -r requirements.txt
python rose.py                 # renders rose.mp4
```

- `python rose.py 3 9` renders stills instead (`still_3.png`, `still_9.png`), at 3 s and 9 s.
- Change `WORD` at the top of `rose.py` to grow a rose out of another word.
- On macOS, if the Arabic letters come out disconnected or backwards, run `brew install fribidi` (Pillow needs it to shape Arabic text).

## Credits

Fonts: [Cairo](https://github.com/Gue3bara/Cairo) and [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), under the SIL Open Font License 1.1 (see [fonts/OFL.txt](fonts/OFL.txt)).
