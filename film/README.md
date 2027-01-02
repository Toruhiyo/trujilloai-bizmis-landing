# ad-1 film: production pipeline

The Bizmis promo film (ad-1) is rendered from a web page: `public/promo/` holds the film engine and every
picture/voice asset; the scripts below export it frame by frame, mix it, and publish it. The landing only
streams the result (HLS on the product CDN, `src/lib/film.ts`).

## Where things live

| What | Where | In git |
|---|---|---|
| Film engine + markup + assets (voices, store clips, products) | `public/promo/` | yes |
| Export, recorders, voice, HLS scripts + beat sheets | `film/scripts/` | yes |
| Mixer / master (`master.py` → `mix2.py`, `voice_from_markers.py`), SFX generator, score builder | `film/audio/` | yes |
| DaVinci Resolve push / markers / timeline utilities | `film/resolve/` | yes |
| Demo-store pages + their recorder (the 23 stores of the reel) | `film/demo-stores/` | yes |
| SFX library, music (score + takes), mix outputs | `~/Projects/Bizmis/film-production/ad-1/audio/` (`FILM_AUDIO_MEDIA`) | no |
| Demo-store generated hero/grid images (`build24.mjs` input) | `~/Projects/Bizmis/film-production/ad-1/demo-stores-gen/` (`DEMO_STORES_GEN`) | no |
| Latest picture master, HLS ladder, raw live takes, voice takes | `~/Projects/Bizmis/film-production/ad-1/{masters,hls,takes}/` | no |
| Resolve working media + project backups | `~/Movies/ad-1-resolve/` | no |
| Finals (4K master, YouTube package) | `~/Projects/Bizmis/videos/ad-1/` | no |
| Python envs | `~/Projects/tools/ad1-audio-venv` (mixer), `~/Projects/tools/davinci-resolve-mcp/venv` (Resolve) | no |

## Rules (from the operator, non-negotiable)

- Music is fitted to the picture, never the reverse. A change must not move picture timing by a frame unless
  asked: after every export, diff `markers.json` (scene markers + voice cues) against the previous cut.
- Every voice is ElevenLabs `eleven_v4`; voices are never time-stretched. Every SFX is ElevenLabs-generated.
- Every version goes into Resolve as a new timeline.
- Effects and looks are iterated with short probe clips and approved BEFORE any full export.
- `take.at(phrase)` is case-sensitive and resolves at once when the phrase is missing (a re-voice that changes
  case moves its beat).

## ElevenLabs credits

Every script here that calls ElevenLabs (`record-store-usecases`, `capture-clerk-voice`, `generate-film-voice`, `revoice-agent`,
`audio/el_sfx.py`, `scripts/generate-replay-audio`) goes through `film/scripts/el-guard.mjs` / `el_guard.py`: nothing
paid starts when the billing period's usage is above 400,000 credits, and a run stops at 5,000 credits. Overrides on
purpose only: `EL_CREDIT_CAP` / `EL_PERIOD_CEILING` with `EL_I_KNOW=1`. Live recordings refuse to start without the
film tester token, so the backend marks their sessions `is_test`, `test_by=film`. Mint it once (90 days, never print
it): `cd ~/Projects/TrujilloAI/trujilloai-landing-backend && ./.venv/bin/python3.13 -m scripts.bizmis.mint_test_session_token --who film --days 90 --out ~/Projects/Bizmis/film-production/.test-token`.

## Iterating

Work in a short-lived worktree off `origin/main` (the main checkout is shared):

```
git worktree add ../film-work -b film-vNN origin/main
cd ../film-work && ln -s ../trujilloai-bizmis-landing/node_modules node_modules
node film/scripts/vite-export-server.mjs 8150        # serves the film (no HMR); run from the worktree root
```

The film: `http://127.0.0.1:8150/?marketing=ad-1&cta=ea` (add `&export=1&nocover=1&widget=local` for the export
clock). Probe a moment export-faithfully by seeking AND settling every frame from 0 (skipping settles drifts the
clock); a short probe clip is how an effect gets approved.

- **Narrator / clerk lines:** `public/promo/voice/film-lines.json` + `node film/scripts/generate-film-voice.mjs --only <id>`.
  A replacement line must fit its old duration (`durationMs` in its json drives the timeline).
- **SFX:** `film/audio/el_sfx.py <out dir> <table.json>`, then map the id in `film/audio/mix2.py` (SFX table).
- **Demo-store loops (tunnel + run):** serve the pages, then record:
  `cd film/demo-stores && python3 -m http.server 8766` and `node film/demo-stores/_tools/record36.mjs <slug,..|all>`
  (`--stills` for quick checks; `REEL_CUT=v37` writes a new reel folder). Widget highlight beats live in
  `film/demo-stores/_plan/flair36.json` (tunnel beats peak at each card's own exposure maximum). Rebuild pages with
  `_tools/build24.mjs` (needs `DEMO_STORES_GEN`).
- **Live hero takes (real Shopify dev stores, PROD widget):** beats in `film/scripts/store-reel-v36.json`
  (`flair` draws the native highlight in the page); run with
  `PROMO_USECASES=film/scripts/store-reel-v36.json PROMO_OUT_DIR=<takes dir> PROMO_STORE_SLUG=<slug> node film/scripts/record-store-usecases.mjs`,
  then cut the take into the hero's exact window and keep the hero's original voice track.

- **The film's widget** (`public/promo/widget-local/`): a build of trujilloai-bizmis-widget `origin/main` (6b5ced9,
  2027-01-01) with `film/widget-local.patch` on it: the avatar never drops its resolution when it measures a slow
  machine, which an export always is, and a live call does not change the composer ("Talk, or type a message"), as in v38. To refresh: worktree off the widget's main, `git apply` the patch, `npm ci`,
  `npx vite build`, copy `dist/avatar-widget.js`, `avatar-widget-style.css` and `assets/models/avatar-animations.glb`.
