# 05 · Black hole

A black hole traced one ray of light at a time. Light bends around it, so the glowing gas disk behind it shows up as an arc over the top, and the stars warp near the edge. The camera flies in from far away while the disk lights up, and the hook "I coded a black hole." shows for the first 3 seconds.

**Status:** ready to post

## Files
- `blackhole.c`: the whole renderer in C (shown in the video)
- `blackhole.py`: compiles and runs it frame by frame, adds the hook, glow and code panel (uses `../_engine`)
- `export/blackhole.mp4`: final, 1080×1920, 16 s, silent
- `export/blackhole-web.mp4`, `export/cover.jpg` (9 s)

## Make it again
```
pip install -r ../_engine/requirements.txt
python blackhole.py          # compiles blackhole.c, then renders (a few minutes on an M3)
python blackhole.py 5 9      # quick stills
```
On macOS it compiles with the built-in `cc`. For faster multi-core renders, `brew install libomp` is optional.

## Post
**Caption:** I coded a black hole 🕳️ Every pixel is a ray of light bent by gravity, about 300 lines of C. Code at the link in bio.
**Hashtags:** #creativecoding #blackhole #raytracing #physics #space #coding #programming #c #generativeart #interstellar
**YouTube title:** I coded a black hole from scratch 🕳️ #shorts #coding #space
**Sound:** something deep and cinematic (Interstellar-style organ or ambient).
**How it works (for comments):** for each pixel, a ray of light is stepped through space and pulled toward the black hole (a simplified Schwarzschild bending). When it crosses the disk, it picks up the glowing gas color, brighter on the side moving toward us (Doppler). Rays that fall inside the horizon stay black.
