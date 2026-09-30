"""Face-centred crop for talking-to-camera clips (MediaPipe face detection).

One fixed crop per clip, centred on where her face sits on average. No moving
or zooming crop: that would break her "raw, no effects" style. If no face is
found, or she moves around more than a vertical frame can hold, the caller
falls back to showing the whole frame with black bars.
"""
import subprocess

import numpy as np

from .config import FFMPEG, HEIGHT, ROOT, WIDTH

MODEL = ROOT / "assets" / "models" / "blaze_face_short_range.tflite"
SAMPLE_FPS = 2
ANALYSIS_W = 480


def display_size(info):
    v = next(s for s in info["streams"] if s.get("codec_type") == "video")
    w, h = v["width"], v["height"]
    rot = next((abs(int(d.get("rotation", 0))) for d in v.get("side_data_list", []) if "rotation" in d), 0)
    return (h, w) if rot in (90, 270) else (w, h)


def face_centres(path, w, h):
    """Normalized x-centre of the most confident face in sampled frames."""
    from mediapipe.tasks.python import BaseOptions, vision
    import mediapipe as mp

    aw = ANALYSIS_W
    ah = int(round(h * aw / w / 2) * 2)
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-vf", f"fps={SAMPLE_FPS},scale={aw}:{ah}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (aw * ah * 3)
    frames = np.frombuffer(raw[: n * aw * ah * 3], np.uint8).reshape(n, ah, aw, 3)
    opts = vision.FaceDetectorOptions(base_options=BaseOptions(model_asset_path=str(MODEL)),
                                      min_detection_confidence=0.5)
    xs = []  # one entry per sampled frame: face x-centre (0-1), or None
    with vision.FaceDetector.create_from_options(opts) as det:
        for f in frames:
            res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(f)))
            if res.detections:
                b = max(res.detections, key=lambda d: d.categories[0].score).bounding_box
                xs.append((b.origin_x + b.width / 2) / aw)
            else:
                xs.append(None)
    return xs, n


MIN_RUN = 3.0   # seconds: shorter stretches are merged into their neighbours (no jitter)


def runs(xs, fps):
    """Group samples into steady stretches: ('face', median x) or ('scene', None)."""
    out = []  # [kind, start_s, end_s, [xs]]
    for i, x in enumerate(xs):
        kind = "scene" if x is None else "face"
        if out and out[-1][0] == kind and (kind == "scene" or abs(x - np.median(out[-1][3])) < 0.12):
            out[-1][2] = (i + 1) / fps
            if x is not None:
                out[-1][3].append(x)
        else:
            out.append([kind, i / fps, (i + 1) / fps, [] if x is None else [x]])
    # fold short stretches into the previous one (or the next, at the very start)
    merged = []
    for r in out:
        if merged and (r[2] - r[1] < MIN_RUN or merged[-1][2] - merged[-1][1] < MIN_RUN):
            merged[-1][2] = r[2]
            merged[-1][3] += r[3]
            if merged[-1][3]:
                merged[-1][0] = "face"
        else:
            merged.append(r)
    return [(r[0] if r[3] else "scene", r[1], r[2], float(np.median(r[3])) if r[3] else None) for r in merged]


def plan_crop(path, info):
    """ffmpeg filter for a full-screen 1080x1920 crop that keeps her face in frame.

    While she's on camera the crop is centred on her face; while the camera shows
    the room or yard it's centred on the frame. The crop only moves between those
    stretches, never within one. Returns (filter or None to fall back, reason).
    """
    if not MODEL.exists():
        return None, "face model missing"
    w, h = display_size(info)
    scaled_w = w * HEIGHT / h
    if scaled_w < WIDTH:            # already narrower than vertical: normal fill works
        return None, "not wide"
    xs, n = face_centres(path, w, h)
    hits = sum(x is not None for x in xs)
    if not n or hits / n < 0.15:
        return None, f"no face found ({hits}/{n} frames)"
    stretches = runs(xs, SAMPLE_FPS)

    def px(cx):
        return int(min(max(cx * scaled_w - WIDTH / 2, 0), scaled_w - WIDTH))

    xs_px = [px(cx) if kind == "face" else px(0.5) for kind, _, _, cx in stretches]
    expr = str(xs_px[-1])
    for (_, _, end, _), x in reversed(list(zip(stretches[:-1], xs_px[:-1]))):
        expr = f"if(lt(t\\,{end:.2f})\\,{x}\\,{expr})"
    faces = sum(1 for s in stretches if s[0] == "face")
    return (f"scale=-2:{HEIGHT},crop={WIDTH}:{HEIGHT}:{expr}:0",
            f"{faces} on-camera stretch(es), {len(stretches) - faces} showing the scene")
