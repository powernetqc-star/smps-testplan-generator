# SMPS Test Plan Generator - Project Plan

## 1. Project Overview

### 1.1 Purpose
Powernet Technologies Corp. develops SMPS, adapters, and LED SMPS products. When approval documents (승인원) are sent to manufacturing sites in China and Vietnam, engineers manually create test plans for automated test equipment (Ainuo). This manual process causes errors: wrong spec numbers, outdated data from previous models, and incorrect test criteria.

This tool **automatically parses approval document PDFs** and generates test plans, eliminating human transcription errors.

### 1.2 Core Workflow
```
[Approval Document PDF Upload]
        ↓
[Auto Parse] → Model Name / Part Number / Type / Revision
        ↓
[Test Items + Specs List] (editable)
        ↓
[Test Plan Builder] → FT#1 / FT#2 / OQC tabs
  - Drag & drop items from pool
  - Reorder within each process
  - Edit specs per-process
        ↓
[Output Preview] → per-process table view
        ↓
[Export] → Excel (.xlsx) / PDF (.pdf)
        ↓
[Local Storage] → Revision history & comparison
```

### 1.3 Key Features
- PDF parsing of Powernet approval documents (규칙 기반, pdfplumber)
- Auto product type detection (TV SMPS + LED, Adapter, etc.)
- Drag-and-drop test plan builder with 3 fixed processes (FT#1, FT#2, OQC)
- Per-process spec editing with "Reset to Default" 
- Same item can be placed in multiple processes (copy, not move)
- Excel and PDF export
- Revision history management with comparison
- Multi-language UI (English, Korean, Chinese, Vietnamese)
- Offline desktop app (Streamlit + PyInstaller)

---

## 2. Technical Stack

| Layer | Technology | Reason |
|-------|-----------|--------|
| UI Framework | Streamlit 1.30+ | Proven with CPK Analyzer, rapid dev |
| Language | Python 3.11 | Consistent with CPK project |
| PDF Parsing | pdfplumber | Offline, free, strong table extraction |
| Data Processing | pandas 2.0+ | Table manipulation |
| Excel Export | openpyxl 3.1+ | Read/write .xlsx with formatting |
| PDF Export | fpdf2 | Lightweight PDF generation |
| Local Storage | JSON files | Simple, no DB dependency |
| Drag & Drop | streamlit-sortables | Sortable lists in Streamlit |
| Build | PyInstaller | Windows .exe packaging |
| CI/CD | GitHub Actions | Automated Windows exe builds |

---

## 3. Project Structure

```
SMPS-TestPlan-Generator/
├── app.py                      # Main Streamlit entry point (multi-page nav)
├── launcher.py                 # PyInstaller entry point
├── requirements.txt            # Python dependencies
├── .gitignore
├── .github/
│   └── workflows/
│       └── build-exe.yml       # GitHub Actions Windows build
├── parser/
│   ├── __init__.py
│   ├── pdf_parser.py           # Core PDF parsing logic
│   ├── spec_extractor.py       # Test item & spec extraction
│   └── type_detector.py        # Product type auto-detection
├── pages/
│   ├── __init__.py
│   ├── upload_parse.py         # Page 1: Upload & Parse
│   ├── testplan_builder.py     # Page 2: Test Plan Builder
│   ├── output_preview.py       # Page 3: Output Preview
│   └── revision_history.py     # Page 4: Revision History
├── export/
│   ├── __init__.py
│   ├── excel_export.py         # Excel test plan export
│   └── pdf_export.py           # PDF test plan export
├── i18n/
│   ├── __init__.py
│   ├── translations.py         # Translation function
│   ├── en.json                 # English
│   ├── ko.json                 # Korean
│   ├── zh.json                 # Chinese
│   └── vi.json                 # Vietnamese
├── data/
│   ├── __init__.py
│   └── storage.py              # Local JSON storage manager
├── docs/
│   └── PLAN.md                 # This file
└── ui_mockup.html              # UI mockup reference
```

---

## 4. Approval Document Structure (Parsing Target)

All Powernet approval documents follow the same structure:

### 4.1 Document Header
- Page 1: Cover page with product info
- Page 3: Table of Contents with section page numbers
- Every page header: `POWERNET | SPECIFICATION | MODEL_NAME | (SECTION NAME)`

### 4.2 Key Sections
| Section | Content | Parse Priority |
|---------|---------|---------------|
| 1. Revision History | Change log | Low |
| **2. Electrical Specification** | **Full electrical specs** | **Critical** |
| 3. Component List | BOM | Low |
| 4-7. Drawings | Schematics, PCB, photos | Skip |
| 8. Test Result | Fuse review, abnormal tests | Medium |
| 9-10. Stress/Edge Data | Component stress analysis | Low |
| 11+. Others | Packing, labels, RoHS, MVT | Low |

### 4.3 Section 2 Structure (Primary Parsing Target)
The "General Specification" sub-document contains:

**Input Requirements (1-1):**
- Input voltage range (90-264VAC)
- Input current, frequency
- Efficiency, PFC
- Standby power (DPMS)
- Leakage current
- Hi-Pot, Insulation resistance

**Output Requirements (2):**
- Power spec table: Output name / Voltage TYP/MIN/MAX / Current MIN/TYP/MAX/PEAK
- Load regulation, Line regulation
- Ripple & Noise
- Protection: OVP / OCP / OTP / SCP
- Overshoot

**LED Output (if applicable, Section 2-2):**
- Number of outputs
- Normal output current (with tolerance)
- ANA dimming range
- Output voltage range
- PWM dimming duty & frequency

**Supplementary (3):**
- Hold-up time
- Turn-on delay, Rising time

**Environmental (1-4):**
- Operating/storage temperature
- Humidity

### 4.4 Product Type Detection
| Indicator | Adapter | TV SMPS + LED |
|-----------|---------|---------------|
| "APPLIED TO" field | "MONITOR" | "TV" / "UHD TV" |
| LED OUTPUT section | Absent | Present (Section 2-2) |
| Output channels | Single (e.g., 24V) | Multi (A13V + Vamp + Vdrv) |
| ANA/PWM dimming | No | Yes |

---

## 5. Parseable Test Items

### 5.1 Common Items (All Product Types)
| # | Test Item | Source in Approval Doc | Spec Format |
|---|-----------|----------------------|-------------|
| 1 | Line Regulation | Section 2, item d | Voltage MIN~MAX at 90-264VAC |
| 2 | Load Regulation | Section 2, item c | Voltage MIN~MAX at MIN~MAX load |
| 3 | Ripple & Noise | Section 2, item e | mVp-p or % |
| 4 | Efficiency | Section 1-1, item f | >= X% |
| 5 | Power Factor | Section 1-1, item i | >= 0.9 |
| 6 | Standby Power (DPMS) | Section 1-1, item h | <= X W |
| 7 | OVP | Section 2, Protection table | Voltage limit |
| 8 | OCP/SCP | Section 2, Protection table | Recovery mode |
| 9 | Hi-Pot Test | Section 1-1, item m | KVac / time / mA |
| 10 | Insulation Resistance | Section 1-1, item n | > 100MΩ |
| 11 | Leakage Current | Section 1-1, item j/k | < X mA |
| 12 | Discharge | MVT section / output spec | 0~5V residual |

### 5.2 LED-Specific Items (TV SMPS + LED only)
| # | Test Item | Source | Spec Format |
|---|-----------|--------|-------------|
| 13 | LED Output (Normal) | Section 2-2, table | Current MIN~MAX (mA) |
| 14 | LED PWM Dimming | Section 2-2, table | Duty 0~100%, Freq Hz |
| 15 | LED ANA Dimming | Section 2-2, table | Current range (mA) |

---

## 6. Test Processes

Three fixed processes. Items are **copied** from the pool (same item can exist in multiple processes).

| Process | Name | Description |
|---------|------|-------------|
| FT#1 | Functional Test #1 | Basic output/safety checks (Hi-Pot, insulation, etc.) |
| FT#2 | Functional Test #2 | Full functional test (regulation, efficiency, LED, etc.) |
| OQC | Outgoing Quality Control | Pre-shipment sample testing |

---

## 7. Output Format

### 7.1 Test Plan Table (Excel/PDF)
Dynamic columns based on model output channels.

**Fixed columns:**
| NO | Test Item | Input Condition | Remarks |

**Dynamic columns (per output channel):**
| Output Condition: {Channel} | Spec MIN: {Channel} | Spec MAX: {Channel} |

**Example for L55S8_HVD (3 channels):**
| NO | Test Item | Input Condition | A13V (Load) | Vamp (Load) | LED (Load) | A13V MIN | A13V MAX | LED MIN | LED MAX | Vdrv MIN | Vdrv MAX | Remarks |

**Example for A24024_FPN (1 channel):**
| NO | Test Item | Input Condition | 24V (Load) | 24V MIN | 24V MAX | Remarks |

### 7.2 Excel Export Details
- Sheet per process (FT#1, FT#2, OQC tabs)
- Header row with model info: Model / Part Number / Revision / Date
- Table with borders, centered alignment
- Modified specs highlighted in yellow background

### 7.3 PDF Export Details
- Landscape orientation for wide tables
- Same table format as Excel
- Model info header block

---

## 8. Multi-Language Support

### 8.1 Scope
- UI labels, buttons, menu items → translated
- Test item names → English only (technical terms, universal)
- Column headers in export → English only
- Error messages → translated

### 8.2 Implementation
- JSON translation files per language
- `t("key")` function wrapping all UI strings
- Language selector in sidebar dropdown
- Language preference saved to local config

---

## 9. Local Data Storage

### 9.1 Storage Location
```
~/.smps-testplan-generator/
├── config.json              # App settings (language, etc.)
└── projects/
    ├── L55S8_HVD_BN44-01432A/
    │   ├── RA/
    │   │   ├── parsed.json      # Parsed test items & specs
    │   │   ├── testplan.json    # Builder state (process assignments)
    │   │   └── approval.pdf     # Original PDF (optional copy)
    │   └── RB/
    │       ├── parsed.json
    │       └── testplan.json
    └── A24024_FPN_BN44-01369A/
        ├── RA/
        └── RB/
```

### 9.2 parsed.json Schema
```json
{
  "model_name": "L55S8_HVD",
  "part_number": "BN44-01432A",
  "product_type": "TV SMPS + LED",
  "revision": "R.A",
  "applied_to": "55\" UHD TV",
  "input_voltage": "90~264VAC",
  "parse_date": "2026-04-25",
  "output_channels": [
    {
      "name": "A13V",
      "voltage_typ": 13.0,
      "voltage_min": 12.35,
      "voltage_max": 13.65,
      "current_min": 0.0,
      "current_typ": 3.59,
      "current_max": 6.39,
      "current_peak": 7.00
    },
    {
      "name": "Vamp",
      "voltage_typ": 13.0,
      "voltage_min": 12.35,
      "voltage_max": 13.65,
      "current_min": 0.0,
      "current_typ": 0.28,
      "current_max": 2.23,
      "current_peak": 3.64
    },
    {
      "name": "Vdrv (LED)",
      "voltage_typ": 111.6,
      "voltage_min": 100.4,
      "voltage_max": 122.8,
      "current_typ": 0.7,
      "current_min": 0.6755,
      "current_max": 0.7245
    }
  ],
  "test_items": [
    {
      "id": "line_regulation",
      "name": "Line Regulation",
      "category": "voltage",
      "input_condition": "AC90V~264V",
      "output_load": "TYP Load",
      "specs": {
        "A13V": {"min": 12.35, "max": 13.65, "unit": "V"},
        "Vamp": {"min": 12.35, "max": 13.65, "unit": "V"},
        "LED": {"min": 675.5, "max": 724.5, "unit": "mA"},
        "Vdrv": {"min": 100.4, "max": 122.8, "unit": "V"}
      },
      "remarks": "90~264VAC, 25C"
    }
  ]
}
```

### 9.3 testplan.json Schema
```json
{
  "model_name": "L55S8_HVD",
  "part_number": "BN44-01432A",
  "revision": "R.A",
  "created_date": "2026-04-25",
  "modified_date": "2026-04-25",
  "processes": {
    "FT1": {
      "items": [
        {
          "item_id": "hipot",
          "order": 1,
          "spec_overrides": {}
        }
      ]
    },
    "FT2": {
      "items": [
        {
          "item_id": "line_regulation",
          "order": 1,
          "spec_overrides": {
            "LED": {"min": 680, "max": 720}
          }
        }
      ]
    },
    "OQC": {
      "items": []
    }
  }
}
```

---

## 10. Revision Comparison

### 10.1 Comparison Logic
1. Load parsed.json for two revisions of the same model
2. Compare test_items by id
3. For each matching item, compare spec values
4. Flag: Added / Removed / Changed (with old → new values)

### 10.2 Display
- Side-by-side table: Test Item | Parameter | Rev A | Rev B | Change
- Changed values highlighted in red background
- Unchanged shown in green "No Change"
- New items shown in blue
- Removed items shown in gray strikethrough

---

## 11. Development Phases

### Phase 1: Core (MVP)
- [x] Project structure setup
- [ ] PDF parser (Section 2 extraction)
- [ ] Upload & Parse page (product info + test items display)
- [ ] Basic Test Plan Builder (tab switching, item list)
- [ ] Output Preview (table display)

### Phase 2: Export & Edit
- [ ] Excel export with dynamic columns
- [ ] PDF export
- [ ] Spec editing in Builder
- [ ] Drag-and-drop item reordering

### Phase 3: Data Management
- [ ] Local JSON storage
- [ ] Revision history page
- [ ] Revision comparison

### Phase 4: Polish
- [ ] Multi-language support (EN/KO/ZH/VI)
- [ ] PyInstaller build + GitHub Actions
- [ ] Error handling & edge cases
- [ ] Testing with multiple approval documents

---

## 12. Build & Deployment

### 12.1 Local Development
```bash
pip install -r requirements.txt
streamlit run app.py
```

### 12.2 Windows EXE Build
```bash
pyinstaller --noconfirm --onedir --console --name SMPS_TestPlan_Generator \
  --add-data "app.py;." \
  --add-data "pages;pages" \
  --add-data "parser;parser" \
  --add-data "export;export" \
  --add-data "i18n;i18n" \
  --add-data "data;data" \
  --copy-metadata streamlit \
  --copy-metadata altair \
  --copy-metadata pandas \
  --copy-metadata numpy \
  --collect-all streamlit \
  --collect-submodules pdfplumber \
  launcher.py
```

### 12.3 GitHub Actions
Automated build on push to main. Artifact: `SMPS_TestPlan_Generator_Windows/`
