"""
Video Segmenter - Otomatik Segment Planlayıcı

Orijinal video süresine sadık kalarak segment planı oluşturur.
Kural: Orijinal süre ≈ Çıktı süresi

Hailuo API Limitleri:
- Minimum: 5 saniye
- Maximum: 10 saniye
- Önerilen: 6 saniye (en stabil)

Kullanım:
    from video_segmenter import VideoSegmenter

    segmenter = VideoSegmenter("video.mp4")
    segments = segmenter.create_segment_plan()
"""

import subprocess
import json
import math
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum


class SegmentDuration(Enum):
    """Hailuo desteklediği süreler."""
    SHORT = 5
    STANDARD = 6
    LONG = 10


@dataclass
class SceneInfo:
    """Orijinal videodaki bir sahne."""
    scene_id: int
    start_time: float  # saniye
    end_time: float    # saniye
    description: str
    importance: str = "normal"  # "critical", "normal", "transition"
    characters: List[str] = field(default_factory=list)
    action_density: str = "medium"  # "low", "medium", "high"

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass
class SegmentPlan:
    """Üretilecek bir video segmenti."""
    segment_id: str  # "1", "2a", "2b", etc.
    source_scene: int
    start_time: float
    end_time: float
    duration: int  # 5, 6, or 10
    keyframe_start: str  # frame dosya adı
    keyframe_end: str
    prompt: str = ""

    @property
    def source_duration(self) -> float:
        return self.end_time - self.start_time


