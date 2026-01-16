"""
Narrative Flow Validator
Segment akışının mantıksal tutarlılığını kontrol eder.

Her sahnenin:
1. Önceki sahnelerle sebep-sonuç ilişkisi var mı?
2. Foreshadowing (önceden ipucu) gerekli mi ve var mı?
3. Karakter durumları tutarlı mı?
4. Emotional arc mantıklı mı?
"""

import json
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class NarrativeElement(Enum):
    SETUP = "setup"           # Bir şeyi tanıtma/kurma
    PAYOFF = "payoff"         # Kurulan şeyin sonucu
    FORESHADOW = "foreshadow" # İpucu verme
    RESOLUTION = "resolution" # Çözüm


@dataclass
class NarrativeRule:
    """Bir hikaye kuralı."""
    name: str
    requires_setup: Optional[str] = None  # Bu sahne için önce hangi setup gerekli
    provides_setup: Optional[str] = None  # Bu sahne neyin setup'ı
    emotion_requires: Optional[str] = None  # Bu duygu için önce ne olmalı
    characters_must_be: Optional[dict] = None  # Karakterlerin durumu


# Orijinal videodaki hikaye yapısı
ORIGINAL_STORY_STRUCTURE = {
    "acts": {
        "act_1_setup": {
            "description": "Tanışma ve mutlu aile",
            "segments": [1, 2, 3],
            "emotion": "happy, peaceful",
            "establishes": ["pond_environment", "mother_duckling_bond", "multiple_ducklings"]
        },
        "act_2_adventure": {
            "description": "Yavrular maceraya atılıyor",
            "segments": [4, 5, 6],
            "emotion": "playful, exciting",
            "establishes": ["ducklings_independence", "hiding_spot_bucket"],
            "requires": ["mother_duckling_bond"]  # Anne-yavru bağı kurulmuş olmalı
        },
        "act_3_tension": {
            "description": "Anne yavrularını arıyor",
            "segments": [7],
            "emotion": "worried, tense",
            "requires": ["ducklings_independence", "hiding_spot_bucket"],  # Yavrular bağımsız hareket etmeli
            "payoff_for": ["hiding_spot_bucket"]
        },
        "act_4_resolution": {
            "description": "Mutlu son",
            "segments": [8, 9, 10],
            "emotion": "joyful, triumphant",
            "requires": ["act_3_tension"]  # Gerilim olmalı ki çözüm anlamlı olsun
        }
    },

    "cause_effect_chains": [
        {
            "name": "hiding_payoff",
            "setup": {"segment": 6, "event": "duckling_plays_with_bucket"},
            "payoff": {"segment": 7, "event": "mother_searches_worried"},
            "description": "Yavru kovaya saklanıyor → Anne endişeyle arıyor"
        },
        {
            "name": "separation_reunion",
            "setup": {"segment": [3, 4, 5], "event": "ducklings_spread_out"},
            "payoff": {"segment": 8, "event": "happy_reunion"},
            "description": "Yavrular dağılıyor → Mutlu buluşma"
        }
    ],

    "foreshadowing_requirements": [
        {
            "payoff_segment": 7,
            "payoff_event": "mother_worried_searching",
            "required_foreshadowing": [
                {"segment": 3, "element": "ducklings_spread_different_directions"},
                {"segment": 5, "element": "ducklings_away_from_mother"},
                {"segment": 6, "element": "bucket_as_hiding_spot"}
            ],
            "minimum_required": 2  # En az 2 tanesi olmalı
        }
    ]
}


