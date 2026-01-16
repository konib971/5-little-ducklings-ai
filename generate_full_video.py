"""
5 Little Ducklings - Full Video Pipeline
Tüm segmentleri üretir ve otomatik birleştirir.

Kullanım:
    python generate_full_video.py

Çıktı:
    generated-videos/5_little_ducklings_FINAL.mp4

Pipeline:
    1. Narrative Validation (hikaye mantığı kontrolü)
    2. Project Validation (dosya kontrolü)
    3. Video Generation (tüm segmentler)
    4. Video Merge (crossfade ile birleştirme)
"""

import os
import json
import subprocess
from pathlib import Path
from datetime import datetime
from hailuo_video_generator import generate_and_download, API_KEY
from narrative_validator import NarrativeValidator
from video_project_validator import validate_project

# Paths
BASE_DIR = Path(__file__).parent
KEYFRAMES_DIR = BASE_DIR / "ducklings-keyframes"
OUTPUT_DIR = BASE_DIR / "generated-videos"
PROMPTS_FILE = BASE_DIR / "hailuo-prompts.json"

# Ensure output directory exists
OUTPUT_DIR.mkdir(exist_ok=True)


def load_segments():
    """Load segment definitions from JSON."""
    with open(PROMPTS_FILE) as f:
        data = json.load(f)
    return data["segments"]


def get_keyframe_paths(segment):
    """Get start and end frame paths for a segment."""
    segment_id = segment["segment_id"]

    # Check if segment has explicit frame definitions
    if "start_frame" in segment:
        start_frame = KEYFRAMES_DIR / segment["start_frame"]
    else:
        start_frame = KEYFRAMES_DIR / f"scene{segment_id}_start.jpg"

    if "end_frame" in segment:
        end_frame = KEYFRAMES_DIR / segment["end_frame"]
    else:
        end_frame = KEYFRAMES_DIR / f"scene{segment_id}_end.jpg"

    return start_frame, end_frame


def generate_all_segments(segments, skip_existing=True):
    """Generate videos for all segments."""
    generated_videos = []
    failed_segments = []

    print("=" * 60)
    print("🦆 5 Little Ducklings - Full Video Generation")
    print("=" * 60)
    print(f"📊 Total segments: {len(segments)}")
    print(f"📁 Output directory: {OUTPUT_DIR}")
    print("=" * 60)

    for segment in segments:
        segment_id = segment["segment_id"]
        output_path = OUTPUT_DIR / f"segment_{segment_id:02d}.mp4"

        # Skip if already exists
        if skip_existing and output_path.exists():
            print(f"\n⏭️  Segment {segment_id} already exists, skipping...")
            generated_videos.append(str(output_path))
            continue

        print(f"\n{'='*60}")
        print(f"🎬 Generating Segment {segment_id}: {segment['scene']}")
        print(f"{'='*60}")

        # Get keyframe paths
        start_frame, end_frame = get_keyframe_paths(segment)

        # Check if keyframes exist
        if not start_frame.exists():
            print(f"❌ Missing start frame: {start_frame}")
            failed_segments.append(segment_id)
            continue
        if not end_frame.exists():
            print(f"❌ Missing end frame: {end_frame}")
            failed_segments.append(segment_id)
            continue

        # Generate video
        result = generate_and_download(
            prompt=segment["prompt"],
            first_frame_path=str(start_frame),
            last_frame_path=str(end_frame),
            output_path=str(output_path),
            model="MiniMax-Hailuo-02",
            duration=6,
            resolution="1080P",
            prompt_optimizer=False
        )

        if result:
            print(f"✅ Segment {segment_id} complete!")
            generated_videos.append(result)
        else:
            print(f"❌ Segment {segment_id} failed!")
            failed_segments.append(segment_id)

    return generated_videos, failed_segments


def merge_videos_with_crossfade(video_paths, output_path, crossfade_duration=0.5):
    """
    Merge all videos with crossfade transitions using ffmpeg.

    Args:
        video_paths: List of video file paths in order
        output_path: Final merged video path
        crossfade_duration: Duration of crossfade in seconds
    """
    if len(video_paths) < 2:
        print("❌ Need at least 2 videos to merge")
        if len(video_paths) == 1:
            # Just copy the single video
            subprocess.run(["cp", video_paths[0], output_path])
        return

    print(f"\n{'='*60}")
    print("🔗 Merging videos with crossfade transitions...")
    print(f"{'='*60}")
    print(f"📊 Videos to merge: {len(video_paths)}")
    print(f"⏱️  Crossfade duration: {crossfade_duration}s")

    # Get video duration (assuming 6 seconds each)
    video_duration = 6.0

    # Build complex ffmpeg filter for multiple crossfades
    # Strategy: Chain xfade filters progressively

    inputs = []
    for i, vp in enumerate(video_paths):
        inputs.extend(["-i", vp])

    # Build filter chain
    filter_parts = []

    # First, add all inputs
    n = len(video_paths)

    if n == 2:
        # Simple case: just two videos
        offset = video_duration - crossfade_duration
        filter_complex = f"[0:v][1:v]xfade=transition=fade:duration={crossfade_duration}:offset={offset},format=yuv420p[outv];[0:a][1:a]acrossfade=d={crossfade_duration}[outa]"
    else:
        # Multiple videos: chain xfades
        # Each xfade reduces total duration by crossfade_duration

        filter_parts = []
        current_offset = video_duration - crossfade_duration

        # First xfade
        filter_parts.append(f"[0:v][1:v]xfade=transition=fade:duration={crossfade_duration}:offset={current_offset}[v1]")

        # Subsequent xfades
        for i in range(2, n):
            # Accumulated duration minus crossfades
            current_offset = (video_duration * i) - (crossfade_duration * i)
            prev_label = f"v{i-1}"
            next_label = f"v{i}" if i < n-1 else "outv"
            filter_parts.append(f"[{prev_label}][{i}:v]xfade=transition=fade:duration={crossfade_duration}:offset={current_offset}[{next_label}]")

        # Audio crossfades
        audio_parts = []
        audio_parts.append(f"[0:a][1:a]acrossfade=d={crossfade_duration}[a1]")
        for i in range(2, n):
            prev_label = f"a{i-1}"
            next_label = f"a{i}" if i < n-1 else "outa"
            audio_parts.append(f"[{prev_label}][{i}:a]acrossfade=d={crossfade_duration}[{next_label}]")

        filter_complex = ";".join(filter_parts) + ",format=yuv420p[outv];" + ";".join(audio_parts)

    # Build ffmpeg command
    cmd = ["ffmpeg", "-y"]
    cmd.extend(inputs)
    cmd.extend([
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_path)
    ])

    print(f"\n🔧 Running ffmpeg merge...")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Merge complete: {output_path}")
        else:
            print(f"❌ Merge failed:")
            print(result.stderr)

            # Fallback: simple concatenation without crossfade
            print("\n🔄 Trying simple concatenation as fallback...")
            merge_videos_simple(video_paths, output_path)
    except Exception as e:
        print(f"❌ Error: {e}")
        merge_videos_simple(video_paths, output_path)