class VideoSegmenter:
    """
    Orijinal videoyu analiz edip segment planı oluşturur.

    Strateji:
    1. Video süresini al
    2. Sahneleri tespit et (manuel veya otomatik)
    3. Her sahneyi Hailuo limitlerine göre böl
    4. Toplam süre ≈ orijinal süre olacak şekilde ayarla
    """

    def __init__(self, video_path: str, target_duration_ratio: float = 1.0):
        """
        Args:
            video_path: Orijinal video dosyası
            target_duration_ratio: Hedef süre oranı (1.0 = orijinal, 0.8 = %80)
        """
        self.video_path = Path(video_path)
        self.target_ratio = target_duration_ratio
        self.original_duration = self._get_video_duration()
        self.target_duration = self.original_duration * target_duration_ratio
        self.scenes: List[SceneInfo] = []
        self.segments: List[SegmentPlan] = []

    def _get_video_duration(self) -> float:
        """Video süresini ffprobe ile al."""
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(self.video_path)
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return float(result.stdout.strip())
        except:
            print(f"⚠️ Video süresi alınamadı, manuel giriş gerekli")
            return 0

    def add_scene(self, scene: SceneInfo):
        """Sahne ekle."""
        self.scenes.append(scene)

    def load_scenes_from_json(self, json_path: str):
        """JSON'dan sahneleri yükle."""
        with open(json_path) as f:
            data = json.load(f)

        if "scene_breakdown" in data:
            for scene_key, scene_data in data["scene_breakdown"].items():
                # Timestamp parse: "0:25-0:55" -> (25, 55)
                timestamp = scene_data.get("timestamp", "0:00-0:00")
                start_str, end_str = timestamp.split("-")

                def parse_time(t: str) -> float:
                    parts = t.split(":")
                    if len(parts) == 2:
                        return int(parts[0]) * 60 + int(parts[1])
                    return 0

                scene_id = int(scene_key.replace("scene_", ""))

                self.scenes.append(SceneInfo(
                    scene_id=scene_id,
                    start_time=parse_time(start_str),
                    end_time=parse_time(end_str),
                    description=scene_data.get("action", ""),
                    characters=scene_data.get("characters", []),
                    importance="critical" if "emotional_beat" in scene_data or "foreshadowing" in scene_data else "normal"
                ))

        # Süreye göre sırala
        self.scenes.sort(key=lambda s: s.start_time)

    def _calculate_optimal_segments(self, scene: SceneInfo) -> List[Dict]:
        """
        Bir sahne için optimal segment sayısı ve sürelerini hesapla.

        Kurallar:
        1. Orijinal sahne süresi korunmalı (±%10)
        2. Her segment 5-10 saniye arası
        3. Kritik sahneler 10 saniye tercih edilir
        4. Yüksek aksiyon sahneleri daha kısa segmentlere bölünür
        """
        scene_duration = scene.duration
        segments = []

        if scene_duration <= 6:
            # Kısa sahne - tek segment
            segments.append({
                "duration": max(5, min(6, round(scene_duration))),
                "type": "single"
            })
        elif scene_duration <= 10:
            # Orta sahne - tek uzun segment veya iki kısa
            if scene.importance == "critical":
                segments.append({"duration": 10, "type": "single_long"})
            else:
                segments.append({"duration": 6, "type": "single"})
        elif scene_duration <= 16:
            # İki segmente böl
            if scene.importance == "critical":
                # 10 + 6 veya 10 + 5
                segments.append({"duration": 10, "type": "first"})
                remaining = scene_duration - 10
                segments.append({"duration": max(5, min(6, round(remaining))), "type": "second"})
            else:
                # 6 + 6 veya 6 + 5
                half = scene_duration / 2
                segments.append({"duration": 6, "type": "first"})
                segments.append({"duration": max(5, min(6, round(half))), "type": "second"})
        elif scene_duration <= 22:
            # Üç segmente böl
            third = scene_duration / 3
            for i in range(3):
                dur = 6 if scene.action_density == "high" else max(5, min(10, round(third)))
                segments.append({"duration": dur, "type": f"part_{i+1}"})
        else:
            # Çok uzun sahne - 6'şar saniyelik segmentlere böl
            num_segments = math.ceil(scene_duration / 6)
            for i in range(num_segments):
                segments.append({"duration": 6, "type": f"part_{i+1}"})

        return segments

    def create_segment_plan(self) -> List[SegmentPlan]:
        """Tüm sahneler için segment planı oluştur."""
        if not self.scenes:
            raise ValueError("Önce sahneleri ekle: add_scene() veya load_scenes_from_json()")

        self.segments = []
        segment_counter = 1

        print(f"\n{'='*60}")
        print(f"📐 Segment Planlama")
        print(f"{'='*60}")
        print(f"📹 Orijinal süre: {self.original_duration:.1f} saniye")
        print(f"🎯 Hedef süre: {self.target_duration:.1f} saniye")
        print(f"📊 Sahne sayısı: {len(self.scenes)}")
        print()

        total_planned_duration = 0

        for scene in self.scenes:
            optimal_segments = self._calculate_optimal_segments(scene)

            print(f"Scene {scene.scene_id}: {scene.duration:.1f}s → ", end="")

            if len(optimal_segments) == 1:
                # Tek segment
                seg = optimal_segments[0]
                segment_id = str(segment_counter)

                self.segments.append(SegmentPlan(
                    segment_id=segment_id,
                    source_scene=scene.scene_id,
                    start_time=scene.start_time,
                    end_time=scene.end_time,
                    duration=seg["duration"],
                    keyframe_start=f"scene{segment_counter}_start.jpg",
                    keyframe_end=f"scene{segment_counter}_end.jpg"
                ))

                total_planned_duration += seg["duration"]
                print(f"[{seg['duration']}s]")
                segment_counter += 1

            else:
                # Birden fazla segment
                sub_labels = "abcdefghij"
                time_per_segment = scene.duration / len(optimal_segments)
                current_time = scene.start_time

                sub_durations = []
                for i, seg in enumerate(optimal_segments):
                    sub_id = f"{segment_counter}{sub_labels[i]}"
                    seg_start = current_time
                    seg_end = current_time + time_per_segment

                    self.segments.append(SegmentPlan(
                        segment_id=sub_id,
                        source_scene=scene.scene_id,
                        start_time=seg_start,
                        end_time=seg_end,
                        duration=seg["duration"],
                        keyframe_start=f"scene{sub_id}_start.jpg",
                        keyframe_end=f"scene{sub_id}_end.jpg"
                    ))

                    current_time = seg_end
                    total_planned_duration += seg["duration"]
                    sub_durations.append(f"{seg['duration']}s")

                print(f"[{' + '.join(sub_durations)}]")
                segment_counter += 1

        # Özet
        print()
        print(f"{'='*60}")
        print(f"📊 ÖZET")
        print(f"{'='*60}")
        print(f"📦 Toplam segment: {len(self.segments)}")
        print(f"⏱️  Planlanan süre: {total_planned_duration} saniye")
        print(f"📹 Orijinal süre: {self.original_duration:.1f} saniye")

        ratio = total_planned_duration / self.original_duration if self.original_duration > 0 else 0
        print(f"📏 Oran: {ratio:.1%}")

        if ratio < 0.9:
            print(f"⚠️  Süre çok kısa! Segment sürelerini artır.")
        elif ratio > 1.1:
            print(f"⚠️  Süre çok uzun! Segment sayısını azalt.")
        else:
            print(f"✅ Süre uygun!")

        return self.segments

    def export_segment_plan(self, output_path: str):
        """Segment planını JSON olarak kaydet."""
        plan = {
            "source_video": str(self.video_path),
            "original_duration": self.original_duration,
            "planned_duration": sum(s.duration for s in self.segments),
            "segment_count": len(self.segments),
            "segments": []
        }

        for seg in self.segments:
            plan["segments"].append({
                "segment_id": seg.segment_id,
                "source_scene": seg.source_scene,
                "source_time": f"{seg.start_time:.1f}s - {seg.end_time:.1f}s",
                "output_duration": seg.duration,
                "keyframe_start": seg.keyframe_start,
                "keyframe_end": seg.keyframe_end,
                "prompt": seg.prompt
            })

        with open(output_path, "w") as f:
            json.dump(plan, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Plan kaydedildi: {output_path}")
        return plan

    def extract_keyframes(self, output_dir: str):
        """Tüm segmentler için keyframe'leri çıkar."""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)

        print(f"\n{'='*60}")
        print(f"🖼️  Keyframe Çıkarma")
        print(f"{'='*60}")

        extracted_count = 0
        failed = []

        for seg in self.segments:
            start_file = output_path / seg.keyframe_start
            end_file = output_path / seg.keyframe_end

            # Start frame
            cmd_start = [
                "ffmpeg", "-y", "-ss", str(seg.start_time),
                "-i", str(self.video_path),
                "-frames:v", "1", "-q:v", "2",
                str(start_file)
            ]

            # End frame - video sonuna çok yakınsa, biraz önce al
            end_time = seg.end_time - 0.1
            if end_time >= self.original_duration:
                end_time = self.original_duration - 0.1

            cmd_end = [
                "ffmpeg", "-y", "-ss", str(end_time),
                "-i", str(self.video_path),
                "-frames:v", "1", "-q:v", "2",
                str(end_file)
            ]

            subprocess.run(cmd_start, capture_output=True)
            subprocess.run(cmd_end, capture_output=True)

            # Doğrulama - dosyalar oluştu mu?
            start_ok = start_file.exists() and start_file.stat().st_size > 1000
            end_ok = end_file.exists() and end_file.stat().st_size > 1000

            if start_ok and end_ok:
                print(f"  ✅ Segment {seg.segment_id}: {seg.keyframe_start}, {seg.keyframe_end}")
                extracted_count += 2
            else:
                if not start_ok:
                    failed.append(seg.keyframe_start)
                    print(f"  ❌ FAILED: {seg.keyframe_start}")
                if not end_ok:
                    failed.append(seg.keyframe_end)
                    print(f"  ❌ FAILED: {seg.keyframe_end}")

        print(f"\n{'='*60}")
        print(f"📊 Keyframe Extraction Report")
        print(f"{'='*60}")
        print(f"✅ Extracted: {extracted_count}/{len(self.segments) * 2}")

        if failed:
            print(f"❌ Failed: {len(failed)}")
            for f in failed:
                print(f"   • {f}")
            return False
        else:
            print(f"✅ All keyframes extracted successfully!")
            return True

    def validate_keyframes(self, keyframes_dir: str) -> dict:
        """
        Tüm keyframe'lerin varlığını ve geçerliliğini kontrol et.

        Returns:
            dict with 'valid', 'missing', 'corrupt' keys
        """
        keyframes_path = Path(keyframes_dir)

        if not keyframes_path.exists():
            return {"valid": False, "missing": ["directory"], "corrupt": []}

        missing = []
        corrupt = []

        for seg in self.segments:
            start_file = keyframes_path / seg.keyframe_start
            end_file = keyframes_path / seg.keyframe_end

            # Check start frame
            if not start_file.exists():
                missing.append(seg.keyframe_start)
            elif start_file.stat().st_size < 1000:  # Less than 1KB = corrupt
                corrupt.append(seg.keyframe_start)

            # Check end frame
            if not end_file.exists():
                missing.append(seg.keyframe_end)
            elif end_file.stat().st_size < 1000:
                corrupt.append(seg.keyframe_end)

        is_valid = len(missing) == 0 and len(corrupt) == 0

        return {
            "valid": is_valid,
            "total_expected": len(self.segments) * 2,
            "missing": missing,
            "corrupt": corrupt
        }


