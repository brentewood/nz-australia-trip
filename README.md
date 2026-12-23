# Wood family trip: New Zealand & Australia

Travel journal for Brent, Teresa, Dylan, and Sophia Wood, 22 December 2026 to 26 January 2027.

The public site is static HTML generated from the `journal/` folder. GitHub Pages should serve the **repository root** (`/` on the `main` branch). `index.html` lives at the root, and `.nojekyll` is included so Pages does not try to run Jekyll.

Live URL: https://brentewood.github.io/nz-australia-trip/

## Add a new day

1. Create the day folder. Either copy an existing day, or run:

   ```bash
   python3 scripts/new_day.py 2026-12-25
   ```

2. Put web photos (JPEG) in `journal/2026-12-25/photos/`. Optional map snapshots go in `journal/2026-12-25/maps/`.

3. Edit `journal/2026-12-25/entries.json`. Keep the same shape as the earlier days:
   - `date` and `day_title`
   - `entries[]` with `timestamp_local`, `timezone`, `location_name`, optional `latitude` / `longitude`, `note`, `photos`, and optional `map_snapshot`

   Photo objects should point at the JPEG, for example:

   ```json
   {
     "jpeg": "photos/01-example.jpg",
     "caption": "A short caption"
   }
   ```

4. Rebuild the site:

   ```bash
   python3 -m pip install -r requirements.txt
   python3 scripts/build.py
   ```

   The build reads every `journal/YYYY-MM-DD/` folder, writes optimized images under `media/`, regenerates `index.html` and `days/YYYY-MM-DD.html`, and refreshes the route map data in `data/public.json`.

5. Commit the new journal folder **and** the regenerated site files, then push to `main`.

## What the build does

- Resizes photos to a maximum of 1800px on the long edge and writes smaller gallery thumbnails.
- Converts map snapshots to compressed JPEGs.
- Strips EXIF and other metadata, including GPS, from published images and from the journal source copies in this repo.
- Skips raw camera files. Do not add `.dng` files or large original PNGs.
- Checks the generated pages for private booking details.

## Privacy

This site is public. Do not put booking confirmation codes, reservation numbers, ticket numbers, phone numbers, seat numbers, email addresses, travel-advisor contact details, or the family's home address in journal notes, captions, or photos.

`itinerary.md` is private planning material. It is gitignored and must stay out of the published site.

## Local preview

From the repository root:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000/. Relative paths are used throughout, so the same files also work under the `/nz-australia-trip/` GitHub Pages subpath.
