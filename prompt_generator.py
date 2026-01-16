"""
Prompt Generator - Keyframe'lerden Otomatik Prompt Üretimi

Her segment için:
1. Start frame'i analiz et
2. End frame'i analiz et
3. Aradaki hareketi/değişimi tespit et
4. Hailuo için optimized prompt üret

Kullanım:
    python prompt_generator.py
"""

import json
import base64
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional


@dataclass
class SegmentPrompt:
    """Bir segment için üretilen prompt."""
    segment_id: str
    scene_description: str
    motion_description: str
    camera_movement: str
    full_prompt: str
    character_lock: Dict[str, str]
    duration: int


# Karakter tanımları (immutable)
CHARACTER_DEFINITIONS = {
    "mother_duck": "Large white duck with plump rounded body, grey-white head feathers, large purple eyes, orange-yellow beak, wearing light blue wide-brim sun hat with yellow ribbon band, red polka-dot bandana neckerchief around neck",

    "duckling": "Tiny yellow-orange duckling with oversized round head, large green eyes with pink/mauve eye shadow markings, small red beak, yellow feather tuft on top of head, small orange webbed feet, cute chubby body",

    "baby_human": "Chubby animated baby with large round head, big green eyes, brown hair tuft, pink skin, wearing pink swim shorts with cyan/turquoise waistband"
}

# Ortam tanımları
ENVIRONMENT_DEFINITIONS = {
    "pond": "Tranquil pond with reflective green-tinted water, green lily pads with purple-pink lotus flowers, brown cattails/reeds around edges, rolling green hills background, rounded stylized green trees, bright blue sky with fluffy white clouds",

    "playground": "Outdoor playground area with pink inflatable water slide with green trim, pink/yellow beach umbrella, bouncy pink surface, colorful swim ring",

    "sky": "Bright blue sky with fluffy white clouds, soft gradient lighting"
}

# Global stil
GLOBAL_STYLE = "3D CGI animation, Pixar/Illumination style, soft glossy textures, vibrant saturated colors, child-friendly aesthetic, soft ambient lighting with gentle shadows"

# Kamera hareketleri
CAMERA_MOVEMENTS = {
    "static": "[Static shot]",
    "push_in": "[Push in]",
    "pull_back": "[Pull back]",
    "pan_left": "[Pan left]",
    "pan_right": "[Pan right]",
    "crane_up": "[Crane up]",
    "crane_down": "[Crane down]",
    "track_left": "[Track left]",
    "track_right": "[Track right]",
    "follow": "[Follow shot]"
}


