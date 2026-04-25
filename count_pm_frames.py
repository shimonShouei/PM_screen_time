import os
import cv2
import inspireface as isf


def measure_pm_screen_time(
    video_path: str,
    reference_image_path: str,
    output_dir: str = "pm_matches",
    frame_step: int | None = None,
    similarity_threshold: float = 0.47,
) -> float:
    """
    Scan a video and measure total screen time (in seconds) where the PM appears.
    Saves matched frames to output_dir.

    ``frame_step`` — decode + run face recognition on every Nth frame. If None
    (default), samples roughly once per second (``round(fps)``). Non-sampled
    frames are advanced with ``cap.grab()`` (no decode cost).

    Returns total duration in seconds.
    """
    os.makedirs(output_dir, exist_ok=True)

    session = isf.InspireFaceSession(
        isf.HF_ENABLE_FACE_RECOGNITION,
        isf.HF_DETECT_MODE_ALWAYS_DETECT,
    )

    # Load reference embedding
    ref_img = cv2.imread(reference_image_path)
    if ref_img is None:
        raise ValueError(f"Reference image not found: {reference_image_path}")

    ref_faces = session.face_detection(ref_img)
    if not ref_faces:
        raise ValueError("No face detected in reference image.")

    ref_embedding = session.face_feature_extract(ref_img, ref_faces[0])

    # Scan video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        raise RuntimeError("Could not determine video FPS.")

    if frame_step is None:
        frame_step = max(1, round(fps))  # ~1 sample per second of video

    seconds_per_step = frame_step / fps
    frame_idx = 0
    matched_frames = 0

    while True:
        if not cap.grab():
            break
        frame_idx += 1
        if frame_idx % frame_step != 0:
            continue
        ok, frame = cap.retrieve()
        if not ok:
            continue

        faces = session.face_detection(frame)
        if not faces:
            continue

        for face in faces:
            emb = session.face_feature_extract(frame, face)
            similarity = isf.feature_comparison(ref_embedding, emb)

            if similarity >= similarity_threshold:
                out_path = os.path.join(output_dir, f"match_{frame_idx:06d}.jpg")
                cv2.imwrite(out_path, frame)
                matched_frames += 1
                break

    cap.release()
    session = None

    total_seconds = matched_frames * seconds_per_step
    minutes = int(total_seconds) // 60
    seconds = total_seconds % 60
    print(f"Completed. PM screen time: {minutes}m {seconds:.1f}s ({matched_frames} frames). Saved to `{output_dir}`.")
    return total_seconds
