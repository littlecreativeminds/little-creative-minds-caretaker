# Seasonal theme library

This folder is the standalone theme library used by the Private Studio.

## Contents

- `manifest.json` lists the 14 supported theme IDs and their definition/artwork filenames.
- Each `<theme-id>.json` file contains the theme's name, description, palette, motif, decorative particles, unique animation name, optional secondary motion, font, and matching SVG artwork filename.
- Each `<theme-id>.svg` file is the original vector illustration used by that theme.

## Current themes

1. `valentines-day`
2. `st-patricks-day`
3. `easter`
4. `mothers-day`
5. `fathers-day`
6. `fourth-of-july`
7. `halloween`
8. `thanksgiving`
9. `christmas`
10. `new-years`
11. `spring`
12. `summer`
13. `fall`
14. `winter`

## How the library is used

- `site/studio/themes.html` loads the manifest and each individual JSON definition from the isolated Studio preview asset path.
- `site/assets/seasonal-theme.js` contains the public renderer's matching allowlisted visual treatment and animation keyframes. Keep its theme IDs, palettes, fonts, and motion names synchronized with these JSON files.
- The Studio preview workflow uploads the JSON and SVG files to `/studio-preview/assets/themes/`.
- The separately gated public theme deployment workflow uploads the JSON and SVG files to `/assets/themes/`. It requires the staging-test and migration confirmations and has not been run.

## Adding or changing a theme

1. Add a new JSON definition and matching SVG file.
2. Add the ID/file/art entry to `manifest.json`.
3. Add the corresponding allowlisted theme treatment and a unique animation keyframe to `site/assets/seasonal-theme.js`.
4. Add the ID to the expected theme ID list in `site/studio/themes.html`.
5. Update the Python tests and the public deployment allowlist.
6. Test the theme in the Studio preview at phone, tablet, and desktop sizes.

Do not rename or remove an existing theme ID without reviewing the Supabase theme-state and audit-history migrations. Built-in presets are read-only; the Studio creates separately saved private copies when a sister chooses **Customize selected theme**. Live activation remains disabled until the owner-approved staging and release checks are complete.
