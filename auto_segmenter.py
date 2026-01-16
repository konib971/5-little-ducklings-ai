"""
Auto Segmenter
Orijinal video süresine göre otomatik segment planı oluşturur.

Prensip: Orijinal süre = Çıktı süresi
- 130 saniyelik video → 130 saniyelik çıktı
- Detay kaybı yok
- Orijinale sadık kalınır

Hailuo API Limitleri:
- Minimum: 5 saniye
- Maximum: 10 saniye (bazı modellerde 6)
- Önerilen: 6 saniye (en stabil)
"""

import json
import math
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class SceneDefinition:
    """Orijinal videodaki bir sahne."""
    scene_id: int
    name: str
    start_time: float  # saniye
    end_time: float    # saniye
    description: str
    characters: List[str]
    location: str
    mood: str
    key_events: List[str] = None

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass
class SegmentPlan:
    """Üretilecek bir video segmenti."""
    segment_id: str  # "1", "1a", "1b" gibi
    scene_id: int
    start_time: float
    end_time: float
    duration: int  # 6 veya 10
    prompt: str
    start_frame_time: float
    end_frame_time: float

    @property
    def keyframe_filename_start(self) -> str:
        return f"scene{self.segment_id}_start.jpg"

    @property
    def keyframe_filename_end(self) -> str:
        return f"scene{self.segment_id}_end.jpg"


class AutoSegmenter:
    """
    Orijinal video süresine göre otomatik segment planı oluşturur.
    """

    def __init__(
        self,
        original_duration: float,
        preferred_segment_duration: int = 6,
        max_segment_duration: int = 10,
        min_segment_duration: int = 5
    ):
        self.original_duration = original_duration
        self.preferred_duration = preferred_segment_duration
        self.max_duration = max_segment_duration
        self.min_duration = min_segment_duration

    def calculate_segments_for_scene(self, scene: SceneDefinition) -> List[dict]:
        """
        Bir sahne için gerekli segment sayısını ve sürelerini hesapla.

        Örnek:
        - 20 saniyelik sahne → 3x6sn + 1x2sn? Hayır!
        - 20 saniyelik sahne → 2x10sn = 20sn ✓
        - 25 saniyelik sahne → 2x10sn + 1x5sn = 25sn ✓
        - 8 saniyelik sahne → 1x8sn? Hayır, 6 veya 10 kullan
        - 8 saniyelik sahne → 1x6sn (2sn kayıp) veya overlap ile çöz
        """
        duration = scene.duration
        segments = []

        if duration <= self.max_duration:
            # Tek segment yeterli
            # En yakın desteklenen süreye yuvarla (6 veya 10)
            if duration <= 6:
                seg_duration = 6
            elif duration <= 8:
                seg_duration = 6  # 6'ya yakın
            else:
                seg_duration = 10

            segments.append({
                "duration": seg_duration,
                "start_offset": 0,
                "end_offset": duration,
                "sub_id": None
            })
        else:
            # Birden fazla segment gerekli
            # Strateji: Mümkün olduğunca 6sn kullan, gerekirse 10sn

            remaining = duration
            sub_index = 0
            current_offset = 0

            while remaining > 0:
                if remaining <= self.max_duration:
                    # Son segment
                    if remaining <= 6:
                        seg_duration = 6
                    else:
                        seg_duration = 10

                    segments.append({
                        "duration": seg_duration,
                        "start_offset": current_offset,
                        "end_offset": current_offset + min(remaining, seg_duration),
                        "sub_id": chr(97 + sub_index) if len(segments) > 0 or remaining != duration else None
                    })
                    break
                else:
                    # Ortadaki segment - preferred duration kullan
                    seg_duration = self.preferred_duration

                    segments.append({
                        "duration": seg_duration,
                        "start_offset": current_offset,
                        "end_offset": current_offset + seg_duration,
                        "sub_id": chr(97 + sub_index)  # a, b, c, ...
                    })

                    current_offset += seg_duration
                    remaining -= seg_duration
                    sub_index += 1

        return segments

    def create_full_plan(self, scenes: List[SceneDefinition]) -> dict:
        """
        Tüm sahneler için tam segment planı oluştur.
        """
        all_segments = []
        total_output_duration = 0

        for scene in scenes:
            scene_segments = self.calculate_segments_for_scene(scene)

            for seg in scene_segments:
                if seg["sub_id"]:
                    segment_id = f"{scene.scene_id}{seg['sub_id']}"
                else:
                    segment_id = str(scene.scene_id)

                all_segments.append({
                    "segment_id": segment_id,
                    "scene_id": scene.scene_id,
                    "scene_name": scene.name,
                    "duration": seg["duration"],
                    "original_start": scene.start_time + seg["start_offset"],
                    "original_end": scene.start_time + seg["end_offset"],
                    "characters": scene.characters,
                    "location": scene.location,
                    "mood": scene.mood,
                    "keyframe_start": f"scene{segment_id}_start.jpg",
                    "keyframe_end": f"scene{segment_id}_end.jpg"
                })

                total_output_duration += seg["duration"]

        # Özet
        return {
            "original_duration": self.original_duration,
            "output_duration": total_output_duration,
            "duration_difference": total_output_duration - self.original_duration,
            "duration_ratio": total_output_duration / self.original_duration,
            "total_segments": len(all_segments),
            "segments": all_segments,
            "estimated_cost": self._estimate_cost(all_segments),
            "estimated_generation_time": self._estimate_time(all_segments)
        }

    def _estimate_cost(self, segments: List[dict]) -> dict:
        """Tahmini maliyet hesapla (MiniMax fiyatları)."""
        # MiniMax fiyatları (yaklaşık):
        # - 6 saniye video: ~0.05-0.10 USD
        # - 10 saniye video: ~0.08-0.15 USD

        cost_6s = 0.07  # ortalama
        cost_10s = 0.12  # ortalama

        total = 0
        for seg in segments:
            if seg["duration"] <= 6:
                total += cost_6s
            else:
                total += cost_10s

        return {
            "estimated_usd": round(total, 2),
            "per_segment_avg": round(total / len(segments), 3) if segments else 0,
            "note": "MiniMax API fiyatları değişkenlik gösterebilir"
        }

    def _estimate_time(self, segments: List[dict]) -> dict:
        """Tahmini üretim süresi hesapla."""
        # Ortalama segment üretim süresi: 2-3 dakika
        avg_generation_time = 2.5  # dakika

        total_minutes = len(segments) * avg_generation_time

        return {
            "estimated_minutes": round(total_minutes),
            "estimated_hours": round(total_minutes / 60, 1),
            "note": "Paralel üretim ile azaltılabilir"
        }