# Mevcut segment tanımları için beklenen özellikler
SEGMENT_REQUIREMENTS = {
    1: {
        "name": "Pond Introduction",
        "must_establish": ["pond_environment", "duckling_character"],
        "emotion": "peaceful, happy",
        "validates": lambda s: "pond" in s["prompt"].lower() and "duckling" in s["prompt"].lower()
    },
    2: {
        "name": "Mother Duck Appears",
        "must_establish": ["mother_duckling_bond"],
        "requires_prior": [],
        "emotion": "warm, family",
        "validates": lambda s: "mother" in s["prompt"].lower() and "duckling" in s["prompt"].lower()
    },
    3: {
        "name": "Multiple Ducklings Swimming",
        "must_establish": ["multiple_ducklings", "ducklings_independence"],
        "requires_prior": ["mother_duckling_bond"],
        "emotion": "playful",
        "key_narrative": "Yavrular farklı yönlere yüzüyor - ayrılmanın ilk ipucu",
        "validates": lambda s: "spread" in s["prompt"].lower() or "different directions" in s["prompt"].lower()
    },
    4: {
        "name": "Playground Bouncing",
        "must_establish": ["playground_area"],
        "emotion": "energetic, fun",
        "validates": lambda s: "bouncing" in s["prompt"].lower() or "bounce" in s["prompt"].lower()
    },
    5: {
        "name": "Water Slide Fun",
        "must_establish": ["baby_character", "ducklings_away_from_mother"],
        "emotion": "exciting",
        "key_narrative": "Yavrular anne olmadan eğleniyor - bağımsızlık",
        "validates": lambda s: "slide" in s["prompt"].lower()
    },
    6: {
        "name": "Beach Ball Play",
        "must_establish": ["hiding_potential"],  # Kova veya saklanma potansiyeli
        "emotion": "playful",
        "key_narrative": "FORESHADOWING: Saklanma oyunu için zemin hazırlıyor",
        "validates": lambda s: "ball" in s["prompt"].lower()
    },
    7: {
        "name": "Mother Searching",
        "must_establish": ["mother_searching"],  # Bu sahne "arama" kavramını kuruyor
        "requires_prior": ["ducklings_independence", "multiple_ducklings"],
        "emotion": "worried, tense",
        "key_narrative": "PAYOFF: Anne endişeli çünkü yavrular dağılmıştı (segment 3,5,6)",
        "validates": lambda s: "worried" in s["prompt"].lower() or "searching" in s["prompt"].lower(),
        "logic_check": "Yavrular daha önce anneden ayrılmış olmalı!"
    },
    8: {
        "name": "Happy Reunion",
        "must_establish": ["happy_reunion"],  # Bu sahne "buluşma" kavramını kuruyor
        "requires_prior": ["mother_searching"],  # Segment 7 olmalı
        "emotion": "joyful, relief",
        "key_narrative": "RESOLUTION: Arama sonrası buluşma - gerilim çözülüyor",
        "validates": lambda s: "happy" in s["prompt"].lower() or "together" in s["prompt"].lower()
    },
    9: {
        "name": "Flying Ducklings",
        "emotion": "triumphant, free",
        "validates": lambda s: "fly" in s["prompt"].lower() or "sky" in s["prompt"].lower()
    },
    10: {
        "name": "Final Aerial Shot",
        "requires_prior": ["happy_reunion"],
        "emotion": "peaceful, complete",
        "key_narrative": "Herkes bir arada - hikaye tamamlandı",
        "validates": lambda s: "aerial" in s["prompt"].lower() or "together" in s["prompt"].lower()
    }
}


