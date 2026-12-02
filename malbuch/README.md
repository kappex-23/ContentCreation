# Fußball-Malbuch (KDP)

Generator for the coloring book "Mein großes Fußball-Malbuch". All motifs are drawn with code (reportlab).

```
pip install reportlab numpy
python3 build.py interior.pdf          # 66 pages, 8.5x11 in, no bleed
python3 cover.py cover.pdf 66          # full cover incl. spine for 66 pages
```

Set `AUTHOR` and `IMPRESSUM` at the top of `build.py` before publishing.
