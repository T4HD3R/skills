# Media sources

HTML sources and render scripts for the README diagrams and the launch demo. Nothing in this folder is part of a skill package (`skills/` is what clients install).

Requires headless Chrome and ffmpeg. No npm install.

```bash
node dev/media/render_images.mjs   # assets/*.jpg
node dev/media/render_demo.mjs     # assets/demo/*
```

`render_demo.mjs` runs `dom-ruler-audit.js` on `examples/quickstart/`, `read_session.py write-relay` in a temporary git repo, and `rebase_preflight.sh` against a throwaway conflict. The frames show that output.
