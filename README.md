# Wood family trip: New Zealand & Australia

Travel log for Brent, Teresa, Dylan, and Sophia Wood, 22 December 2026 to 26 January 2027.

The public site is a static travel log regenerated from the family journal. GitHub Pages serves the **repository root** (`/` on the `main` branch). `index.html` lives at the root, and `.nojekyll` is included so Pages does not try to run Jekyll.

Live URL: https://brentewood.github.io/nz-australia-trip/

## Published files

- `index.html` — the full travel log: hero, route map, day-by-day notes, photos, map snapshots, and “About this place” notes
- `assets/style.css` — New Zealand-themed layout and typography
- `assets/site.js` — photo lightbox and day navigation
- `assets/favicon.svg` — site icon
- `assets/fonts/` — Fraunces and Source Sans 3 webfonts
- `assets/img/hero.jpg` — homepage hero image
- `assets/img/YYYY-MM-DD/` — optimized photos, thumbnails, and map snapshots for each logged day
- `.nojekyll` — tells GitHub Pages to serve the files as-is
- `README.md` — this file

Journal source photos, raw `.dng` files, and the private `itinerary.md` planning document are not part of the published site.

## Updating the log

The site is regenerated from the journal as new days are added:

1. Add the new day’s journal entries, photos, and optional map snapshots.
2. Regenerate the static site from that journal, including optimized images with metadata stripped.
3. Replace the published files in this repository (`index.html` and `assets/`) with the newly generated site.
4. Commit and push to `main`.

Keep booking confirmation codes, reservation numbers, ticket numbers, phone numbers, seat numbers, email addresses, travel-advisor contact details, and the family’s home address out of the public pages.

## Local preview

From the repository root:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000/. Paths are relative, so the same files also work under the `/nz-australia-trip/` GitHub Pages subpath.

Pages rebuild requested 24 December 2026.
