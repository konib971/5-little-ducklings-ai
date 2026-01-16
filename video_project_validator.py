"""
Video Project Validator
Projeyi başlatmadan önce tüm dosyaların hazır olduğunu kontrol eder.
Bu script'i her yeni video projesi için çalıştır!
"""

import os
import json
from pathlib import Path

def validate_project(project_dir: str) -> dict:
    """
    Proje klasörünü kontrol et ve eksikleri raporla.

    Returns:
        dict with 'ready' (bool) and 'issues' (list)
    """
    project_path = Path(project_dir)
    issues = []
    warnings = []

    print("=" * 60)
    print("🔍 Video Project Validator")
    print("=" * 60)

    # 1. Check prompts file
    prompts_file = project_path / "hailuo-prompts.json"
    if not prompts_file.exists():
        issues.append("❌ hailuo-prompts.json bulunamadı!")
    else:
        print("✅ hailuo-prompts.json mevcut")
        with open(prompts_file) as f:
            prompts_data = json.load(f)

        segments = prompts_data.get("segments", [])
        print(f"   📊 {len(segments)} segment tanımlı")

        # 2. Check keyframes for each segment
        keyframes_dir = project_path / "ducklings-keyframes"
        if not keyframes_dir.exists():
            issues.append("❌ ducklings-keyframes/ klasörü bulunamadı!")
        else:
            print(f"✅ ducklings-keyframes/ klasörü mevcut")

            missing_keyframes = []
            for i, segment in enumerate(segments, 1):
                start_file = keyframes_dir / f"scene{i}_start.jpg"
                end_file = keyframes_dir / f"scene{i}_end.jpg"

                if not start_file.exists():
                    missing_keyframes.append(f"scene{i}_start.jpg")
                if not end_file.exists():
                    missing_keyframes.append(f"scene{i}_end.jpg")

            if missing_keyframes:
                issues.append(f"❌ Eksik keyframe'ler: {', '.join(missing_keyframes)}")
            else:
                print(f"   ✅ Tüm {len(segments)} sahne için start/end keyframe mevcut")

    # 3. Check .env file
    env_file = project_path / ".env"
    if not env_file.exists():
        issues.append("❌ .env dosyası bulunamadı (API key gerekli)")
    else:
        with open(env_file) as f:
            env_content = f.read()
        if "MINIMAX_API_KEY=" in env_content and len(env_content) > 20:
            print("✅ .env dosyası ve API key mevcut")
        else:
            issues.append("❌ .env dosyasında MINIMAX_API_KEY eksik veya boş")

    # 4. Check main script
    main_script = project_path / "hailuo_video_generator.py"
    if not main_script.exists():
        issues.append("❌ hailuo_video_generator.py bulunamadı!")
    else:
        print("✅ hailuo_video_generator.py mevcut")

    # 5. Check reference images
    reference_dir = project_path / "ducklings-reference"
    if not reference_dir.exists():
        warnings.append("⚠️ ducklings-reference/ klasörü yok (karakter tutarlılığı için önerilir)")
    else:
        ref_count = len(list(reference_dir.glob("*.jpg")))
        print(f"✅ ducklings-reference/ mevcut ({ref_count} referans görsel)")

    # 6. Check analysis file
    analysis_file = project_path / "5-little-ducklings-analysis.json"
    if not analysis_file.exists():
        warnings.append("⚠️ Analiz dosyası yok (opsiyonel)")
    else:
        print("✅ Video analiz dosyası mevcut")

    # 7. Check output directory
    output_dir = project_path / "generated-videos"
    if not output_dir.exists():
        output_dir.mkdir(exist_ok=True)
        print("📁 generated-videos/ klasörü oluşturuldu")
    else:
        print("✅ generated-videos/ klasörü mevcut")

    # Report
    print("\n" + "=" * 60)

    if warnings:
        print("\n⚠️ UYARILAR:")
        for w in warnings:
            print(f"   {w}")

    if issues:
        print("\n❌ KRİTİK SORUNLAR:")
        for issue in issues:
            print(f"   {issue}")
        print("\n🛑 Proje HAZIR DEĞİL! Yukarıdaki sorunları çöz.")
        return {"ready": False, "issues": issues, "warnings": warnings}
    else:
        print("\n✅ Proje HAZIR! Video üretimine başlayabilirsin.")
        return {"ready": True, "issues": [], "warnings": warnings}


def generate_project_checklist(num_segments: int) -> str:
    """Yeni proje için checklist oluştur."""

    checklist = f"""
# Video Üretim Projesi Checklist

## 1. Video Analizi
- [ ] Orijinal video yüklendi
- [ ] Video analiz edildi (karakterler, sahneler, olaylar)
- [ ] Sahne geçişleri belirlendi
- [ ] Foreshadowing elementleri tespit edildi

## 2. Karakter Tanımları
- [ ] Tüm karakterler için detaylı tanım yazıldı
- [ ] Renk kodları belirlendi (göz rengi, kıyafet, vs.)
- [ ] Referans görseller çıkarıldı

## 3. Keyframe'ler ({num_segments} sahne)
"""
    for i in range(1, num_segments + 1):
        checklist += f"- [ ] scene{i}_start.jpg\n"
        checklist += f"- [ ] scene{i}_end.jpg\n"

    checklist += """
## 4. Prompt'lar
- [ ] Her segment için detaylı prompt yazıldı
- [ ] Kamera hareketleri eklendi ([Push in], [Pan left], vs.)
- [ ] Karakter tutarlılığı için character_lock tanımları eklendi

## 5. API Kurulumu
- [ ] MiniMax hesabı açıldı
- [ ] API key alındı
- [ ] .env dosyası oluşturuldu
- [ ] Bakiye yüklendi

## 6. Test
- [ ] Segment 1 ile test yapıldı
- [ ] Kalite kontrol edildi
- [ ] Karakter tutarlılığı doğrulandı

## 7. Toplu Üretim
- [ ] Tüm segmentler üretildi
- [ ] Videolar birleştirildi (crossfade geçişler)
- [ ] Final video export edildi
"""
    return checklist


if __name__ == "__main__":
    import sys

    # Default to current directory
    project_dir = sys.argv[1] if len(sys.argv) > 1 else "."

    result = validate_project(project_dir)

    if not result["ready"]:
        print("\n📋 Yeni proje checklist'i için: python video_project_validator.py --checklist")
        sys.exit(1)
