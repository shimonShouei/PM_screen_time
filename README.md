# Independence Day PM Screen Time

Measures how long the Israeli Prime Minister appears on screen during the annual Independence Day ceremony (טקס יום העצמאות).

Given a year, the pipeline:
1. Searches YouTube for the ceremony video of that year and downloads it
2. Looks up who was PM that year and fetches their photo from Wikipedia
3. Uses [InspireFace](https://github.com/HyperInspire/InspireFace) face recognition to scan the video and calculate total PM screen time

## Requirements

- Python 3.10+
- Conda environment `knesset_face_gpu` with: `inspireface`, `opencv-python`, `numpy`, `requests`
- `yt-dlp` (installed in the conda env)
- GPU recommended for InspireFace inference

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
| `gpu_job.sh` | SLURM batch script (RTX 3090 partition) |

## Configuration

Key parameters in `run.py` / `count_pm_frames.py`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `frame_step` | 5 | Process every Nth frame (higher = faster, less precise) |
| `similarity_threshold` | 0.47 | Cosine similarity cutoff for face match |

Matched frames are saved to `results/ceremony_<year>/`.