def analyze_video_for_segmentation(analysis_file: str) -> List[SceneDefinition]:
    """
    Video analiz dosyasından sahne tanımlarını çıkar.
    """
    with open(analysis_file) as f:
        data = json.load(f)

    scenes = []
    scene_breakdown = data.get("scene_breakdown", {})

    for scene_key, scene_data in scene_breakdown.items():
        # Timestamp parse et: "0:25-0:55" → (25, 55)
        timestamp = scene_data.get("timestamp", "0:00-0:00")
        parts = timestamp.split("-")

        def parse_time(t: str) -> float:
            """'1:25' → 85.0 saniye"""
            if ":" in t:
                mins, secs = t.split(":")
                return int(mins) * 60 + int(secs)
            return float(t)

        start_time = parse_time(parts[0])
        end_time = parse_time(parts[1]) if len(parts) > 1 else start_time + 10

        # Scene ID'yi key'den çıkar: "scene_1" → 1
        scene_id = int(scene_key.replace("scene_", ""))

        scenes.append(SceneDefinition(
            scene_id=scene_id,
            name=scene_data.get("action", f"Scene {scene_id}"),
            start_time=start_time,
            end_time=end_time,
            description=scene_data.get("action", ""),
            characters=scene_data.get("characters", []),
            location=scene_data.get("location", ""),
            mood=scene_data.get("mood", ""),
            key_events=scene_data.get("key_events", [])
        ))

    # Sırala
    scenes.sort(key=lambda x: x.scene_id)

    return scenes


def print_segment_plan(plan: dict):
    """Segment planını güzel formatta yazdır."""
    print("=" * 70)
    print("📊 AUTO SEGMENT PLAN")
    print("=" * 70)

    print(f"\n⏱️  Orijinal Video Süresi: {plan['original_duration']} saniye")
    print(f"⏱️  Çıktı Video Süresi:    {plan['output_duration']} saniye")
    print(f"📈 Süre Oranı:            {plan['duration_ratio']:.1%}")
    print(f"🎬 Toplam Segment:        {plan['total_segments']}")

    cost = plan['estimated_cost']
    print(f"\n💰 Tahmini Maliyet:       ${cost['estimated_usd']} USD")
    print(f"   (Segment başına:       ${cost['per_segment_avg']})")

    time = plan['estimated_generation_time']
    print(f"\n⏳ Tahmini Üretim Süresi: {time['estimated_minutes']} dakika (~{time['estimated_hours']} saat)")

    print("\n" + "-" * 70)
    print("SEGMENT DETAYLARI:")
    print("-" * 70)
    print(f"{'ID':<6} {'Sahne':<30} {'Süre':<8} {'Orijinal Zaman':<15}")
    print("-" * 70)

    for seg in plan['segments']:
        orig_time = f"{seg['original_start']:.0f}s - {seg['original_end']:.0f}s"
        print(f"{seg['segment_id']:<6} {seg['scene_name'][:28]:<30} {seg['duration']}s{'':<5} {orig_time:<15}")

    print("-" * 70)

    # Keyframe listesi
    print("\n📸 GEREKLİ KEYFRAME'LER:")
    for seg in plan['segments']:
        print(f"   • {seg['keyframe_start']}")
        print(f"   • {seg['keyframe_end']}")


# Test
if __name__ == "__main__":
    BASE_DIR = Path(__file__).parent
    ANALYSIS_FILE = BASE_DIR / "5-little-ducklings-analysis.json"

    # Analiz dosyasından sahneleri çıkar
    scenes = analyze_video_for_segmentation(str(ANALYSIS_FILE))

    print(f"📋 {len(scenes)} sahne bulundu\n")
    for scene in scenes:
        print(f"  Scene {scene.scene_id}: {scene.name[:40]}... ({scene.duration:.0f}s)")

    # Orijinal video süresi
    with open(ANALYSIS_FILE) as f:
        data = json.load(f)

    duration_str = data["video_info"]["duration"]  # "2:15 (135 seconds)"
    original_duration = 135  # saniye

    # Auto segmenter
    segmenter = AutoSegmenter(original_duration=original_duration)
    plan = segmenter.create_full_plan(scenes)

    print_segment_plan(plan)

    # JSON olarak kaydet
    output_file = BASE_DIR / "auto_segment_plan.json"
    with open(output_file, "w") as f:
        json.dump(plan, f, indent=2)
    print(f"\n✅ Plan kaydedildi: {output_file}")