class NarrativeValidator:
    def __init__(self, prompts_file: str):
        with open(prompts_file) as f:
            self.data = json.load(f)
        self.segments = {s["segment_id"]: s for s in self.data["segments"]}
        self.errors = []
        self.warnings = []
        self.established = set()  # Kurulmuş hikaye elementleri

    def validate_all(self) -> dict:
        """Tüm validasyonları çalıştır."""
        print("=" * 60)
        print("🎬 Narrative Flow Validator")
        print("=" * 60)

        # 1. Her segmentin kendi validasyonu
        self._validate_individual_segments()

        # 2. Sebep-sonuç zinciri kontrolü
        self._validate_cause_effect_chains()

        # 3. Foreshadowing kontrolü
        self._validate_foreshadowing()

        # 4. Emotional arc kontrolü
        self._validate_emotional_arc()

        # Sonuç raporu
        return self._generate_report()

    def _validate_individual_segments(self):
        """Her segmenti tek tek kontrol et."""
        print("\n📋 Segment Validasyonu:")

        for seg_id in sorted(self.segments.keys()):
            segment = self.segments[seg_id]
            req = SEGMENT_REQUIREMENTS.get(seg_id, {})

            print(f"\n  Segment {seg_id}: {req.get('name', segment.get('scene', 'Unknown'))}")

            # Prompt validasyonu
            if "validates" in req:
                if req["validates"](segment):
                    print(f"    ✅ Prompt içeriği uygun")
                else:
                    self.warnings.append(f"Segment {seg_id}: Prompt beklenen içeriği karşılamıyor")
                    print(f"    ⚠️ Prompt beklenen içeriği karşılamıyor")

            # Prior requirements
            if "requires_prior" in req:
                for prior in req["requires_prior"]:
                    if prior not in self.established:
                        self.errors.append(f"Segment {seg_id}: '{prior}' henüz kurulmamış!")
                        print(f"    ❌ HATA: '{prior}' önce kurulmalıydı!")

            # Bu segment ne kuruyor
            if "must_establish" in req:
                for est in req["must_establish"]:
                    self.established.add(est)
                    print(f"    📌 Kuruyor: {est}")

            # Key narrative note
            if "key_narrative" in req:
                print(f"    📖 {req['key_narrative']}")

    def _validate_cause_effect_chains(self):
        """Sebep-sonuç zincirlerini kontrol et."""
        print("\n\n🔗 Sebep-Sonuç Zinciri Kontrolü:")

        chains = ORIGINAL_STORY_STRUCTURE["cause_effect_chains"]
        for chain in chains:
            print(f"\n  {chain['name']}: {chain['description']}")

            # Setup var mı?
            setup_seg = chain["setup"]["segment"]
            if isinstance(setup_seg, list):
                setup_exists = any(s in self.segments for s in setup_seg)
                setup_seg_str = f"Segment {setup_seg}"
            else:
                setup_exists = setup_seg in self.segments
                setup_seg_str = f"Segment {setup_seg}"

            # Payoff var mı?
            payoff_seg = chain["payoff"]["segment"]
            payoff_exists = payoff_seg in self.segments

            if setup_exists and payoff_exists:
                print(f"    ✅ Setup ({setup_seg_str}) → Payoff (Segment {payoff_seg})")
            elif not setup_exists:
                self.errors.append(f"Sebep-sonuç hatası: '{chain['name']}' için setup eksik")
                print(f"    ❌ Setup eksik! {setup_seg_str} gerekli")
            elif not payoff_exists:
                self.errors.append(f"Sebep-sonuç hatası: '{chain['name']}' için payoff eksik")
                print(f"    ❌ Payoff eksik! Segment {payoff_seg} gerekli")

    def _validate_foreshadowing(self):
        """Foreshadowing kontrolü."""
        print("\n\n🔮 Foreshadowing Kontrolü:")

        for req in ORIGINAL_STORY_STRUCTURE["foreshadowing_requirements"]:
            payoff_seg = req["payoff_segment"]
            print(f"\n  Segment {payoff_seg} ({req['payoff_event']}) için:")

            found_count = 0
            for foreshadow in req["required_foreshadowing"]:
                seg = foreshadow["segment"]
                element = foreshadow["element"]

                if seg in self.segments:
                    # Prompt'ta ipucu var mı kontrol et
                    prompt = self.segments[seg]["prompt"].lower()

                    # Basit keyword kontrolü
                    keywords = element.replace("_", " ").split()
                    if any(kw in prompt for kw in keywords):
                        found_count += 1
                        print(f"    ✅ Segment {seg}: '{element}' ipucu mevcut")
                    else:
                        print(f"    ⚠️ Segment {seg}: '{element}' ipucu zayıf/eksik")
                else:
                    print(f"    ❌ Segment {seg} mevcut değil")

            min_req = req["minimum_required"]
            if found_count >= min_req:
                print(f"    ✅ Yeterli foreshadowing ({found_count}/{min_req})")
            else:
                self.errors.append(f"Segment {payoff_seg} için yetersiz foreshadowing ({found_count}/{min_req})")
                print(f"    ❌ Yetersiz foreshadowing! ({found_count}/{min_req} minimum)")

    def _validate_emotional_arc(self):
        """Duygusal yolculuk kontrolü."""
        print("\n\n💫 Emotional Arc Kontrolü:")

        expected_arc = ["peaceful", "playful", "exciting", "worried", "joyful"]
        actual_emotions = []

        emotion_keywords = {
            "peaceful": ["tranquil", "calm", "gentle", "peaceful"],
            "playful": ["playful", "play", "fun", "bounce"],
            "exciting": ["exciting", "slide", "splash", "energy"],
            "worried": ["worried", "searching", "concern", "looking for"],
            "joyful": ["happy", "joy", "together", "reunion", "celebration"]
        }

        for seg_id in sorted(self.segments.keys()):
            prompt = self.segments[seg_id]["prompt"].lower()
            detected_emotion = "unknown"

            for emotion, keywords in emotion_keywords.items():
                if any(kw in prompt for kw in keywords):
                    detected_emotion = emotion
                    break

            actual_emotions.append((seg_id, detected_emotion))
            req = SEGMENT_REQUIREMENTS.get(seg_id, {})
            expected = req.get("emotion", "any")

            if detected_emotion in expected or expected == "any":
                print(f"  Segment {seg_id}: {detected_emotion} ✅")
            else:
                print(f"  Segment {seg_id}: {detected_emotion} (beklenen: {expected}) ⚠️")

        # Gerilim kontrolü - "worried" segment 7'de olmalı
        worried_segments = [e[0] for e in actual_emotions if e[1] == "worried"]
        if 7 in worried_segments:
            print("\n  ✅ Gerilim noktası doğru yerde (Segment 7)")
        elif worried_segments:
            self.warnings.append(f"Gerilim noktası yanlış yerde: Segment {worried_segments}")
            print(f"\n  ⚠️ Gerilim noktası yanlış yerde: Segment {worried_segments}")
        else:
            self.errors.append("Hikayede gerilim noktası (worried) eksik!")
            print("\n  ❌ Hikayede gerilim noktası eksik!")

    def _generate_report(self) -> dict:
        """Final rapor oluştur."""
        print("\n" + "=" * 60)
        print("📊 NARRATIVE VALIDATION REPORT")
        print("=" * 60)

        if not self.errors and not self.warnings:
            print("\n✅ Hikaye akışı TUTARLI!")
            print("   Tüm sebep-sonuç ilişkileri mevcut.")
            print("   Foreshadowing yeterli.")
            print("   Emotional arc mantıklı.")
            is_valid = True
        else:
            is_valid = len(self.errors) == 0

            if self.errors:
                print(f"\n❌ {len(self.errors)} KRİTİK HATA:")
                for err in self.errors:
                    print(f"   • {err}")

            if self.warnings:
                print(f"\n⚠️ {len(self.warnings)} UYARI:")
                for warn in self.warnings:
                    print(f"   • {warn}")

        print("\n" + "=" * 60)

        if is_valid:
            print("🎬 Video üretimine GEÇİLEBİLİR!")
        else:
            print("🛑 Önce hataları düzelt!")

        return {
            "valid": is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "can_proceed": is_valid
        }


