# Mobile Video

This folder contains the Remotion project for the vertical mobile video version of the analysis.

## Structure

- `src/components/SceneLayout.tsx` — unified flex layout (eliminates blank space)
- `src/components/charts/` — full-screen SVG charts (Bar, Bubble, Heatmap, Curve, Map)
- `src/scenes/` — 14 scene components aligned with the PDF article
- `src/data/china-provinces.json` — simplified GeoJSON for Remotion map rendering

## Render

```bash
npm install
npm run data
bash scripts/build-voiceover.sh   # macOS Tingting TTS
npm run start                   # preview in Studio
npm run render
```

The rendered file is:

- `out/gaokao-rollness-mobile.mp4`

Voiceover is generated from `public/voiceover.txt` with macOS `say` (Tingting voice). Re-run `scripts/build-voiceover.sh` after editing the script.
