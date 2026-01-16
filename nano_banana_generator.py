"""
Nano Banana Pro - Character Consistent Keyframe Generator

Orijinal keyframe'leri alır, Nano Banana Pro ile karakter tutarlılığı
sağlayarak yeni keyframe'ler üretir.

Kullanım:
    python nano_banana_generator.py

Gerekli:
    - GOOGLE_AI_API_KEY in .env (Google AI Studio'dan al)
    - Orijinal keyframe'ler ducklings-keyframes-full/ klasöründe

Çıktı:
    - ducklings-keyframes-enhanced/ klasöründe tutarlı keyframe'ler
"""

import os
import json
import base64
import time
from pathlib import Path
from dotenv import load_dotenv

# Google Generative AI
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    print("⚠️ google-generativeai paketi yüklü değil!")
    print("   pip install google-generativeai")

load_dotenv()

# Configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_AI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
BASE_DIR = Path(__file__).parent
KEYFRAMES_DIR = BASE_DIR / "ducklings-keyframes-full"
OUTPUT_DIR = BASE_DIR / "ducklings-keyframes-enhanced"
REFERENCE_DIR = BASE_DIR / "ducklings-reference"

# Character definitions for consistency
CHARACTER_PROMPTS = {
    "mother_duck": """Large white duck with plump rounded body, grey-white head feathers,
    large purple eyes, orange-yellow beak, wearing light blue wide-brim sun hat with
    yellow ribbon band, red polka-dot bandana neckerchief around neck.
    3D CGI Pixar/Illumination style.""",

    "duckling": """Tiny yellow-orange duckling with oversized round head, large green eyes
    with pink/mauve eye shadow markings, small red beak, yellow feather tuft on top of head,
    small orange webbed feet, cute chubby body. 3D CGI Pixar/Illumination style.""",

    "baby_human": """Chubby animated baby with large round head, big green eyes, brown hair tuft,
    pink skin, wearing pink swim shorts with cyan/turquoise waistband.
    3D CGI Pixar/Illumination style."""
}

ENVIRONMENT_PROMPT = """Tranquil pond with reflective green-tinted water, green lily pads
with purple-pink lotus flowers, brown cattails/reeds around edges, rolling green hills
background, rounded stylized green trees, bright blue sky with fluffy white clouds.
3D CGI animation style, vibrant saturated colors, soft ambient lighting."""

STYLE_PROMPT = """3D CGI animation, Pixar/Illumination style, soft glossy textures,
vibrant saturated colors, child-friendly aesthetic, soft ambient lighting with gentle shadows.
High quality, 4K resolution, cinematic lighting."""


def setup_genai():
    """Configure Google Generative AI."""
    if not GENAI_AVAILABLE:
        return False

    if not GOOGLE_API_KEY:
        print("❌ GOOGLE_AI_API_KEY not found in .env!")
        print("   1. Go to: https://aistudio.google.com/apikey")
        print("   2. Create an API key")
        print("   3. Add to .env: GOOGLE_AI_API_KEY=your_key_here")
        return False

    genai.configure(api_key=GOOGLE_API_KEY)
    return True


def load_image_as_base64(image_path: str) -> str:
    """Load image and convert to base64."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def load_reference_images() -> list:
    """Load character reference images for consistency."""
    references = []

    if not REFERENCE_DIR.exists():
        print(f"⚠️ Reference directory not found: {REFERENCE_DIR}")
        return references

    for img_file in REFERENCE_DIR.glob("*.jpg"):
        references.append({
            "name": img_file.stem,
            "path": str(img_file),
            "base64": load_image_as_base64(str(img_file))
        })

    for img_file in REFERENCE_DIR.glob("*.png"):
        references.append({
            "name": img_file.stem,
            "path": str(img_file),
            "base64": load_image_as_base64(str(img_file))
        })

    print(f"📷 Loaded {len(references)} reference images")
    return references


def enhance_keyframe_with_nano_banana(
    source_image_path: str,
    output_path: str,
    scene_description: str,
    reference_images: list = None,
    characters_in_scene: list = None
) -> bool:
    """
    Use Nano Banana Pro (Gemini) to enhance keyframe with character consistency.

    Args:
        source_image_path: Original keyframe
        output_path: Where to save enhanced image
        scene_description: What's happening in this scene
        reference_images: Character reference images for consistency
        characters_in_scene: Which characters appear ["mother_duck", "duckling", etc.]

    Returns:
        True if successful
    """
    try:
        # Use Gemini 2.0 Flash with image generation (Nano Banana)
        model = genai.GenerativeModel('gemini-2.0-flash-exp')

        # Build prompt
        prompt_parts = []

        # Add style instruction
        prompt_parts.append(f"""
You are an expert at recreating animated scenes with perfect character consistency.

TASK: Recreate this scene while maintaining EXACT character consistency.

STYLE: {STYLE_PROMPT}

ENVIRONMENT: {ENVIRONMENT_PROMPT}

