import sys
from download_ceremony import download_ceremony_video
from get_pm_info import get_pm_name, download_pm_photo
from count_pm_frames import measure_pm_screen_time


def main(year: int):
    video_path = f"data/ceremony_{year}.mp4"
    pm_photo_path = f"data/pm_{year}.jpg"

    he_name, en_name = get_pm_name(year)
    print(f"Year: {year}, PM: {he_name} ({en_name})")

    print("Downloading ceremony video...")
    download_ceremony_video(year, video_path)

    print("Downloading PM reference photo...")
    download_pm_photo(en_name, pm_photo_path)

    print("Measuring PM screen time...")
    total_seconds = measure_pm_screen_time(
        video_path=video_path,
        reference_image_path=pm_photo_path,
        output_dir=f"results/ceremony_{year}",
        similarity_threshold=0.47,
    )
    minutes = int(total_seconds) // 60
    seconds = total_seconds % 60
    print(f"\nResult: PM {he_name} screen time in {year} ceremony: {minutes}m {seconds:.1f}s")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: python run.py <year>")
        sys.exit(1)
    main(int(sys.argv[1]))
