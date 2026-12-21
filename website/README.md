# Website

The study site: a Vite and TypeScript page built on the tasteskill page system (MIT, copied unchanged into `public/assets/`).

- `index.html`: the page. Markers like `<!--@field-->` are filled at build time by `build/static-parts.ts` from `public/data.json`.
- `src/`: the bench (`main.ts`), types, the study's own styles (`site.css`) and the starter's data, export, preference and playback helpers.
- `build/make_source_extract.py`: cuts `build/source-extract.json` from the authors' released files (needs the private clone; already run).
- `build/project_data.py`: writes `public/data.json` from validated results only. `build/check_projection.py` compares every field back.
- `tools/check_export.py`: checks a case file exported by the bench against `data.json`.

Build and check, from this folder:

```
npm ci
SITE_URL=https://<host>/ npm run build
npm run check
python3 tools/check_export.py <exported case file>
npm run preview
```

`SITE_BASE` sets the path the host serves the site under (default `./`). The page carries `noindex` until it is published.