def calculate_segments_for_duration(total_seconds: float, prefer_long: bool = False) -> List[int]:
    """
    Verilen süre için optimal segment sürelerini hesapla.

    Args:
        total_seconds: Toplam hedef süre
        prefer_long: True ise 10 saniyelik segmentleri tercih et

    Returns:
        Segment sürelerinin listesi [6, 6, 10, 6, ...]
    """
    if prefer_long:
        # Önce 10'larla doldur, kalanı 6 veya 5 ile
        num_long = int(total_seconds // 10)
        remaining = total_seconds - (num_long * 10)

        segments = [10] * num_long

        while remaining >= 5:
            if remaining >= 6:
                segments.append(6)
                remaining -= 6
            else:
                segments.append(5)
                remaining -= 5
    else:
        # Önce 6'larla doldur
        num_standard = int(total_seconds // 6)
        remaining = total_seconds - (num_standard * 6)

        segments = [6] * num_standard

        if remaining >= 5:
            segments.append(int(remaining))
        elif remaining > 0 and segments:
            # Kalan süreyi son segmente ekle (max 10)
            segments[-1] = min(10, segments[-1] + int(remaining))

    return segments


# Test
if __name__ == "__main__":
    # Örnek: 135 saniyelik video için segment planı
    print("Test: 135 saniyelik video için segment planı")
    print("-" * 40)

    segments = calculate_segments_for_duration(135)
    print(f"Segments: {segments}")
    print(f"Toplam: {sum(segments)} saniye")
    print(f"Segment sayısı: {len(segments)}")

    print("\n" + "-" * 40)
    print("Test: 135 saniye, uzun segmentler tercih")
    segments_long = calculate_segments_for_duration(135, prefer_long=True)
    print(f"Segments: {segments_long}")
    print(f"Toplam: {sum(segments_long)} saniye")
    print(f"Segment sayısı: {len(segments_long)}")