# Sahne bazlı içerik şablonları (orijinal analize dayalı)
SCENE_TEMPLATES = {
    1: {
        "name": "Pond Introduction",
        "environment": "pond",
        "characters": ["duckling"],
        "base_description": "A tiny yellow duckling swims happily in a tranquil pond with pink dolphin fountain spraying water in background",
        "sub_actions": {
            "a": "Duckling enters frame from left, swimming forward",
            "b": "Duckling continues swimming, explores lily pads",
            "c": "Duckling looks around curiously, splashes playfully",
            "d": "Duckling swims toward fountain, water spray visible",
            "e": "Duckling reaches center of pond, looks up at sky"
        },
        "camera_sequence": ["push_in", "pan_right", "static", "follow", "crane_up"]
    },
    2: {
        "name": "Mother Duck Appears",
        "environment": "pond",
        "characters": ["mother_duck", "duckling"],
        "base_description": "Mother duck with blue sun hat and red bandana swims gracefully with her duckling following",
        "sub_actions": {
            "a": "Mother duck enters from right, duckling notices",
            "b": "Duckling swims toward mother, reunion moment",
            "c": "Mother and duckling swim together side by side",
            "d": "More ducklings join, family group forms",
            "e": "Family swims together in formation toward camera"
        },
        "camera_sequence": ["pan_left", "push_in", "follow", "pull_back", "static"]
    },
    3: {
        "name": "Ducklings Spread Out",
        "environment": "pond",
        "characters": ["mother_duck", "duckling"],
        "base_description": "Multiple ducklings spread out in different directions across the pond while mother watches",
        "sub_actions": {
            "single": "Three ducklings swim in different directions, creating ripples, mother duck watches from distance"
        },
        "camera_sequence": ["crane_up"],
        "importance": "critical",
        "narrative_note": "FORESHADOWING: Ducklings becoming independent, sets up later separation"
    },
    4: {
        "name": "Playground Bouncing",
        "environment": "playground",
        "characters": ["duckling"],
        "base_description": "Ducklings bounce joyfully on pink inflatable surface",
        "sub_actions": {
            "a": "Two ducklings land on bouncy surface, start bouncing",
            "b": "Ducklings bounce higher, wings spread with joy",
            "c": "Peak bouncing moment, ducklings mid-air with happy expressions"
        },
        "camera_sequence": ["static", "crane_up", "follow"]
    },
    5: {
        "name": "Water Slide Fun",
        "environment": "playground",
        "characters": ["duckling", "baby_human"],
        "base_description": "Ducklings slide down pink water slide while baby watches excitedly",
        "sub_actions": {
            "a": "Duckling at top of slide, ready to go, baby claps below",
            "b": "Duckling slides down head-first, splash at bottom, baby laughs"
        },
        "camera_sequence": ["static", "follow"]
    },
    6: {
        "name": "Beach Ball and Bucket",
        "environment": "pond",
        "characters": ["duckling"],
        "base_description": "Duckling plays with colorful beach ball near yellow bucket",
        "sub_actions": {
            "a": "Duckling bats at colorful beach ball floating on water, playful energy",
            "b": "Duckling swims toward yellow bucket, curious expression, enters bucket to hide"
        },
        "camera_sequence": ["follow", "push_in"],
        "importance": "critical",
        "narrative_note": "SETUP: Bucket becomes hiding spot, leads to mother searching"
    },
    7: {
        "name": "Mother Searching",
        "environment": "pond",
        "characters": ["mother_duck"],
        "base_description": "Mother duck searches worriedly for her missing duckling",
        "sub_actions": {
            "a": "Mother duck looks left and right with worried expression, calling out",
            "b": "Mother swims through reeds searching, concern on face"
        },
        "camera_sequence": ["pan_left", "follow"],
        "importance": "critical",
        "narrative_note": "EMOTIONAL PEAK: Worry and tension, payoff for previous separation"
    },
    8: {
        "name": "Happy Reunion / Finale",
        "environment": "pond",
        "characters": ["mother_duck", "duckling", "baby_human"],
        "base_description": "Happy reunion as everyone comes together for joyful ending",
        "sub_actions": {
            "single": "Mother duck, ducklings, and baby all together in pond, smiling, aerial view pulling back to show entire scene"
        },
        "camera_sequence": ["pull_back"],
        "importance": "critical",
        "narrative_note": "RESOLUTION: Happy ending, family reunited"
    }
}


def generate_prompt_for_segment(segment_id: str, segment_data: dict) -> SegmentPrompt:
    """
    Bir segment için detaylı prompt üret.

    Args:
        segment_id: "1a", "1b", "3", etc.
        segment_data: segment-plan-auto.json'dan gelen veri

    Returns:
        SegmentPrompt object
    """
    source_scene = segment_data["source_scene"]
    duration = segment_data["output_duration"]

    # Sahne şablonunu al
    template = SCENE_TEMPLATES.get(source_scene, {})

    # Sub-action belirle (segment_id: "1a", "1b", "3", etc.)
    segment_id_str = str(segment_id)
    if len(segment_id_str) > 1 and segment_id_str[-1].isalpha():
        sub_key = segment_id_str[-1]  # "a", "b", "c", etc.
    else:
        sub_key = "single"

    # Temel açıklama
    base_desc = template.get("base_description", "Scene description")

    # Sub-action açıklaması
    sub_actions = template.get("sub_actions", {})
    action_desc = sub_actions.get(sub_key, sub_actions.get("single", "Continuous action"))

    # Kamera hareketi
    camera_seq = template.get("camera_sequence", ["static"])
    if len(sub_key) == 1 and sub_key.isalpha():
        cam_idx = ord(sub_key) - ord('a')
    else:
        cam_idx = 0
    camera = CAMERA_MOVEMENTS.get(
        camera_seq[cam_idx] if cam_idx < len(camera_seq) else "static",
        "[Static shot]"
    )

    # Ortam
    env_key = template.get("environment", "pond")
    environment = ENVIRONMENT_DEFINITIONS.get(env_key, "")

    # Karakterler
    char_keys = template.get("characters", ["duckling"])
    characters = {k: CHARACTER_DEFINITIONS[k] for k in char_keys if k in CHARACTER_DEFINITIONS}

    # Karakter açıklamaları
    char_descriptions = []
    for char_key in char_keys:
        if char_key == "duckling":
            char_descriptions.append("A tiny yellow duckling with large green eyes, pink eye markings, red beak, and yellow head tuft")
        elif char_key == "mother_duck":
            char_descriptions.append("A large white mother duck wearing a light blue sun hat with yellow ribbon and red polka-dot bandana")
        elif char_key == "baby_human":
            char_descriptions.append("A chubby animated baby with green eyes and pink swim shorts")

    # Full prompt oluştur
    prompt_parts = [
        camera,
        base_desc + ".",
        action_desc + ".",
        " ".join(char_descriptions) + ".",
        environment + ".",
        GLOBAL_STYLE + "."
    ]

    full_prompt = " ".join(prompt_parts)

    # Max 2000 karakter (Hailuo limiti)
    if len(full_prompt) > 1900:
        full_prompt = full_prompt[:1900] + "..."

    return SegmentPrompt(
        segment_id=segment_id,
        scene_description=base_desc,
        motion_description=action_desc,
        camera_movement=camera,
        full_prompt=full_prompt,
        character_lock=characters,
        duration=duration
    )


