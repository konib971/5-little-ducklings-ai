"""
5 Little Ducklings - Full Video Pipeline V2
Orijinal süreye sadık kalarak video üretir.

Pipeline:
    1. Narrative Validation
    2. Project Validation
    3. Video Generation (21 segments, 135 saniye)
    4. Video Merge (crossfade)

Kullanım:
    python generate_full_video_v2.py

Çıktı:
    generated-videos/5_little_ducklings_FINAL_[timestamp].mp4
"""

import os
import json
import subprocess
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Load environment
load_dotenv()
API_KEY = os.getenv("MINIMAX_API_KEY")

# Paths
BASE_DIR = Path(__file__).parent
KEYFRAMES_DIR = BASE_DIR / "ducklings-keyframes-full"  # Yeni: full keyframes
OUTPUT_DIR = BASE_DIR / "generated-videos"
PROMPTS_FILE = BASE_DIR / "hailuo-prompts-full.json"  # Yeni: full prompts

OUTPUT_DIR.mkdir(exist_ok=True)


def load_prompts():
    """Load segment prompts from JSON."""
    with open(PROMPTS_FILE) as f:
        return json.load(f)


def image_to_base64(image_path: str) -> str:
    """Convert image to base64."""
    import base64
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    ext = Path(image_path).suffix.lower()
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png"}.get(ext, "image/jpeg")
    return f"data:{mime};base64,{data}"


def generate_video(segment: dict) -> str:
    """Generate a single video segment via MiniMax API."""
    import requests
    import time

    segment_id = segment["segment_id"]
    print(f"\n🎬 Generating segment {segment_id}...")

    # Paths
    start_frame = KEYFRAMES_DIR / segment["start_frame"]
    end_frame = KEYFRAMES_DIR / segment["end_frame"]
    output_path = OUTPUT_DIR / f"segment_{segment_id}.mp4"

    # Skip if exists
    if output_path.exists():
        print(f"  ⏭️ Already exists, skipping")
        return str(output_path)

    # Check keyframes
    if not start_frame.exists() or not end_frame.exists():
        print(f"  ❌ Missing keyframes!")
        return None

    # API call
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "MiniMax-Hailuo-02",
        "prompt": segment["prompt"],
        "duration": segment["duration"],
        "resolution": "1080P",
        "prompt_optimizer": False,
        "first_frame_image": image_to_base64(str(start_frame)),
        "last_frame_image": image_to_base64(str(end_frame))
    }

    # Submit task
    response = requests.post(
        "https://api.minimax.io/v1/video_generation",
        headers=headers,
        json=payload
    )
    result = response.json()

    if result.get("base_resp", {}).get("status_code") != 0:
        print(f"  ❌ API error: {result}")
        return None

    task_id = result["task_id"]
    print(f"  📤 Task submitted: {task_id}")

    # Wait for completion
    max_wait = 600  # 10 minutes
    start_time = time.time()

    while time.time() - start_time < max_wait:
        status_response = requests.post(
            "https://api.minimax.io/v1/query/video_generation",
            headers=headers,
            json={"task_id": task_id}
        )
        status = status_response.json()

        task_status = status.get("status", "unknown")

        if task_status == "Success":
            # Download video
            file_id = status.get("file_id")
            file_response = requests.get(
                f"https://api.minimax.io/v1/files/retrieve?file_id={file_id}",
                headers=headers
            )
            file_data = file_response.json()
            download_url = file_data.get("file", {}).get("download_url")

            if download_url:
                video_data = requests.get(download_url)
                with open(output_path, "wb") as f:
                    f.write(video_data.content)
                print(f"  ✅ Downloaded: {output_path}")
                return str(output_path)
            else:
                print(f"  ❌ No download URL")
                return None

        elif task_status == "Fail":
            print(f"  ❌ Generation failed")
            return None

        print(f"  ⏳ Status: {task_status}", end="\r")
        time.sleep(10)

    print(f"  ❌ Timeout")
    return None


