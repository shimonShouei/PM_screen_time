import glob
import os
import shutil
import subprocess
import tempfile
from urllib.parse import quote

import cv2

# YouTube blocks unauthenticated datacenter IPs ("Sign in to confirm you're not
# a bot"). If a cookies.txt exists next to this module, pass it to yt-dlp.
COOKIES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies.txt")
YTDLP_BIN = "/home/shouei/.conda/envs/knesset_face_gpu/bin/yt-dlp"
# Deno is needed for yt-dlp's "n-challenge" JS obfuscation on YouTube. We point
# at it explicitly so it works under SLURM where the conda env isn't activated.
DENO_BIN = "/home/shouei/.conda/envs/knesset_face_gpu/bin/deno"

# Prefer H.264 ≤720p ≤30fps: we sample once per second of video for face
# recognition, so higher fps buys nothing and roughly doubles disk usage
# (triggered a quota failure on a 2h 60fps ceremony). OpenCV in this env has no
# AV1 decoder; if yt-dlp falls back to AV1, the transcode step converts it.
YTDLP_FORMAT = (
    "bestvideo[ext=mp4][vcodec^=avc1][height<=720][fps<=30]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][vcodec^=avc1][height<=720]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][height<=720][fps<=30]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/"
    "best[height<=720]/best"
)

# Kan 11 — the public broadcaster that airs the Independence Day ceremony. We
# restrict the fallback search to this channel so YouTube's global ranking
# can't surface a 2026 upload for a 2022 query (which bit us on 2022/2025).
KAN_CHANNEL_URL = "https://www.youtube.com/@KAN11"

# Years where the channel-scoped search still isn't good enough get an
# explicit URL here. Kept for the years we've already verified by hand.
YEAR_URLS: dict[int, str] = {
    2013: "https://www.youtube.com/watch?v=_WZ-yN7PyEQ",
    2014: "https://www.youtube.com/watch?v=jvvcFmukA5k",
    2016: "https://www.youtube.com/watch?v=jW0Ll0Wg1PQ",
    2017: "https://www.youtube.com/watch?v=8sxaZMFTSsI",
    2018: "https://www.youtube.com/watch?v=aHQLCV6xiOo",
    2019: "https://www.youtube.com/watch?v=LEMV4Gp0TE0",
    2021: "https://www.youtube.com/watch?v=QsOgP5W9-eQ",
    2022: "https://www.youtube.com/watch?v=up4tKFtWFyo",
    2025: "https://www.youtube.com/watch?v=ESKaSIBqKIE",
}


def download_ceremony_video(year: int, output_path: str):
    """Ensure a ceremony video usable by OpenCV exists at ``output_path``.

    Deletes ceremony files from any other year first (home dir has a strict
    quota; keeping multiple 2h 720p videos around trips it). Skips the download
    if the file for this year already exists. After download, if OpenCV can't
    decode the file (typically because YouTube served AV1), transcodes it to
    H.264 in place.
    """
    _remove_other_years(output_path, year)
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"Using existing video at {output_path} (skipping download).")
    else:
        _ytdlp_download(year, output_path)
    _ensure_h264(output_path)


def _remove_other_years(output_path: str, year: int):
    data_dir = os.path.dirname(output_path) or "."
    keep_prefix = f"ceremony_{year}"
    for path in glob.glob(os.path.join(data_dir, "ceremony_*")):
        if not os.path.basename(path).startswith(keep_prefix):
            os.remove(path)
            print(f"Removed stale ceremony file: {path}")


def _ytdlp_download(year: int, output_path: str):
    import imageio_ffmpeg
    cmd = [
        YTDLP_BIN,
        "--js-runtimes", f"Deno:{DENO_BIN}",
        "--impersonate", "chrome",
        "--ffmpeg-location", imageio_ffmpeg.get_ffmpeg_exe(),
        "-f", YTDLP_FORMAT,
        "-o", output_path,
    ]
    if year in YEAR_URLS:
        cmd.append(YEAR_URLS[year])
    else:
        # Search within Kan's own channel instead of all of YouTube. Combined
        # with a date filter around the ceremony month (late April / early
        # May) and a min-duration filter (the full broadcast is 2h+; short
        # highlight clips would otherwise get picked), this should reliably
        # land on that year's full ceremony.
        query = quote(f"טקס יום העצמאות {year}")
        cmd.extend([
            "--dateafter", f"{year}0301",
            "--datebefore", f"{year}0701",
            "--match-filter", "duration>=5400",
            "--max-downloads", "1",
            f"{KAN_CHANNEL_URL}/search?query={query}",
        ])
    # yt-dlp writes refreshed session cookies back to the cookies file on exit,
    # which truncated the file to 0 bytes when a previous run ran out of disk
    # quota. Hand yt-dlp a throwaway copy; on success (and only if the result
    # looks sane) copy it back so session-refresh tokens are preserved and the
    # YouTube session lives longer.
    cookies_tmp = None
    try:
        if os.path.exists(COOKIES_PATH) and os.path.getsize(COOKIES_PATH) > 0:
            fd, cookies_tmp = tempfile.mkstemp(prefix="yt_cookies_", suffix=".txt")
            os.close(fd)
            shutil.copyfile(COOKIES_PATH, cookies_tmp)
            cmd[1:1] = ["--cookies", cookies_tmp]
        # Don't use check=True: yt-dlp exits 101 when --max-downloads is hit,
        # which is our success signal for the channel-search path. Verify the
        # output file exists instead.
        result = subprocess.run(cmd)
        if not (os.path.exists(output_path) and os.path.getsize(output_path) > 0):
            raise RuntimeError(
                f"yt-dlp exit {result.returncode} and {output_path} is missing/empty"
            )
        if cookies_tmp and _looks_like_valid_cookies(cookies_tmp):
            shutil.copyfile(cookies_tmp, COOKIES_PATH)
    finally:
        if cookies_tmp and os.path.exists(cookies_tmp):
            os.remove(cookies_tmp)


def _looks_like_valid_cookies(path: str) -> bool:
    try:
        if os.path.getsize(path) < 200:
            return False
        with open(path) as f:
            return any("youtube.com" in line for line in f)
    except OSError:
        return False


def _ensure_h264(video_path: str):
    cap = cv2.VideoCapture(video_path)
    ok, _ = cap.read()
    cap.release()
    if ok:
        return

    print(f"{video_path} not decodable by OpenCV (likely AV1). Transcoding to H.264...")
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = video_path + ".h264.tmp.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "warning",
            "-i", video_path,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
            "-pix_fmt", "yuv420p", "-an",
            tmp,
        ],
        check=True,
    )
    os.replace(tmp, video_path)
    print(f"Transcode complete: {video_path}")
