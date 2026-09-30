"""Dump and go: python -m jami_tool.pipeline <folder>

Folder = numbered clips (01.mp4, 02.mp4...) + one voice-over (voice.m4a).
Result = out/<job_id>/final.mp4 + copy.json, plus every intermediate file.
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from . import assemble, captions, ff, local_copy, music, silence, transcribe, writer
from .config import AUDIO_RATE, FPS, HEIGHT, MAX_SECONDS, OUT_DIR, VOICE_LUFS, WIDTH
from .errors import JamiError
from .inputs import find_inputs


def render(job_dir, has_music):
    args = ["-i", "video.mp4", "-i", "voice_trimmed.wav"]
    voice = f"[1:a]loudnorm=I={VOICE_LUFS}:TP=-1.5:LRA=11,aresample={AUDIO_RATE},aformat=channel_layouts=stereo"
    if has_music:
        args += ["-i", "music_bed.wav"]
        audio = f"{voice}[vo];[vo][2:a]amix=inputs=2:duration=first:normalize=0[a]"
    else:
        audio = f"{voice}[a]"
    graph = f"[0:v]{captions.FILTER}[v];{audio}"
    ff.run([*args, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", FPS,
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", "192k", "-ar", AUDIO_RATE, "-shortest", "-movflags", "+faststart",
            "final.mp4"], cwd=job_dir, what="Final render")


def verify(final):
    info = ff.probe(final)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    problems = []
    if (v["width"], v["height"]) != (WIDTH, HEIGHT):
        problems.append(f"size is {v['width']}x{v['height']}")
    if v["codec_name"] != "h264" or not a or a[0]["codec_name"] != "aac":
        problems.append("codecs aren't H.264/AAC")
    if info["duration"] >= 60:
        problems.append(f"length is {info['duration']:.1f}s (Shorts must be under 60s)")
    if problems:
        raise JamiError("Finished video failed its final check: " + "; ".join(problems), final)
    return info["duration"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn Jami's clips + voice-over into a YouTube Short.")
    ap.add_argument("folder")
    ap.add_argument("--no-music", action="store_true", help="skip the music bed even if a track exists")
    ap.add_argument("--no-writer", action="store_true", help="skip titles/description")
    ap.add_argument("--job-id", help="use this job id instead of folder name + time")
    a = ap.parse_args(argv)

    t0 = time.time()
    clips, voice = find_inputs(a.folder)
    job_id = a.job_id or f"{Path(a.folder).resolve().name}-{datetime.now():%Y%m%d-%H%M%S}"
    job = OUT_DIR / job_id
    job.mkdir(parents=True)
    print(f"Job {job_id}: {len(clips)} clips + {voice.name}")
    for c in clips:  # fail fast on a bad clip before the slow steps
        assemble.check_clip(c)

    print("1/6 Transcribing voice-over...")
    words = transcribe.transcribe(voice, job)

    print("2/6 Trimming pauses over 0.7s...")
    voice_wav, words, length = silence.trim_silence(voice, words, job)
    orig = ff.probe(voice)["duration"]
    print(f"  {orig:.1f}s -> {length:.1f}s")
    if length > MAX_SECONDS:
        raise JamiError(f"Voice-over is {length:.1f}s even after trimming pauses. Shorts must be under 60s. "
                        f"Re-record about {length - MAX_SECONDS + 1:.0f}s shorter.", voice)

    print("3/6 Normalizing and joining clips...")
    _, fit = assemble.assemble(clips, length, job, words)

    print("4/6 Captions...")
    _, lines = captions.write_ass(words, job)
    print(f"  {len(lines)} caption lines")

    track = None if a.no_music else music.pick_track()
    print(f"5/6 Music: {track.name if track else 'none'}")
    if track:
        music.music_bed(track, length, job)

    print("   Rendering final.mp4...")
    render(job, bool(track))
    final_len = verify(job / "final.mp4")

    copy_status = "skipped"
    transcript = (job / "transcript.txt").read_text(encoding="utf-8")
    if not a.no_writer:
        if writer.has_key():
            print("6/6 Writing titles, hook, description (AI)...")
            try:
                writer.write_copy(transcript, job)
                copy_status = "ok"
            except JamiError as e:
                print(f"  AI writer failed, using auto copy instead: {e}")
        if copy_status != "ok":
            if not writer.has_key():
                print("6/6 Writing titles, hook, description (auto, from her own words)...")
            local_copy.write_local_copy(transcript, job)
            copy_status = "ok (auto)"

    report = {"job_id": job_id, "final": str(job / "final.mp4"), "length": round(final_len, 2),
              "music": track.name if track else None, "copy": copy_status,
              "seconds_to_build": round(time.time() - t0), **fit}
    (job / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\nDONE  {job / 'final.mp4'}  ({final_len:.1f}s)")
    if fit["short_by"]:
        print(f"  NOTE: clips are {fit['short_by']:.1f}s short. The last frame is held. Add a clip to cover it.")
    if fit["cut_from_end"]:
        print(f"  {fit['cut_from_end']:.1f}s of extra footage was trimmed so the clips fit the voice.")
    if copy_status == "skipped":
        print("  Copy: skipped")
    else:
        print(f"  Copy ({copy_status}): {job / 'copy.json'}")
        if copy_status == "ok (auto)":
            print(f"  For polished AI titles for free, paste {job / 'ai_prompt.txt'} into claude.ai")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except JamiError as e:
        print(f"\nSTOPPED: {e}", file=sys.stderr)
        sys.exit(2)
