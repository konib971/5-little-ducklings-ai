"""
Hailuo AI Video Generator
Start Frame + End Frame ile video üretimi

Kullanım:
1. MiniMax API Key'ini al: https://platform.minimax.io/user-center/basic-information/interface-key
2. .env dosyasına ekle: MINIMAX_API_KEY=your_key_here
3. python hailuo_video_generator.py

API Dokümantasyonu: https://platform.minimax.io/docs/api-reference/video-generation-fl2v
"""

import os
import base64
import time
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
API_KEY = os.getenv("MINIMAX_API_KEY")
BASE_URL = "https://api.minimax.io"

# API Endpoints
VIDEO_GENERATION_URL = f"{BASE_URL}/v1/video_generation"
QUERY_URL = f"{BASE_URL}/v1/query/video_generation"
FILE_URL = f"{BASE_URL}/v1/files/retrieve"


def image_to_base64(image_path: str) -> str:
    """Convert image file to base64 data URL."""
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")

    # Determine mime type
    ext = Path(image_path).suffix.lower()
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp"
    }
    mime_type = mime_types.get(ext, "image/jpeg")

    return f"data:{mime_type};base64,{image_data}"


def generate_video_with_frames(
    prompt: str,
    first_frame_path: str = None,
    last_frame_path: str = None,
    model: str = "MiniMax-Hailuo-02",
    duration: int = 6,
    resolution: str = "1080P",
    prompt_optimizer: bool = False
) -> dict:
    """
    Generate video using First & Last Frame API.

    Args:
        prompt: Video description (max 2000 chars)
        first_frame_path: Path to start frame image
        last_frame_path: Path to end frame image
        model: MiniMax-Hailuo-2.3, MiniMax-Hailuo-02, T2V-01-Director, T2V-01
        duration: 6 or 10 seconds
        resolution: 720P, 768P, or 1080P
        prompt_optimizer: Auto-optimize prompt (False for precise control)

    Returns:
        dict with task_id and status
    """
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "prompt": prompt,
        "duration": duration,
        "resolution": resolution,
        "prompt_optimizer": prompt_optimizer
    }

    # Add first frame if provided
    if first_frame_path:
        payload["first_frame_image"] = image_to_base64(first_frame_path)
        print(f"✓ First frame loaded: {first_frame_path}")

    # Add last frame if provided
    if last_frame_path:
        payload["last_frame_image"] = image_to_base64(last_frame_path)
        print(f"✓ Last frame loaded: {last_frame_path}")

    print(f"\n📤 Submitting video generation task...")
    print(f"   Model: {model}")
    print(f"   Duration: {duration}s")
    print(f"   Resolution: {resolution}")
    print(f"   Prompt: {prompt[:100]}...")

    response = requests.post(VIDEO_GENERATION_URL, headers=headers, json=payload)
    result = response.json()

    if result.get("base_resp", {}).get("status_code") == 0:
        print(f"✓ Task submitted successfully!")
        print(f"   Task ID: {result['task_id']}")
        return result
    else:
        print(f"✗ Error: {result}")
        return result


def query_task_status(task_id: str) -> dict:
    """Query the status of a video generation task."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {"task_id": task_id}

    response = requests.post(QUERY_URL, headers=headers, json=payload)
    return response.json()


def download_video(file_id: str, output_path: str) -> str:
    """Download generated video using file_id."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    # Get download URL
    url = f"{FILE_URL}?file_id={file_id}"
    response = requests.get(url, headers=headers)
    result = response.json()

    if "file" in result and "download_url" in result["file"]:
        download_url = result["file"]["download_url"]

        # Download the video
        video_response = requests.get(download_url)
        with open(output_path, "wb") as f:
            f.write(video_response.content)

        print(f"✓ Video downloaded: {output_path}")
        return output_path
    else:
        print(f"✗ Error getting download URL: {result}")
        return None


def wait_for_completion(task_id: str, check_interval: int = 10, max_wait: int = 600) -> dict:
    """Wait for video generation to complete."""
    print(f"\n⏳ Waiting for video generation...")

    start_time = time.time()
    while time.time() - start_time < max_wait:
        status = query_task_status(task_id)

        task_status = status.get("status", "unknown")
        print(f"   Status: {task_status}", end="\r")

        if task_status == "Success":
            print(f"\n✓ Video generation complete!")
            return status
        elif task_status == "Fail":
            print(f"\n✗ Video generation failed: {status}")
            return status

        time.sleep(check_interval)

    print(f"\n✗ Timeout after {max_wait} seconds")
    return {"status": "timeout"}


def generate_and_download(
    prompt: str,
    first_frame_path: str = None,
    last_frame_path: str = None,
    output_path: str = "output_video.mp4",
    **kwargs
) -> str:
    """
    Complete workflow: Generate video and download when ready.

    Returns:
        Path to downloaded video or None if failed
    """
    # Step 1: Submit task
    result = generate_video_with_frames(
        prompt=prompt,
        first_frame_path=first_frame_path,
        last_frame_path=last_frame_path,
        **kwargs
    )

    if "task_id" not in result:
        return None

    task_id = result["task_id"]

    # Step 2: Wait for completion
    status = wait_for_completion(task_id)

    if status.get("status") != "Success":
        return None

    # Step 3: Download video
    file_id = status.get("file_id")
    if file_id:
        return download_video(file_id, output_path)

    return None


# ============================================================
# TEST: 5 Little Ducklings - Segment 1
# ============================================================

if __name__ == "__main__":
    # Check API key
    if not API_KEY:
        print("❌ MINIMAX_API_KEY not found!")
        print("   1. Get your API key from: https://platform.minimax.io/user-center/basic-information/interface-key")
        print("   2. Create .env file with: MINIMAX_API_KEY=your_key_here")
        exit(1)

    print("=" * 60)
    print("🦆 5 Little Ducklings - Video Generation Test")
    print("=" * 60)

    # Paths
    BASE_DIR = Path(__file__).parent
    KEYFRAMES_DIR = BASE_DIR / "ducklings-keyframes"
    OUTPUT_DIR = BASE_DIR / "generated-videos"
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Segment 1 Test
    segment_1_prompt = """[Push in] A tiny yellow duckling with oversized round head, large green eyes with pink eye markings, and small red beak swims happily in a tranquil pond. Pink dolphin fountain statue sprays crystal water arc in background. Green lily pads with purple lotus flowers on reflective green water surface. Rolling green hills with rounded stylized trees in distance. Bright cheerful daylight. 3D Pixar-style CGI animation, vibrant saturated colors, soft shadows. The duckling paddles forward creating gentle ripples in the water."""

    first_frame = KEYFRAMES_DIR / "scene1_start.jpg"
    last_frame = KEYFRAMES_DIR / "scene1_end.jpg"

    if not first_frame.exists():
        print(f"❌ First frame not found: {first_frame}")
        print("   Run the keyframe extraction first!")
        exit(1)

    # Generate video
    output_path = generate_and_download(
        prompt=segment_1_prompt,
        first_frame_path=str(first_frame),
        last_frame_path=str(last_frame),
        output_path=str(OUTPUT_DIR / "segment_01.mp4"),
        model="MiniMax-Hailuo-02",
        duration=6,
        resolution="1080P",
        prompt_optimizer=False
    )

    if output_path:
        print(f"\n🎉 Success! Video saved to: {output_path}")
    else:
        print(f"\n❌ Video generation failed")
