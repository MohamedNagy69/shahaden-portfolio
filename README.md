# Shahaden Ali — Portfolio

Static portfolio site for Shahaden Ali, a graphic designer and 3D storyteller based in Cairo.
It has 12 case studies: brand identity, 3D animated film, key art, motion, game UI and print.

- `site/` holds the finished website. It is plain HTML, CSS and JS with no build step needed to view it.
- `data/projects.json` is the content manifest the site is generated from.
- `tools/` holds the generators (`build.py` and `inventory.py`). They read the original artwork, which is kept outside this repository.
- `docs/` holds discovery, positioning, creative direction and the QC report. See [docs/README.md](docs/README.md).

Preview locally:

    python -m http.server 8765 --directory site