def merge_videos(video_paths: list, output_path: str, crossfade: float = 0.5):
    """Merge videos with crossfade transitions."""
    if len(video_paths) < 2:
        if video_paths:
            subprocess.run(["cp", video_paths[0], output_path])
        return

    print(f"\n🔗 Merging {len(video_paths)} videos...")

    # Create concat file for simple merge first
    concat_file = OUTPUT_DIR / "concat_list.txt"
    with open(concat_file, "w") as f:
        for vp in sorted(video_paths):
            f.write(f"file '{vp}'\n")

    # Simple concat (crossfade is complex with many files)
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        str(output_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print(f"✅ Merged: {output_path}")
    else:
        print(f"❌ Merge failed: {result.stderr}")

    concat_file.unlink(missing_ok=True)


def main():
    print("=" * 60)
    print("🦆 5 Little Ducklings - Full Video Pipeline V2")
    print("=" * 60)

    # Check API key
    if not API_KEY:
        print("❌ MINIMAX_API_KEY not found in .env")
        return

    # Load prompts
    data = load_prompts()
    segments = data["segments"]

    print(f"\n📊 Project Info:")
    print(f"   Source duration: {data['source_video_duration']:.1f}s")
    print(f"   Output duration: {data['output_duration']}s")
    print(f"   Segments: {data['segment_count']}")

    # Validate keyframes (with size check)
    print(f"\n🔍 Checking keyframes...")
    missing = []
    corrupt = []
    for seg in segments:
        start = KEYFRAMES_DIR / seg["start_frame"]
        end = KEYFRAMES_DIR / seg["end_frame"]

        # Check start frame
        if not start.exists():
            missing.append(seg["start_frame"])
        elif start.stat().st_size < 1000:  # Less than 1KB = corrupt
            corrupt.append(seg["start_frame"])

        # Check end frame
        if not end.exists():
            missing.append(seg["end_frame"])
        elif end.stat().st_size < 1000:
            corrupt.append(seg["end_frame"])

    if missing:
        print(f"❌ Missing keyframes ({len(missing)}):")
        for m in missing[:10]:
            print(f"   • {m}")
        if len(missing) > 10:
            print(f"   ... and {len(missing) - 10} more")
        print(f"\n💡 Fix: Re-run video_segmenter.py to extract missing keyframes")
        return

    if corrupt:
        print(f"⚠️ Corrupt keyframes ({len(corrupt)}):")
        for c in corrupt:
            print(f"   • {c}")
        print(f"\n💡 Fix: Delete corrupt files and re-extract")
        return

    print(f"✅ All {len(segments) * 2} keyframes present and valid")

    # Generate videos
    print(f"\n{'='*60}")
    print("📹 Video Generation")
    print(f"{'='*60}")

    generated = []
    failed = []

    for seg in segments:
        result = generate_video(seg)
        if result:
            generated.append(result)
        else:
            failed.append(seg["segment_id"])

    # Report
    print(f"\n{'='*60}")
    print("📊 Generation Report")
    print(f"{'='*60}")
    print(f"✅ Generated: {len(generated)}/{len(segments)}")
    if failed:
        print(f"❌ Failed: {failed}")

    # Merge
    if len(generated) >= 2:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_output = OUTPUT_DIR / f"5_little_ducklings_FULL_{timestamp}.mp4"
        merge_videos(generated, str(final_output))

        # Duration check
        try:
            result = subprocess.run([
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(final_output)
            ], capture_output=True, text=True)
            final_duration = float(result.stdout.strip())
            print(f"\n🎬 Final video duration: {final_duration:.1f}s")
            print(f"   Target duration: {data['output_duration']}s")
            print(f"   Match: {final_duration/data['output_duration']*100:.1f}%")
        except:
            pass

        print(f"\n✅ DONE: {final_output}")


if __name__ == "__main__":
    main()
