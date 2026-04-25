# Independence Day PM Screen Time

Measures how long the Israeli Prime Minister appears on screen during the annual Independence Day ceremony (טקס יום העצמאות).

Given a year, the pipeline:
1. Searches YouTube for the ceremony video of that year and downloads it
2. Looks up who was PM that year and fetches their photo from Wikipedia
3. Uses [InspireFace](https://github.com/HyperInspire/InspireFace) face recognition to scan the video and calculate total PM screen time

## Results (2013–2026)

PM screen time measured during the live Independence Day ceremony broadcast on Kan 11.

| Year | Anniversary | PM | Screen time | Matched frames | Notes |
|------|-------------|-----|------------:|---------------:|-------|
| 2013 | 65th | Netanyahu | 0m 0s | 0 | PM not included in broadcast (likely also affected by aging gap vs. current Wikipedia photo — see Caveats) |
| 2014 | 66th | Netanyahu | 0m 0s | 0 | PM in Japan; not included in broadcast |
| 2015 | 67th | Netanyahu | 1m 44s | 104 | Pre-recorded greeting embedded in broadcast |
| 2016 | 68th | Netanyahu | 1m 46s | 106 | Pre-recorded greeting embedded in broadcast |
| 2017 | 69th | Netanyahu | 0m 3s | 3 | Brief pre-recorded clip |
| 2018 | 70th | Netanyahu | **12m 23s** | 743 | First live speech + torch lighting (decade-anniversary format) |
| 2019 | 71st | Netanyahu | 1m 24s | 84 | |
| 2020 | 72nd | Netanyahu | 0m 26s | 26 | Pre-recorded, no audience (COVID) |
| 2021 | 73rd | Netanyahu | 0m 17s | 17 | |
| 2022 | 74th | Bennett | 0m 19s | 19 | Audience-only attendance, no speech segment |
| 2023 | 75th | Netanyahu | 0m 44s | 44 | Audience attendance + recorded speech |
| 2024 | 76th | Netanyahu | 0m 47.6s | 238 | Pre-recorded across Gaza-envelope sites (post-Oct 7) |
| 2025 | 77th | Netanyahu | 0m 39s | 39 | Live ceremony cancelled due to weather; figure reflects the dress-rehearsal recording aired in its place |
| 2026 | 78th | Netanyahu | **3m 5.7s** | 1114 | PM seated in audience while recorded speech plays on screens; cameras repeatedly cut to reaction shots |

### Caveats

- **Aging gap.** The reference photo is the current Wikipedia thumbnail. For 2013–2014 the maximum cosine similarity to any face in the broadcast was 0.235 / 0.120 — well below the 0.47 threshold — so even a brief appearance would have been missed. A period-appropriate reference photo per year would address this.
- **2015** was uploaded to YouTube as two parts; the file used here is the two parts concatenated with `ffmpeg -c copy`.
- The threshold (0.47) is a recall/precision trade-off, calibrated on a known-good year. Raising it loses real matches; lowering it picks up look-alikes.

## Requirements

- Python 3.10+
- Conda environment `knesset_face_gpu` with: `inspireface`, `opencv-python`, `numpy`, `requests`
- `yt-dlp` (installed in the conda env)

## Usage

```bash
# Run directly
python run.py <year>

# Example
python run.py 2024
# Output: Result: PM בנימין נתניהו screen time in 2024 ceremony: 3m 24.5s

# On SLURM cluster
sbatch gpu_job.sh 2024
```

## Project Structure

| File | Description |
|------|-------------|
| `run.py` | Entry point — chains download, photo fetch, and face recognition |
| `download_ceremony.py` | Downloads ceremony video from YouTube via yt-dlp search |
| `get_pm_info.py` | PM lookup table (1948–present) + Wikipedia photo download |
| `count_pm_frames.py` | InspireFace-based face matching, returns total screen time in seconds |
| `gpu_job.sh` | SLURM batch script (CPU partition, 8 cores / 16GB) |

## Configuration

Key parameters in `run.py` / `count_pm_frames.py`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `frame_step` | `round(fps)` (~1/sec) | Process every Nth frame (higher = faster, less precise) |
| `similarity_threshold` | 0.47 | Cosine similarity cutoff for face match |

Matched frames are saved to `results/ceremony_<year>/`.