def merge_videos_simple(video_paths, output_path):
    """Simple concatenation without crossfade (fallback)."""
    # Create concat file
    concat_file = OUTPUT_DIR / "concat_list.txt"
    with open(concat_file, "w") as f:
        for vp in video_paths:
            f.write(f"file '{vp}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(output_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ Simple merge complete: {output_path}")
    else:
        print(f"❌ Simple merge also failed:")
        print(result.stderr)

    # Cleanup
    concat_file.unlink(missing_ok=True)


def main():
    """Main pipeline."""
    print("=" * 60)
    print("🦆 5 Little Ducklings - Full Video Pipeline")
    print("=" * 60)

    # ============================================================
    # STEP 1: API Key Check
    # ============================================================
    print("\n📋 Step 1: API Key Check")
    if not API_KEY:
        print("❌ MINIMAX_API_KEY not found!")
        print("   1. Get your API key from: https://platform.minimax.io/")
        print("   2. Create .env file with: MINIMAX_API_KEY=your_key_here")
        return
    print("✅ API key found")

    # ============================================================
    # STEP 2: Narrative Validation (Hikaye Mantığı)
    # ============================================================
    print("\n" + "=" * 60)
    print("📋 Step 2: Narrative Validation")
    print("=" * 60)

    narrative_validator = NarrativeValidator(str(PROMPTS_FILE))
    narrative_result = narrative_validator.validate_all()

    if not narrative_result["valid"]:
        print("\n🛑 NARRATIVE VALIDATION FAILED!")
        print("   Hikaye akışında mantık hataları var.")
        print("   Önce hataları düzelt, sonra tekrar çalıştır.")
        print("\n   Hatalar:")
        for err in narrative_result["errors"]:
            print(f"   • {err}")
        return

    # ============================================================
    # STEP 3: Project Validation (Dosya Kontrolü)
    # ============================================================
    print("\n" + "=" * 60)
    print("📋 Step 3: Project Validation")
    print("=" * 60)

    project_result = validate_project(str(BASE_DIR))

    if not project_result["ready"]:
        print("\n🛑 PROJECT VALIDATION FAILED!")
        print("   Eksik dosyalar var.")
        return

    # ============================================================
    # STEP 4: Video Generation
    # ============================================================
    print("\n" + "=" * 60)
    print("📋 Step 4: Video Generation")
    print("=" * 60)

    # Load segments
    segments = load_segments()
    print(f"📋 Loaded {len(segments)} segments from {PROMPTS_FILE}")

    # Generate all segments
    generated_videos, failed_segments = generate_all_segments(segments)

    # Report
    print(f"\n{'='*60}")
    print("📊 GENERATION REPORT")
    print(f"{'='*60}")
    print(f"✅ Successful: {len(generated_videos)}")
    print(f"❌ Failed: {len(failed_segments)}")

    if failed_segments:
        print(f"   Failed segments: {failed_segments}")

    # ============================================================
    # STEP 5: Video Merge
    # ============================================================
    print("\n" + "=" * 60)
    print("📋 Step 5: Video Merge")
    print("=" * 60)

    # Merge if we have videos
    if len(generated_videos) >= 2:
        # Sort by segment number
        generated_videos.sort()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = OUTPUT_DIR / f"5_little_ducklings_FINAL_{timestamp}.mp4"

        merge_videos_with_crossfade(generated_videos, final_output)

        print(f"\n{'='*60}")
        print("🎉 PIPELINE COMPLETE!")
        print(f"{'='*60}")
        print(f"📁 Final video: {final_output}")

        # Calculate approximate duration
        total_duration = (len(generated_videos) * 6) - ((len(generated_videos) - 1) * 0.5)
        print(f"⏱️  Approximate duration: {total_duration:.1f} seconds")

    elif len(generated_videos) == 1:
        print(f"\n⚠️ Only 1 video generated, no merge needed")
        print(f"📁 Video: {generated_videos[0]}")
    else:
        print(f"\n❌ No videos generated!")


if __name__ == "__main__":
    main()