SCENE: {scene_description}
""")

        # Add character descriptions for those in scene
        if characters_in_scene:
            prompt_parts.append("\nCHARACTERS IN THIS SCENE:")
            for char in characters_in_scene:
                if char in CHARACTER_PROMPTS:
                    prompt_parts.append(f"\n{char.upper()}: {CHARACTER_PROMPTS[char]}")

        # Add reference images
        if reference_images:
            prompt_parts.append("\n\nUSE THESE REFERENCE IMAGES FOR CHARACTER CONSISTENCY:")

        # Load source image
        source_image = genai.upload_file(source_image_path)

        prompt_parts.append("\n\nSOURCE IMAGE TO RECREATE (maintain composition and action):")

        # Combine prompt
        full_prompt = "\n".join(prompt_parts)

        # Generate with image
        response = model.generate_content([
            full_prompt,
            source_image
        ])

        # Note: Gemini 2.0 Flash doesn't directly output images
        # For actual image generation, we need to use Imagen 3 via Vertex AI
        # or use the editing capabilities

        print(f"  ⚠️ Gemini responded but direct image generation requires Imagen 3")
        print(f"     Response: {response.text[:200] if response.text else 'No text'}...")

        return False

    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def enhance_with_imagen(
    source_image_path: str,
    output_path: str,
    edit_prompt: str
) -> bool:
    """
    Use Imagen 3 for image editing/enhancement.

    Note: Requires Vertex AI setup, not just API key.
    """
    try:
        # Imagen 3 through Gemini API
        model = genai.ImageGenerationModel("imagen-3.0-generate-001")

        # Load source image
        with open(source_image_path, "rb") as f:
            source_bytes = f.read()

        # Edit image
        response = model.edit_image(
            prompt=edit_prompt,
            image=source_bytes,
            number_of_images=1
        )

        # Save result
        if response.images:
            response.images[0].save(output_path)
            return True

        return False

    except Exception as e:
        print(f"  ❌ Imagen error: {e}")
        return False


def process_all_keyframes():
    """Process all keyframes with Nano Banana for consistency."""

    if not setup_genai():
        return

    OUTPUT_DIR.mkdir(exist_ok=True)

    # Load prompts to understand scenes
    prompts_file = BASE_DIR / "hailuo-prompts-full.json"
    with open(prompts_file) as f:
        prompts_data = json.load(f)

    segments = prompts_data["segments"]

    # Load reference images
    references = load_reference_images()

    print(f"\n{'='*60}")
    print("🍌 Nano Banana Pro - Character Consistency Enhancement")
    print(f"{'='*60}")
    print(f"📁 Source: {KEYFRAMES_DIR}")
    print(f"📁 Output: {OUTPUT_DIR}")
    print(f"📊 Segments: {len(segments)}")

    # Determine which characters are in each scene based on scene number
    scene_characters = {
        1: ["duckling"],
        2: ["mother_duck", "duckling"],
        3: ["mother_duck", "duckling"],
        4: ["duckling"],
        5: ["duckling", "baby_human"],
        6: ["duckling"],
        7: ["mother_duck"],
        8: ["mother_duck", "duckling", "baby_human"]
    }

    success_count = 0
    fail_count = 0

    for seg in segments:
        segment_id = seg["segment_id"]
        scene_num = seg["source_scene"]

        print(f"\n🎬 Segment {segment_id} (Scene {scene_num})")

        # Get characters for this scene
        characters = scene_characters.get(scene_num, ["duckling"])

        # Process start frame
        start_frame = KEYFRAMES_DIR / seg["start_frame"]
        start_output = OUTPUT_DIR / seg["start_frame"]

        if start_frame.exists() and not start_output.exists():
            print(f"  Processing {seg['start_frame']}...")
            success = enhance_keyframe_with_nano_banana(
                str(start_frame),
                str(start_output),
                seg.get("action", seg.get("scene", "")),
                references,
                characters
            )
            if success:
                success_count += 1
            else:
                fail_count += 1
                # Fallback: copy original
                import shutil
                shutil.copy(start_frame, start_output)
                print(f"  📋 Copied original as fallback")

        # Process end frame
        end_frame = KEYFRAMES_DIR / seg["end_frame"]
        end_output = OUTPUT_DIR / seg["end_frame"]

        if end_frame.exists() and not end_output.exists():
            print(f"  Processing {seg['end_frame']}...")
            success = enhance_keyframe_with_nano_banana(
                str(end_frame),
                str(end_output),
                seg.get("action", seg.get("scene", "")),
                references,
                characters
            )
            if success:
                success_count += 1
            else:
                fail_count += 1
                # Fallback: copy original
                import shutil
                shutil.copy(end_frame, end_output)
                print(f"  📋 Copied original as fallback")

        # Rate limiting
        time.sleep(1)

    print(f"\n{'='*60}")
    print(f"📊 SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Enhanced: {success_count}")
    print(f"📋 Fallback (copied): {fail_count}")


def test_nano_banana():
    """Quick test of Nano Banana API connection."""
    if not setup_genai():
        return

    print("\n🧪 Testing Nano Banana (Gemini) API...")

    try:
        model = genai.GenerativeModel('gemini-2.0-flash-exp')

        response = model.generate_content(
            "Describe a cute yellow duckling in a pond. Be brief."
        )

        print(f"✅ API working!")
        print(f"   Response: {response.text[:200]}...")

        # Check available models
        print("\n📋 Available models:")
        for m in genai.list_models():
            if "generateContent" in [method.name for method in m.supported_generation_methods]:
                print(f"   • {m.name}")

    except Exception as e:
        print(f"❌ API error: {e}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_nano_banana()
    else:
        process_all_keyframes()