def generate_all_prompts(segment_plan_path: str) -> Dict:
    """
    Tüm segmentler için prompt üret.

    Returns:
        Hailuo-ready JSON format
    """
    with open(segment_plan_path) as f:
        plan = json.load(f)

    output = {
        "project": "5 Little Ducklings Recreation - Full Length",
        "target_platform": "Hailuo AI (MiniMax)",
        "source_video_duration": plan["original_duration"],
        "output_duration": plan["planned_duration"],
        "segment_count": plan["segment_count"],

        "video_settings": {
            "fps": 24,
            "aspect_ratio": "16:9",
            "resolution": "1080p"
        },

        "global_style_prompt": GLOBAL_STYLE,
        "character_lock": CHARACTER_DEFINITIONS,
        "environment_lock": ENVIRONMENT_DEFINITIONS,

        "segments": []
    }

    print(f"\n{'='*60}")
    print("📝 Prompt Generation")
    print(f"{'='*60}")

    for seg_data in plan["segments"]:
        segment_id = seg_data["segment_id"]

        prompt = generate_prompt_for_segment(segment_id, seg_data)

        segment_output = {
            "segment_id": segment_id,
            "source_scene": seg_data["source_scene"],
            "source_time": seg_data["source_time"],
            "duration": prompt.duration,
            "start_frame": seg_data["keyframe_start"],
            "end_frame": seg_data["keyframe_end"],
            "camera": prompt.camera_movement,
            "scene": prompt.scene_description,
            "action": prompt.motion_description,
            "prompt": prompt.full_prompt
        }

        # Narrative note varsa ekle
        template = SCENE_TEMPLATES.get(seg_data["source_scene"], {})
        if "narrative_note" in template:
            segment_output["narrative_note"] = template["narrative_note"]

        output["segments"].append(segment_output)
        print(f"  ✅ Segment {segment_id}: {prompt.scene_description[:40]}...")

    # Quality checklist
    output["quality_checklist"] = [
        "Mother duck MUST have blue hat with yellow ribbon",
        "Mother duck MUST have red polka-dot bandana",
        "Ducklings MUST have green eyes (not blue or black)",
        "Ducklings MUST have red beak (not orange or yellow)",
        "Ducklings MUST have yellow tuft on head",
        "Baby MUST have pink shorts with cyan band",
        "Water MUST be green-tinted with reflections",
        "NO freeze frames at segment boundaries",
        "Motion MUST be continuous through entire segment"
    ]

    # Transition strategy
    output["transition_strategy"] = {
        "method": "Crossfade",
        "duration": 0.5,
        "note": "End frame of segment N should visually match start frame of segment N+1"
    }

    return output


# Main
if __name__ == "__main__":
    BASE_DIR = Path(__file__).parent
    PLAN_FILE = BASE_DIR / "segment-plan-auto.json"
    OUTPUT_FILE = BASE_DIR / "hailuo-prompts-full.json"

    # Generate prompts
    result = generate_all_prompts(str(PLAN_FILE))

    # Save
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Saved: {OUTPUT_FILE}")
    print(f"📊 {result['segment_count']} segments")
    print(f"⏱️  {result['output_duration']} seconds total")