- **The hoodie** (source: `film/avatars/hoodie/`): the 2.0 garment with a hood that shows from the front. On the CDN since
  2027-01-02, same file (sha1 8fdad064), so the film takes it from there. Made by `make.sh`: `build.py` lays the hood as one
  strip of cloth (seam, hem, one tip over the other) and sinks the old collar, `pack.py` joins it with weights and shade;
  `zoom.sh` shows it close. After a change, publish it from the avatars repo and re-record who wears it.
- **Gen 2.0 store clips** (2027-01), all without ElevenLabs credits:
  - the demo stores: `_shared/gen2.js` dresses each clerk and `_shared/widget` links to the film's widget. Serve
    `film/demo-stores` on :8766, then `node film/demo-stores/_tools/record36.mjs all` writes `reel/gen2` (Copperleaf with
    `REEL_NO_FLAIR=1`, as v38 played it);
  - the four talking stores (`reel/gen2h`): v36's takes, same picture, voice and timing, with only the clerk replaced.
    `composite-hero-clerks.py plan <work>`, `record-hero-clerks.mjs <hero> --out <work>/<hero>` (the store's own widget on
    a virtual clock, no conversation), `composite-hero-clerks.py compose <work> <hero>`, then encode with the old sound;
  - the quiet stores: `store-reel-gen2.json` with `PROMO_KIND=ambient`. BuildRight Home's theme no longer loads Bizmis, so
    its beat mounts the widget itself (`mount`); Viniteca needs `?storehero`;
  - the sea of cards' stills: `PROMO_STILLS_ONLY=1 PROMO_CLIP_TONE=pitch PROMO_STILL_QUALITY=86 PROMO_STILL_SCALE_DESKTOP=2
    PROMO_STILL_SCALE_TABLET=2 PROMO_STILL_SCALE_PHONE=3 PROMO_CLIPS_OUT=<dir> node film/scripts/record-promo-clips.mjs`.
  `EXPORT_REQUESTS=<file>` on an export lists every clip it loads: nothing from `reel/v*` should be on screen.
- **The rewind** (`public/promo/rewind/pain-rewind-clean.mp4`) shows the clerk in its first 6 frames. To change only those:
  export the end of the reveal (`--part full --resolution 1920x1080 --frames 1170-1300`, frames kept), then
  `render-vhs-rewind.py <frames> 30 <out> --clean --from 58.3 --to 1.2 --jump 54.8:40.8 --jump-at 0.0735 --scrub 1.3
  --size 1920x1080 --tail <frames> --tail-anchor 58.3:129 --tail-from 54.8 --patch <v24's clip, from git: e7588497>`.
- **Sample clips that match the full film** (1080p): `EXPORT_GPU_RASTER=1 EXPORT_SETTLE_SKIPPED=1 ... --frames a-b`. The first
  paints as the 4K master does (without it the zoomed clerk's card loses tiles in some frames), the second keeps the full film's
  clock (without it a range runs late). Then `film/scripts/check-torn-frames.py` on the clip and on the last released cut.
- **The reveal's cast** (`public/promo/reveal-cast/`): `film/scripts/capture-reveal-gestures.sh`, then `reveal-gestures-matte.py` (every film frame of each gesture). Styles for the clerk: `probe-reveal-looks.py`, `?revealAvatar=`, `?revealLook=<json>`.

## Releasing a cut (vNN)

```
# 1. preview export (1080p), then the 4K master (same command, --resolution 3840x2160)
EXPORT_HOLE_SKIP=700-950 EXPORT_TIMEOUT_MS=400000 node film/scripts/export-ad-1.mjs --cta ea --part full \
  --resolution 1920x1080 --codec h264 --stream --widget local --url http://127.0.0.1:8150/ --out <dir>
# 2. diff <dir>/markers.json against the previous cut (markers + voice cues must match unless intended)
# 3. voice track + mix + master (-14 LUFS) -> ~/Movies/ad-1-resolve/<tag>/
VOICE_PUBLIC=<worktree>/public ~/Projects/tools/ad1-audio-venv/bin/python film/audio/voice_from_markers.py <dir>
STORE_CLAPS=1 PAIN_TAIL_FADE=0.1 EXPORT_DIR=<dir> SCORE=music/suno/v30/v31-final-score.wav CLIMAX=none \
  ~/Projects/tools/ad1-audio-venv/bin/python film/audio/master.py <tag>
# 4. Resolve (backs the project up first)
~/Projects/tools/davinci-resolve-mcp/venv/bin/python film/resolve/resolve_push.py ~/Movies/ad-1-resolve/<tag>/manifest.json
# 5. HLS ladder -> product CDN (refuses to overwrite a published cut)
zsh film/scripts/encode-film-hls.sh ~/Movies/ad-1-resolve/<tag>/ad-1-<tag>.mp4 <hls dir>
zsh film/scripts/publish-film-hls.sh <hls dir> ad-1 vNN
# 6. point src/lib/film.ts at https://cdn.bizmis.ai/media/film/ad-1/vNN/master.m3u8, build, push main,
#    wait for Vercel, play it on www.bizmis.ai and check every request is media/film/ad-1/vNN/
# 7. only then: aws s3 rm --recursive s3://trujilloai-bizmis-prod-default-storage/media/film/ad-1/<old>/
# 8. YouTube package + finals -> ~/Projects/Bizmis/videos/ad-1/ (4K mp4, thumbnail, .en.srt, youtube.txt)
```
