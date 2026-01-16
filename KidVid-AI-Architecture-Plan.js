const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        Header, Footer, AlignmentType, LevelFormat, HeadingLevel,
        BorderStyle, WidthType, ShadingType, PageBreak, PageNumber } = require('docx');
const fs = require('fs');

// Helper function for creating table cells
const createCell = (text, width, options = {}) => {
  const border = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
  const borders = { top: border, bottom: border, left: border, right: border };

  return new TableCell({
    borders,
    width: { size: width, type: WidthType.DXA },
    shading: options.shading ? { fill: options.shading, type: ShadingType.CLEAR } : undefined,
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    children: [new Paragraph({
      children: [new TextRun({ text, bold: options.bold, size: options.size || 22 })],
      alignment: options.alignment || AlignmentType.LEFT
    })]
  });
};

// Helper for header cells
const createHeaderCell = (text, width) => createCell(text, width, {
  shading: "2E5A88",
  bold: true,
  size: 22
});

const doc = new Document({
  styles: {
    default: { document: { run: { font: "Arial", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 36, bold: true, font: "Arial", color: "2E5A88" },
        paragraph: { spacing: { before: 400, after: 200 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 28, bold: true, font: "Arial", color: "2E5A88" },
        paragraph: { spacing: { before: 300, after: 150 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 24, bold: true, font: "Arial", color: "444444" },
        paragraph: { spacing: { before: 200, after: 100 }, outlineLevel: 2 } },
    ]
  },
  numbering: {
    config: [
      { reference: "bullets",
        levels: [
          { level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
          { level: 1, format: LevelFormat.BULLET, text: "\u25E6", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 1440, hanging: 360 } } } }
        ] },
      { reference: "numbers",
        levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "phases",
        levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "Faz %1:", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 720 } } } }] },
    ]
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 }
      }
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          children: [new TextRun({ text: "KidVid AI - Sistem Mimarisi ve Uygulama Plani", italics: true, size: 20, color: "666666" })],
          alignment: AlignmentType.RIGHT
        })]
      })
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          children: [new TextRun({ text: "Sayfa ", size: 20 }), new TextRun({ children: [PageNumber.CURRENT], size: 20 })],
          alignment: AlignmentType.CENTER
        })]
      })
    },
    children: [
      // TITLE PAGE
      new Paragraph({ spacing: { before: 2000 } }),
      new Paragraph({
        children: [new TextRun({ text: "KidVid AI", size: 72, bold: true, color: "2E5A88" })],
        alignment: AlignmentType.CENTER
      }),
      new Paragraph({
        children: [new TextRun({ text: "YouTube Cocuk Videolari Uretim Platformu", size: 36, color: "444444" })],
        alignment: AlignmentType.CENTER,
        spacing: { before: 200, after: 400 }
      }),
      new Paragraph({
        children: [new TextRun({ text: "Sistem Mimarisi ve Uygulama Plani", size: 28, italics: true })],
        alignment: AlignmentType.CENTER,
        spacing: { after: 800 }
      }),
      new Paragraph({
        children: [new TextRun({ text: "Hazirlayan: Berk & Onur", size: 24 })],
        alignment: AlignmentType.CENTER
      }),
      new Paragraph({
        children: [new TextRun({ text: "Tarih: Ocak 2026", size: 24 })],
        alignment: AlignmentType.CENTER
      }),
      new Paragraph({
        children: [new TextRun({ text: "Versiyon: 1.0", size: 24 })],
        alignment: AlignmentType.CENTER
      }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // EXECUTIVE SUMMARY
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("1. Yonetici Ozeti")] }),

      new Paragraph({
        children: [new TextRun("Bu dokuman, mevcut cocuk videolarini analiz edip farkli dil ve pazarlara AI ile uyarlanmis yeni versiyonlarini otomatik ureten bir sistem icin kapsamli mimari ve uygulama planini icerir.")],
        spacing: { after: 200 }
      }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Hedef")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Gunde 2+ video uretebilen otomasyon sistemi")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Ayda $3,000-4,000 gelir saglayan kanallar")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Isin %80'ini otomasyonla halletmek")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("5+ dilde (Turkce, Ispanyolca, Portekizce, Hintce, Arapca) icerik")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Mevcut Durum")] }),
      new Paragraph({
        children: [new TextRun("VideoScope uygulamasi (Video-analyze) zaten mevcut ve su ozellikleri iceriyor:")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Django backend + React frontend")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Gemini 1.5 Pro ile video analizi")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Karakter tespiti ve takibi")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Sahne segmentasyonu ve timeline")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Celery ile asenkron islem")] }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // SYSTEM ARCHITECTURE
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("2. Sistem Mimarisi")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("2.1 Genel Bakis")] }),
      new Paragraph({
        children: [new TextRun("Sistem 5 ana modulden olusur:")],
        spacing: { after: 200 }
      }),

      // Architecture modules table
      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [2000, 3500, 3500],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Modul", 2000),
            createHeaderCell("Islem", 3500),
            createHeaderCell("Teknoloji", 3500)
          ]}),
          new TableRow({ children: [
            createCell("1. Video Analiz", 2000, { bold: true }),
            createCell("Kaynak video analizi, sahne tespiti, karakter tanima", 3500),
            createCell("Gemini 1.5 Pro, VideoScope (mevcut)", 3500)
          ]}),
          new TableRow({ children: [
            createCell("2. Prompt Uretimi", 2000, { bold: true }),
            createCell("Sahne bazli video generation promptlari", 3500),
            createCell("RAG + Claude/GPT-4, AnythingLLM", 3500)
          ]}),
          new TableRow({ children: [
            createCell("3. Video Uretimi", 2000, { bold: true }),
            createCell("AI ile yeni video segmentleri olusturma", 3500),
            createCell("Hailuo AI (Ana), Pika Labs (Yedek)", 3500)
          ]}),
          new TableRow({ children: [
            createCell("4. Lokalizasyon", 2000, { bold: true }),
            createCell("Dublaj, ceiri, kulturel uyarlama", 3500),
            createCell("Rask AI, ElevenLabs, Narakeet", 3500)
          ]}),
          new TableRow({ children: [
            createCell("5. Orkestrasyon", 2000, { bold: true }),
            createCell("Tum sureci yoneten workflow engine", 3500),
            createCell("n8n (self-hosted), Temporal", 3500)
          ]}),
        ]
      }),

      new Paragraph({ spacing: { after: 300 } }),

      // DETAILED WORKFLOW
      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("2.2 Detayli Is Akisi")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun("Adim 1: Video Yukleme ve Analiz")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Kullanici kaynak videoyu yukler (80-100 saniye)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("VideoScope videoyu 5 saniyelik segmentlere boler")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Gemini 1.5 Pro her segmenti analiz eder:")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 1 },
        children: [new TextRun("Sahne tanımi (location, lighting, atmosphere)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 1 },
        children: [new TextRun("Karakter tespiti ve kiyafet detaylari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 1 },
        children: [new TextRun("Onemli olaylar ve foreshadowing elemanlari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 1 },
        children: [new TextRun("Kamera hareketleri ve cerceveleme")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun("Adim 2: RAG ile Prompt Zenginlestirme")] }),
      new Paragraph({
        children: [new TextRun("Analiz sonuclari RAG sistemi uzerinden filtrelenir:")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Cocuk videolari icin en iyi uygulamalar dokumani")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Foreshadowing ve hikaye anlatimi kurallari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Karakter tutarliligi gereksinimleri")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Platform-spesifik prompt sablonlari (Hailuo, Runway)")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun("Adim 3: Video Uretimi")] }),
      new Paragraph({
        children: [new TextRun("Her segment icin:")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Baslangic karesi (start frame) cikarilir")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Bitis karesi (end frame) cikarilir")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Hailuo AI'a prompt + start/end frame gonderilir")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("5-6 saniyelik yeni video segmenti uretilir")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Segmentler birlestirilerek tam video olusturulur")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun("Adim 4: Lokalizasyon")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Orijinal ses transkripsiyonu (Whisper)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Hedef dile ceviri (GPT-4 / Claude)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Proofreader kontrolu (kulturel uyum)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("AI dublaj (Rask AI / ElevenLabs)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Lip-sync ve ses senkronizasyonu")] }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // TECHNOLOGY SELECTION
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("3. Teknoloji Secimi")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("3.1 Video Uretim Araclari Karsilastirmasi")] }),

      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [1800, 1800, 1800, 2000, 1960],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Arac", 1800),
            createHeaderCell("Start/End Frame", 1800),
            createHeaderCell("API", 1800),
            createHeaderCell("Fiyat/Video", 2000),
            createHeaderCell("Animasyon Kalitesi", 1960)
          ]}),
          new TableRow({ children: [
            createCell("Hailuo AI", 1800, { bold: true, shading: "E8F5E9" }),
            createCell("EVET", 1800, { shading: "E8F5E9" }),
            createCell("EVET (3rd party)", 1800, { shading: "E8F5E9" }),
            createCell("~$0.37/clip (Pro)", 2000, { shading: "E8F5E9" }),
            createCell("Cok Iyi (2.3 anime)", 1960, { shading: "E8F5E9" })
          ]}),
          new TableRow({ children: [
            createCell("Pika Labs", 1800, { bold: true }),
            createCell("EVET (5 keyframe)", 1800),
            createCell("Sinirli", 1800),
            createCell("~$0.04/clip", 2000),
            createCell("En Iyi (cartoon)", 1960)
          ]}),
          new TableRow({ children: [
            createCell("Runway Gen-3", 1800, { bold: true }),
            createCell("EVET (3 frame)", 1800),
            createCell("EVET", 1800),
            createCell("~$0.05/sn", 2000),
            createCell("Profesyonel", 1960)
          ]}),
          new TableRow({ children: [
            createCell("Kling AI", 1800, { bold: true }),
            createCell("EVET", 1800),
            createCell("EVET ($4200)", 1800),
            createCell("~$0.07-0.14/sn", 2000),
            createCell("Cok Iyi", 1960)
          ]}),
          new TableRow({ children: [
            createCell("Luma Dream", 1800, { bold: true }),
            createCell("Sinirli", 1800),
            createCell("EVET", 1800),
            createCell("$0.32/M pixel", 2000),
            createCell("Sinematik", 1960)
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 200 } }),
      new Paragraph({
        children: [
          new TextRun({ text: "Oneri: ", bold: true }),
          new TextRun("Hailuo AI birincil tercih (start+end frame destegi, anime stili, makul fiyat). Pika Labs yedek olarak cartoon iceriklerde kullanilabilir.")
        ],
        spacing: { after: 300 }
      }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("3.2 Dublaj Servisleri Karsilastirmasi")] }),

      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [1800, 1500, 1800, 2200, 2060],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Servis", 1800),
            createHeaderCell("Dil Sayisi", 1500),
            createHeaderCell("Lip-Sync", 1800),
            createHeaderCell("Fiyat", 2200),
            createHeaderCell("API", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Rask AI", 1800, { bold: true, shading: "E8F5E9" }),
            createCell("130+", 1500, { shading: "E8F5E9" }),
            createCell("EVET (premium)", 1800, { shading: "E8F5E9" }),
            createCell("$1-2/dakika", 2200, { shading: "E8F5E9" }),
            createCell("EVET", 2060, { shading: "E8F5E9" })
          ]}),
          new TableRow({ children: [
            createCell("HeyGen", 1800, { bold: true }),
            createCell("175+", 1500),
            createCell("EVET (en iyi)", 1800),
            createCell("~$1/20sn (Scale)", 2200),
            createCell("EVET", 2060)
          ]}),
          new TableRow({ children: [
            createCell("ElevenLabs", 1800, { bold: true }),
            createCell("70+", 1500),
            createCell("HAYIR", 1800),
            createCell("$5-22/ay", 2200),
            createCell("EVET", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Narakeet", 1800, { bold: true }),
            createCell("100+", 1500),
            createCell("HAYIR", 1800),
            createCell("$0.05-0.25/dk", 2200),
            createCell("EVET", 2060)
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 200 } }),
      new Paragraph({
        children: [
          new TextRun({ text: "Oneri: ", bold: true }),
          new TextRun("Rask AI ana dublaj servisi (130+ dil, API, makul fiyat). Cocuk sesleri icin Narakeet ile entegrasyon (37 cocuk sesi).")
        ],
        spacing: { after: 300 }
      }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // COST ANALYSIS
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("4. Butce ve Maliyet Analizi")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("4.1 Aylik Isletme Maliyetleri (60 Video/Ay)")] }),

      new Paragraph({
        children: [new TextRun("Varsayimlar: 5 dakikalik videolar, 5 farkli dil, gunde 2 video")],
        spacing: { after: 200 }
      }),

      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [3500, 2000, 1800, 2060],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Kalem", 3500),
            createHeaderCell("Birim Fiyat", 2000),
            createHeaderCell("Miktar", 1800),
            createHeaderCell("Aylik Toplam", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Hailuo AI Pro", 3500),
            createCell("$54.99/ay", 2000),
            createCell("1 hesap", 1800),
            createCell("$55", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Rask AI Business", 3500),
            createCell("$500/ay", 2000),
            createCell("500 dk", 1800),
            createCell("$500", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Gemini 1.5 Pro API", 3500),
            createCell("~$7/M token", 2000),
            createCell("~2M token", 1800),
            createCell("~$15", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Claude/GPT-4 (prompt)", 3500),
            createCell("~$15/M token", 2000),
            createCell("~1M token", 1800),
            createCell("~$15", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Narakeet (cocuk sesi)", 3500),
            createCell("$0.10/dk", 2000),
            createCell("300 dk", 1800),
            createCell("$30", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Sunucu (VPS)", 3500),
            createCell("$50/ay", 2000),
            createCell("1 adet", 1800),
            createCell("$50", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Freelance Proofreader", 3500),
            createCell("$0.02/kelime", 2000),
            createCell("~50K kelime", 1800),
            createCell("~$1,000", 2060)
          ]}),
          new TableRow({ children: [
            createCell("Video Editor (part-time)", 3500),
            createCell("$500/ay", 2000),
            createCell("1 kisi", 1800),
            createCell("$500", 2060)
          ]}),
          new TableRow({ children: [
            createCell("TOPLAM", 3500, { bold: true, shading: "FFF3E0" }),
            createCell("", 2000, { shading: "FFF3E0" }),
            createCell("", 1800, { shading: "FFF3E0" }),
            createCell("~$2,165/ay", 2060, { bold: true, shading: "FFF3E0" })
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 300 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("4.2 Baslangic Yatirimi (Tek Seferlik)")] }),

      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [5500, 2000, 1860],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Kalem", 5500),
            createHeaderCell("Aciklama", 2000),
            createHeaderCell("Maliyet", 1860)
          ]}),
          new TableRow({ children: [
            createCell("Gelistirme (Faz 1-2)", 5500),
            createCell("4 hafta", 2000),
            createCell("$0 (Berk)", 1860)
          ]}),
          new TableRow({ children: [
            createCell("RAG Sistemi Kurulumu", 5500),
            createCell("AnythingLLM", 2000),
            createCell("$0 (acik kaynak)", 1860)
          ]}),
          new TableRow({ children: [
            createCell("n8n Self-Hosted", 5500),
            createCell("Workflow engine", 2000),
            createCell("$0 (acik kaynak)", 1860)
          ]}),
          new TableRow({ children: [
            createCell("Test ve Deneme Kredileri", 5500),
            createCell("API testleri", 2000),
            createCell("~$200", 1860)
          ]}),
          new TableRow({ children: [
            createCell("TOPLAM BASLANGIC", 5500, { bold: true, shading: "E3F2FD" }),
            createCell("", 2000, { shading: "E3F2FD" }),
            createCell("~$200", 1860, { bold: true, shading: "E3F2FD" })
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 300 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("4.3 Gelir Projeksiyonu")] }),

      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [2500, 2500, 2200, 2160],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Metrik", 2500),
            createHeaderCell("3. Ay", 2500),
            createHeaderCell("6. Ay", 2200),
            createHeaderCell("12. Ay", 2160)
          ]}),
          new TableRow({ children: [
            createCell("Kanal Sayisi", 2500),
            createCell("2", 2500),
            createCell("5", 2200),
            createCell("10", 2160)
          ]}),
          new TableRow({ children: [
            createCell("Toplam Video", 2500),
            createCell("120", 2500),
            createCell("360", 2200),
            createCell("720", 2160)
          ]}),
          new TableRow({ children: [
            createCell("Aylik Izlenme (tahmini)", 2500),
            createCell("500K", 2500),
            createCell("2M", 2200),
            createCell("10M", 2160)
          ]}),
          new TableRow({ children: [
            createCell("RPM (Kids icerik)", 2500),
            createCell("$1.50", 2500),
            createCell("$1.50", 2200),
            createCell("$2.00", 2160)
          ]}),
          new TableRow({ children: [
            createCell("Aylik Gelir", 2500, { bold: true, shading: "E8F5E9" }),
            createCell("$750", 2500, { shading: "E8F5E9" }),
            createCell("$3,000", 2200, { shading: "E8F5E9" }),
            createCell("$20,000", 2160, { bold: true, shading: "E8F5E9" })
          ]}),
          new TableRow({ children: [
            createCell("Kar/Zarar", 2500, { bold: true }),
            createCell("-$1,415", 2500, { shading: "FFEBEE" }),
            createCell("+$835", 2200, { shading: "E8F5E9" }),
            createCell("+$17,835", 2160, { bold: true, shading: "E8F5E9" })
          ]}),
        ]
      }),

      new Paragraph({ spacing: { before: 200 } }),
      new Paragraph({
        children: [
          new TextRun({ text: "Not: ", bold: true }),
          new TextRun("Kids icerik RPM'i dusuktur ($1-2). Ancak hacim cok yuksek olabilir. Basarili kanallar (Bandar Apna Dost gibi) milyarlarca izlenme alabilir.")
        ]
      }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // IMPLEMENTATION PHASES
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("5. Uygulama Fazlari")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Faz 1: Video Analiz Sisteminin Gelistirilmesi (Hafta 1-2)")] }),
      new Paragraph({
        children: [new TextRun({ text: "Durum: ", bold: true }), new TextRun("VideoScope mevcut, gelistirme gerekiyor")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Foreshadowing tespiti icin prompt engineering")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Sahne bazli keyframe cikarma modulu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Video generation prompt sablonlari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("RAG entegrasyonu (AnythingLLM)")] }),
      new Paragraph({
        children: [new TextRun({ text: "Cikti: ", bold: true }), new TextRun("Analiz edilen videolardan otomatik prompt ureten sistem")],
        spacing: { before: 100, after: 200 }
      }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Faz 2: Video Uretim Pipeline'i (Hafta 3-4)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Hailuo AI API entegrasyonu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Start/end frame otomasyonu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Video birlestirme modulu (ffmpeg)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Kalite kontrol ve retry mekanizmasi")] }),
      new Paragraph({
        children: [new TextRun({ text: "Cikti: ", bold: true }), new TextRun("Prompt'tan videoya end-to-end pipeline")],
        spacing: { before: 100, after: 200 }
      }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Faz 3: Lokalizasyon Modulu (Hafta 5-6)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Rask AI API entegrasyonu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Ceviri workflow'u (Whisper -> GPT-4 -> Proofreader -> Dublaj)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Cocuk sesi entegrasyonu (Narakeet)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Kulturel uyum kontrol sistemi")] }),
      new Paragraph({
        children: [new TextRun({ text: "Cikti: ", bold: true }), new TextRun("5 dilde otomatik dublaj sistemi")],
        spacing: { before: 100, after: 200 }
      }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Faz 4: Orkestrasyon ve Otomasyon (Hafta 7-8)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("n8n workflow tasarimi")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Tum modullerin entegrasyonu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Hata yonetimi ve alerting")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Dashboard ve monitoring")] }),
      new Paragraph({
        children: [new TextRun({ text: "Cikti: ", bold: true }), new TextRun("Tek tikla video uretim sistemi")],
        spacing: { before: 100, after: 200 }
      }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Faz 5: YouTube Entegrasyonu ve Lansman (Hafta 9-10)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("YouTube API entegrasyonu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Otomatik thumbnail olusturma")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("SEO ve metadata optimizasyonu")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Ilk kanallar ile pilot calisma")] }),
      new Paragraph({
        children: [new TextRun({ text: "Cikti: ", bold: true }), new TextRun("Canli uretim sistemi")],
        spacing: { before: 100, after: 200 }
      }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // BEST PRACTICES
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("6. En Iyi Uygulamalar ve Riskler")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("6.1 YouTube Politikalari (2025)")] }),
      new Paragraph({
        children: [new TextRun({ text: "KRITIK: ", bold: true, color: "D32F2F" }), new TextRun("YouTube, Temmuz 2025'te AI icerik politikalarini guncelledi:")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Toplu uretilen, tekrarlayan videolar demonetize edilir")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("AI arac olarak kullanilabilir, ancak tum yaratici surecin AI olmasi YASAK")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Insan yaraticiligi ve orijinal girdi SART")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("AI kullanimi video aciklamasinda belirtilmeli")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun("Uyum Stratejisi")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Insan anlatimlari ekleyin (voiceover)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("AI goruntulerini donusturun (overlay, efekt, B-roll)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Sablonlu toplu yuklemelerden kacinin")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Her video icin benzersiz hikaye/aciklama olusturun")] }),

      new Paragraph({ spacing: { before: 200 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("6.2 Telif Hakki Konulari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("AI icerigi ABD'de telif hakki korumasina sahip DEGIL")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Insan yaraticiligi ile kombine edilmis icerikler KORUNABILIR")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Content ID sistemine dikkat (benzer icerikler flaglenebilir)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Orijinal veya lisansli asset'ler kullanin")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("6.3 Riskler ve Azaltma")] }),

      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        columnWidths: [3000, 2200, 4160],
        rows: [
          new TableRow({ children: [
            createHeaderCell("Risk", 3000),
            createHeaderCell("Olasilik", 2200),
            createHeaderCell("Azaltma Stratejisi", 4160)
          ]}),
          new TableRow({ children: [
            createCell("YouTube demonetizasyon", 3000),
            createCell("Orta", 2200),
            createCell("Insan elementi ekle, sablonlardan kacin", 4160)
          ]}),
          new TableRow({ children: [
            createCell("AI kalite tutarsizligi", 3000),
            createCell("Yuksek", 2200),
            createCell("Manuel QC, retry mekanizmasi, editor kontrolu", 4160)
          ]}),
          new TableRow({ children: [
            createCell("API fiyat artislari", 3000),
            createCell("Orta", 2200),
            createCell("Alternatif saglayicilar (Pika, Kling)", 4160)
          ]}),
          new TableRow({ children: [
            createCell("Kulturel uyumsuzluk", 3000),
            createCell("Orta", 2200),
            createCell("Yerel proofreader, kulturel adaptasyon", 4160)
          ]}),
          new TableRow({ children: [
            createCell("Rekabet artisi", 3000),
            createCell("Yuksek", 2200),
            createCell("Hiz avantaji, kalite farklilastirma, nis pazarlar", 4160)
          ]}),
        ]
      }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // TECHNICAL ARCHITECTURE DETAIL
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("7. Teknik Detaylar")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("7.1 RAG Sistemi Yapilandirmasi")] }),
      new Paragraph({
        children: [new TextRun("AnythingLLM ile yerel RAG kurulumu:")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Vector DB: LanceDB (dahili, ucretsiz)")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Embedding: Native veya OpenAI text-embedding-3-small")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("LLM: Ollama (yerel) veya Claude API")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("Dokumanlar: Prompt sablonlari, stil rehberleri, en iyi uygulamalar")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun("RAG Dokuman Ornekleri")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("children-video-best-practices.md - YouTube cocuk icerik kurallari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("narrative-foreshadowing.md - Hikaye anlatimi ve ongoruler")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("hailuo-prompt-guide.md - Platform-spesifik prompt formatlari")] }),
      new Paragraph({ numbering: { reference: "bullets", level: 0 },
        children: [new TextRun("character-consistency.md - Karakter tutarliligi kurallari")] }),

      new Paragraph({ spacing: { before: 200 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("7.2 n8n Workflow Yapisi")] }),
      new Paragraph({
        children: [new TextRun("Ana workflow adimlari:")],
        spacing: { after: 100 }
      }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Webhook Trigger -> Yeni video yuklendi")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("VideoScope API -> Video analizi")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("RAG Query -> Prompt zenginlestirme")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Hailuo API -> Video uretimi (paralel)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("FFmpeg -> Video birlestirme")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Rask AI -> Dublaj (5 dil paralel)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("YouTube API -> Yukleme ve yayinlama")] }),

      new Paragraph({ spacing: { before: 200 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("7.3 Prompt Sablon Ornegi (Hailuo AI)")] }),
      new Paragraph({
        children: [new TextRun({ text: "Video Segment Prompt Template:", italics: true })],
        spacing: { after: 100 }
      }),
      new Paragraph({
        children: [new TextRun("[Camera: Wide shot, slow pan right]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR }
      }),
      new Paragraph({
        children: [new TextRun("[Subject: Young animated boy, large green eyes, brown hair]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR }
      }),
      new Paragraph({
        children: [new TextRun("[Setting: Colorful children's bathroom, blue walls with bubbles]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR }
      }),
      new Paragraph({
        children: [new TextRun("[Action: Boy reaches for shaving cream, playful expression]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR }
      }),
      new Paragraph({
        children: [new TextRun("[Lighting: Bright, even, artificial - cheerful atmosphere]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR }
      }),
      new Paragraph({
        children: [new TextRun("[Style: Pixar-style 3D animation, soft shadows, vibrant colors]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR }
      }),
      new Paragraph({
        children: [new TextRun("[Duration: 5 seconds, 24fps, 16:9]")],
        shading: { fill: "F5F5F5", type: ShadingType.CLEAR },
        spacing: { after: 200 }
      }),

      // PAGE BREAK
      new Paragraph({ children: [new PageBreak()] }),

      // NEXT STEPS
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("8. Sonraki Adimlar")] }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Hemen Yapilacaklar (Bu Hafta)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Hailuo AI hesabi olustur ve API erisimi test et")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Rask AI trial hesabi ile 1 video test et")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("AnythingLLM'i lokal kur ve ilk dokumanlari yukle")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("VideoScope'a keyframe cikarma modulu ekle")] }),

      new Paragraph({ spacing: { before: 200 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Kisa Vadeli (2 Hafta)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("End-to-end tek video ile POC tamamla")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Kalite degerlendirmesi ve iteration")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Maliyet/kalite optimizasyonu")] }),

      new Paragraph({ spacing: { before: 200 } }),

      new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Orta Vadeli (1-2 Ay)")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Tam otomasyon sistemi")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Ilk 2 YouTube kanali lansmani")] }),
      new Paragraph({ numbering: { reference: "numbers", level: 0 },
        children: [new TextRun("Performans metrikleri ve optimizasyon")] }),

      new Paragraph({ spacing: { before: 400 } }),

      // CONTACT INFO
      new Paragraph({
        children: [new TextRun({ text: "Iletisim", bold: true, size: 28 })],
        alignment: AlignmentType.CENTER
      }),
      new Paragraph({
        children: [new TextRun("Berk Koni - berkkoni@gmail.com")],
        alignment: AlignmentType.CENTER
      }),
      new Paragraph({
        children: [new TextRun("Onur Guler - YouTube/Icerik Uzmani")],
        alignment: AlignmentType.CENTER
      }),

      new Paragraph({ spacing: { before: 400 } }),

      new Paragraph({
        children: [new TextRun({ text: "Bu dokuman Claude Opus 4.5 ile olusturulmustur.", italics: true, size: 18, color: "888888" })],
        alignment: AlignmentType.CENTER
      }),
    ]
  }]
});

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync("/sessions/gracious-nifty-tesla/mnt/onur-berk/KidVid-AI-Architecture-Plan.docx", buffer);
  console.log("Document created successfully!");
});
