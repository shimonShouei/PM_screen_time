# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Pipeline that measures how long the Israeli Prime Minister appears on screen during the annual Independence Day ceremony (טקס יום העצמאות), given a year.

## Running

```bash
python run.py <year>                # local
sbatch gpu_job.sh <year>            # SLURM, RTX 3090 partition
```

There is no test suite, linter config, or build step — this is a short script pipeline.

## Environment

- All Python execution must use the conda env `knesset_face_gpu` (Python 3.10+). Its interpreter and `yt-dlp` binary are hardcoded as absolute paths:
  - `/home/shouei/.conda/envs/knesset_face_gpu/bin/python` (in `gpu_job.sh`)
  - `/home/shouei/.conda/envs/knesset_face_gpu/bin/yt-dlp` (in `download_ceremony.py`)
- InspireFace requires a GPU for practical runtimes.
- Outputs go to `data/` (downloaded video + reference photo) and `results/ceremony_<year>/` (matched frame JPEGs).

## Architecture

`run.py` orchestrates three independent stages; each stage lives in its own module with a single public function:

1. **`download_ceremony.download_ceremony_video(year, out)`** — invokes `yt-dlp` with `ytsearch1:טקס יום העצמאות <year>` and grabs the first hit. No scraping logic of our own; relying on YouTube search ordering means the wrong video can land in `data/` and silently skew results.
2. **`get_pm_info`** — `PM_TERMS` is a hand-curated table of `(start_year, end_year, hebrew, english_wiki_title)` tuples covering 1948–2030. `get_pm_name(year)` linearly scans it; `download_pm_photo` hits the Wikipedia `pageimages` API for a 500px thumbnail. Term ranges are inclusive on both ends, so overlapping years (e.g. transition years like 2022) resolve to the **first** matching row — order matters when editing.
3. **`count_pm_frames.measure_pm_screen_time`** — the actual measurement. Creates an `InspireFaceSession` with `HF_ENABLE_FACE_RECOGNITION` + `HF_DETECT_MODE_ALWAYS_DETECT`, extracts a reference embedding from the PM photo, then walks the video with OpenCV sampling every `frame_step` frames. A frame counts as "PM on screen" if any detected face has cosine similarity ≥ `similarity_threshold` to the reference. Screen time = `matched_frames * (frame_step / fps)`.

Key knobs are passed from `run.py` (not CLI flags): `frame_step=5`, `similarity_threshold=0.47`. Raising `frame_step` trades precision for speed linearly; `similarity_threshold` trades recall for precision — tune on a known-good year before changing the defaults.

## Gotchas

- The InspireFace session is released by `session = None` (no explicit close API) — don't "fix" this to `session.close()`.
- `frame_idx % frame_step != 0` skips frame 0, which is fine but means the first sampled frame is `frame_step`.
- Matched frames are written as `match_<frame_idx>.jpg`; on re-runs into the same `output_dir`, older matches with the same index are overwritten but stray matches from prior runs are not cleaned up.