def check_segment_logic(segment_id: int, segments: dict) -> list:
    """
    Tek bir segment için mantık kontrolü.
    Video üretmeden önce çağrılabilir.
    """
    issues = []

    if segment_id == 7:  # Mother Searching
        # Önceki segmentlerde ayrılık olmalı
        separation_found = False
        for prev_id in [3, 4, 5, 6]:
            if prev_id in segments:
                prompt = segments[prev_id]["prompt"].lower()
                if any(kw in prompt for kw in ["spread", "different", "away", "hide", "alone"]):
                    separation_found = True
                    break

        if not separation_found:
            issues.append({
                "segment": 7,
                "error": "MANTIK HATASI: Anne neden endişeli?",
                "detail": "Yavrular önceki sahnelerde anneden ayrılmamış/saklanmamış görünüyor",
                "suggestion": "Segment 3, 5 veya 6'da yavrular anneden uzaklaşmalı/saklanmalı"
            })

    if segment_id == 8:  # Happy Reunion
        # Segment 7'de arama olmalı
        if 7 in segments:
            prompt = segments[7]["prompt"].lower()
            if "search" not in prompt and "worried" not in prompt and "looking" not in prompt:
                issues.append({
                    "segment": 8,
                    "error": "MANTIK HATASI: Neyin buluşması?",
                    "detail": "Segment 7'de arama/endişe yok, reunion anlamsız",
                    "suggestion": "Segment 7'de anne arama yapmalı"
                })
        else:
            issues.append({
                "segment": 8,
                "error": "MANTIK HATASI: Arama sahnesi yok",
                "detail": "Segment 7 (Mother Searching) mevcut değil",
                "suggestion": "Segment 7'yi ekle"
            })

    return issues


# Ana çalıştırma
if __name__ == "__main__":
    BASE_DIR = Path(__file__).parent
    PROMPTS_FILE = BASE_DIR / "hailuo-prompts.json"

    validator = NarrativeValidator(str(PROMPTS_FILE))
    result = validator.validate_all()

    # Exit code
    import sys
    sys.exit(0 if result["valid"] else 1)
