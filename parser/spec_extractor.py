"""
Extract test items and specs from parsed PDF data.
Targets Section 2 (Electrical Specification) of Powernet approval documents.
"""

import re
from typing import Optional


def extract_product_info(pages: list[dict]) -> dict:
    """Extract model name, part number, revision, applied_to from first pages."""
    info = {
        "model_name": "",
        "part_number": "",
        "revision": "",
        "applied_to": "",
        "maker": "POWERNET",
        "input_voltage": "",
    }

    # Scan first 10 pages for product info
    for p in pages[:10]:
        text = p["text"]

        # Model name - multiple patterns for Powernet documents
        if not info["model_name"]:
            # Pattern 1: "MODEL NAME A24024_FPN" (General Spec header)
            m = re.search(r"MODEL\s*NAME\s+([A-Z0-9_\-]+(?:_[A-Z0-9]+)*)", text, re.IGNORECASE)
            if m:
                info["model_name"] = m.group(1).strip()
            # Pattern 2: "Maker P/N A24024_FPN" (cover page)
            if not info["model_name"]:
                m = re.search(r"(?:Maker\s*)?P/?N\s+([A-Z][A-Z0-9_\-]+(?:_[A-Z0-9]+)*)", text)
                if m and "BN" not in m.group(1):
                    info["model_name"] = m.group(1).strip()
            # Pattern 3: "POWERNET A24024_FPN" (header line)
            if not info["model_name"]:
                m = re.search(r"POWERNET\s+([A-Z][A-Z0-9_\-]+(?:_[A-Z0-9]+)*)", text)
                if m:
                    info["model_name"] = m.group(1).strip()

        # Part number (BN44-XXXXX pattern)
        if not info["part_number"]:
            m = re.search(r"(BN\d{2}-\d{4,5}[A-Z]?)", text)
            if m:
                info["part_number"] = m.group(1)

        # Revision - specific patterns to avoid matching "REV.DATE" or "REVISION HISTORY"
        if not info["revision"]:
            # Pattern 1: "REFERENCE REV R.B" (cover page format)
            m = re.search(r"REFERENCE\s+REV\s+R\.([A-Z])", text, re.IGNORECASE)
            if m:
                info["revision"] = f"R.{m.group(1).upper()}"
            # Pattern 2: "REV R.A" or "REV R.B" (not followed by DATE/date)
            if not info["revision"]:
                m = re.search(r"\bREV\s+R\.([A-Z])\b", text, re.IGNORECASE)
                if m:
                    info["revision"] = f"R.{m.group(1).upper()}"
            # Pattern 3: standalone R.A / R.B followed by space or word boundary
            if not info["revision"]:
                m = re.search(r"\bR\.([A-Z])\s+(?:APPROVAL|정식|승인)", text, re.IGNORECASE)
                if m:
                    info["revision"] = f"R.{m.group(1).upper()}"
            # Pattern 4: R.A / R.B at start of line or after whitespace
            if not info["revision"]:
                m = re.search(r"(?:^|\s)R\.([A-Z])\s", text, re.MULTILINE)
                if m:
                    info["revision"] = f"R.{m.group(1).upper()}"

        # Applied to
        if not info["applied_to"]:
            m = re.search(r"APPLIED\s*TO\s*[:\s]*(.+?)(?:\n|$)", text, re.IGNORECASE)
            if m:
                info["applied_to"] = m.group(1).strip().strip(":")

    return info


def extract_input_specs(pages: list[dict]) -> dict:
    """Extract input electrical specifications (voltage, current, efficiency, etc.)."""
    specs = {
        "input_voltage": "",
        "input_current": "",
        "input_frequency": "",
        "efficiency": "",
        "power_factor": "",
        "standby_power": "",
        "leakage_current_nc": "",
        "leakage_current_anc": "",
        "hipot_primary_secondary": "",
        "hipot_primary_fg": "",
        "insulation_resistance": "",
        "inrush_current": "",
    }

    # Use newline-joined text so [^\n] patterns work correctly
    combined_text = "\n".join(p["text"] for p in pages)

    # Input voltage range - multiple patterns
    for pat in [
        r"AC\s*(\d+\s*[~\-]\s*\d+\s*V(?:AC)?)",
        r"(\d+\s*V?ac?\s*[~\-]\s*\d+\s*V?ac)",
        r"(?:INPUT|Input)\s*(?:VOLTAGE|Voltage).*?(\d+\s*[~\-]\s*\d+\s*V(?:AC)?)",
    ]:
        m = re.search(pat, combined_text, re.IGNORECASE)
        if m and not specs["input_voltage"]:
            specs["input_voltage"] = m.group(1).strip()

    # Efficiency
    m = re.search(r"(?:EFFICIENCY|Efficiency)[^\n]*?(\d{2,3}(?:\.\d+)?)\s*%", combined_text, re.IGNORECASE)
    if m:
        specs["efficiency"] = f"≥ {m.group(1)}%"

    # Power factor - "Min 0.9(90%)" or ">= 0.9" (may span across lines in table)
    for pat in [
        r"Min\s+(0\.\d+)\s*\(\d+%\)",  # "Min 0.9(90%)"
        r"(?:POWER\s*FACTOR|PFC|P\.F)[^\n]*?(?:Min|≥|>=)\s*(0?\.\d+)",
        r"(?:POWER\s*FACTOR|PFC)[^\n]*?(\d\.\d+)",
    ]:
        m = re.search(pat, combined_text, re.IGNORECASE)
        if m and not specs["power_factor"]:
            specs["power_factor"] = f"≥ {m.group(1).strip()}"

    # Standby power / DPMS - "0.17W MAX" or "≤ 0.5W"
    # The value often appears on the next line after the DPMS heading
    for pat in [
        r"DPMS[\s\S]{0,200}?(\d+\.?\d*)\s*W\s*(?:MAX|Max)",
        r"(?:STAND[\s\-]*BY|Standby)\s*(?:POWER)?[\s\S]{0,100}?(\d+\.?\d*)\s*W",
        r"No\s*Load\s+(\d+\.?\d*)\s*W\s*MAX",
    ]:
        m = re.search(pat, combined_text, re.IGNORECASE)
        if m and not specs["standby_power"]:
            specs["standby_power"] = f"≤ {m.group(1).strip()}W"

    # Hi-Pot: "3.0KVac" or "3.0KVac(4.3KVdc)" - search line by line
    for pat in [
        r"(?:Primary\s*To\s*Secondary|P[\-\s]*S)\s+(\d+\.?\d*\s*KV\s*ac)",
        r"(\d+\.?\d*\s*KV\s*ac)\s*\(",
        r"(?:Hi[\-\s]*Pot|HIPOT|Dielectric)[^\n]*?(\d+\.?\d*\s*KV\s*(?:ac|AC)?)",
    ]:
        m = re.search(pat, combined_text, re.IGNORECASE)
        if m and not specs["hipot_primary_secondary"]:
            specs["hipot_primary_secondary"] = m.group(1).strip()

    # Insulation resistance
    for pat in [
        r"(?:INSULATION\s*RESISTANCE)[^\n]*?(?:≥|>=|>|Min)?\s*(\d+\.?\d*)\s*MΩ",
        r"(?:INSULATION\s*RESISTANCE)[^\n]*?(?:≥|>=|>|Min)?\s*(\d+\.?\d*)\s*M\s*(?:ohm|Ω)",
    ]:
        m = re.search(pat, combined_text, re.IGNORECASE)
        if m and not specs["insulation_resistance"]:
            specs["insulation_resistance"] = f"≥ {m.group(1).strip()}MΩ"

    # Leakage current - "0.25mA Max" or "Earth Leakage Current. 0.25mA Max"
    for pat in [
        r"(\d+\.?\d*)\s*mA\s*Max\s*\(",  # "0.25mA Max (264V"
        r"(?:Earth\s*)?[Ll]eakage\s*[Cc]urrent[^\n]*?(\d+\.?\d*)\s*mA",
        r"(?:LEAKAGE\s*CURRENT)[^\n]*?(?:≤|<=|<)\s*(\d+\.?\d*)\s*mA",
    ]:
        m = re.search(pat, combined_text, re.IGNORECASE)
        if m and not specs["leakage_current_nc"]:
            specs["leakage_current_nc"] = f"≤ {m.group(1).strip()}mA"

    return specs


def _parse_voltage(val_str: str) -> float:
    """Parse voltage value from strings like '+22.8Vdc', '+24.0VDC', '22.8'."""
    if not val_str:
        return 0.0
    cleaned = re.sub(r"[+\s]", "", str(val_str))
    m = re.search(r"([\d.]+)", cleaned)
    return float(m.group(1)) if m else 0.0


def _parse_current(val_str: str) -> float:
    """Parse current value from strings like '10.0A', '11.0A-', '0.00A'."""
    if not val_str:
        return 0.0
    m = re.search(r"([\d.]+)", str(val_str))
    return float(m.group(1)) if m else 0.0


def extract_output_channels(pages: list[dict], tables: list[dict]) -> list[dict]:
    """Extract output channel specifications from tables and text."""
    channels = []

    # Try to extract from tables first
    for tbl_info in tables:
        tbl = tbl_info.get("data", [])
        if not tbl or len(tbl) < 2:
            continue

        # Detect Powernet output channel table format:
        # Row 0: ['Output\nName', 'Output Voltage', None, None, 'Output Current', ...]
        # Row 1: [None, 'Minimum\nVoltage(V)', 'Output\nVoltage(V)', 'Maximum\nVoltage(V)', 'Min', 'Typical', 'Max', 'Peak', ...]
        # Row 2+: ['24V', '+22.8Vdc', '+24.0Vdc', '+25.2Vdc', '0.00A', '10.0A', '11.0A-', '14.0A-', ...]
        row0_str = " ".join(str(c or "") for c in tbl[0]).upper()

        if "OUTPUT" in row0_str and ("VOLTAGE" in row0_str or "CURRENT" in row0_str) and "NAME" in row0_str:
            # This is the main output channel table with 2-row header
            header_row_count = 1
            if len(tbl) > 1:
                row1_str = " ".join(str(c or "") for c in tbl[1]).upper()
                if "MINIMUM" in row1_str or "MIN" in row1_str or "TYPICAL" in row1_str:
                    header_row_count = 2

            h1 = tbl[1] if header_row_count == 2 and len(tbl) > 1 else None
            for row in tbl[header_row_count:]:
                if not row or not row[0]:
                    continue
                name = str(row[0]).strip()
                # Skip notes/footnotes
                if len(name) > 30 or name.startswith("1.") or name.startswith("Note"):
                    continue
                if not name or not re.search(r"[A-Za-z0-9]", name):
                    continue

                ch = _parse_powernet_channel_row(name, row, h1)
                if ch:
                    channels.append(ch)

            if channels:
                break

    # If no channels from tables, try text parsing
    if not channels:
        channels = _extract_channels_from_text(pages)

    return channels


def _parse_powernet_channel_row(name: str, row: list, header_row1: list = None) -> Optional[dict]:
    """
    Parse a channel row from Powernet's output table.
    Handles two known formats:

    Format A (Adapter):
      [name, min_v, typ_v, max_v, min_i, typ_i, max_i, peak_i, ...]

    Format B (TV SMPS):
      [name, typ_v, variable_range, min_i, typ_i, max_i, peak_i, ...]
      where variable_range = "12.35V\\n~ 13.65V"
    """
    ch = {
        "name": name,
        "voltage_typ": 0.0,
        "voltage_min": 0.0,
        "voltage_max": 0.0,
        "current_min": 0.0,
        "current_typ": 0.0,
        "current_max": 0.0,
        "current_peak": 0.0,
    }

    # Detect format by checking header row or cell content
    # Format B indicator: column 2 contains "~" (voltage range like "12.35V\n~ 13.65V")
    col2_str = str(row[2]) if len(row) > 2 and row[2] else ""
    is_format_b = "~" in col2_str or "Variable" in col2_str

    # Also check header for "Variable" or "Range"
    if header_row1:
        h1_str = " ".join(str(c or "") for c in header_row1).upper()
        if "VARIABLE" in h1_str or "RANGE" in h1_str:
            is_format_b = True

    if is_format_b:
        # Format B: [name, typ_v, range_v, min_i, typ_i, max_i, peak_i, ...]
        if len(row) > 1:
            ch["voltage_typ"] = _parse_voltage(row[1])
        if len(row) > 2 and row[2]:
            # Parse "12.35V\n~ 13.65V" or "12.35V ~ 13.65V"
            range_str = str(row[2]).replace("\n", " ")
            nums = re.findall(r"(\d+\.?\d*)", range_str)
            if len(nums) >= 2:
                ch["voltage_min"] = float(nums[0])
                ch["voltage_max"] = float(nums[1])
            elif nums:
                ch["voltage_min"] = float(nums[0])
        if len(row) > 3:
            ch["current_min"] = _parse_current(row[3])
        if len(row) > 4:
            ch["current_typ"] = _parse_current(row[4])
        if len(row) > 5:
            ch["current_max"] = _parse_current(row[5])
        if len(row) > 6:
            ch["current_peak"] = _parse_current(row[6])
    else:
        # Format A: [name, min_v, typ_v, max_v, min_i, typ_i, max_i, peak_i, ...]
        if len(row) > 1:
            ch["voltage_min"] = _parse_voltage(row[1])
        if len(row) > 2:
            ch["voltage_typ"] = _parse_voltage(row[2])
        if len(row) > 3:
            ch["voltage_max"] = _parse_voltage(row[3])
        if len(row) > 4:
            ch["current_min"] = _parse_current(row[4])
        if len(row) > 5:
            ch["current_typ"] = _parse_current(row[5])
        if len(row) > 6:
            ch["current_max"] = _parse_current(row[6])
        if len(row) > 7:
            ch["current_peak"] = _parse_current(row[7])

    return ch if ch["voltage_typ"] > 0 or ch["current_max"] > 0 else None


def _extract_channels_from_text(pages: list[dict]) -> list[dict]:
    """Fallback: extract channel info from text when tables fail."""
    channels = []
    combined = " ".join(p["text"] for p in pages)

    # Look for patterns like "OUTPUT: 24V / 10A" or "A13V: 13.0V ±5%"
    pattern = r"(?:OUTPUT\s*(?:NAME)?|CH\d+)\s*[:\s]+([A-Za-z0-9]+(?:V)?)\s*.*?(\d+\.?\d*)\s*V"
    matches = re.finditer(pattern, combined, re.IGNORECASE)
    for m in matches:
        name = m.group(1).strip()
        voltage = float(m.group(2))
        channels.append({
            "name": name,
            "voltage_typ": voltage,
            "voltage_min": round(voltage * 0.95, 2),
            "voltage_max": round(voltage * 1.05, 2),
            "current_min": 0.0,
            "current_typ": 0.0,
            "current_max": 0.0,
            "current_peak": 0.0,
        })

    return channels


def extract_protection_specs(pages: list[dict], tables: list[dict] = None) -> dict:
    """Extract OVP, OCP, SCP specs from text and tables."""
    specs = {"ovp": {}, "ocp": {}, "scp": {}}
    combined = " ".join(p["text"] for p in pages)

    # OVP - from text: "Limit Voltage" or "OVP" patterns
    for pat in [
        r"(?:OVP|Over\s*Voltage\s*Protection)[^\n]*?([\d.]+)\s*[~\-]\s*([\d.]+)\s*V",
        r"Limit\s*Voltage[^\n]*?([\d.]+)\s*V",
    ]:
        m = re.search(pat, combined, re.IGNORECASE)
        if m and not specs["ovp"]:
            if m.lastindex >= 2:
                specs["ovp"] = {"min": float(m.group(1)), "max": float(m.group(2)), "unit": "V"}
            else:
                val = float(m.group(1))
                specs["ovp"] = {"min": 0, "max": val, "unit": "V"}

    # OVP from tables: ['Output Voltage', 'Limit Voltage', 'Condition']
    if tables and not specs["ovp"]:
        for tbl_info in tables:
            tbl = tbl_info.get("data", [])
            if not tbl or len(tbl) < 2:
                continue
            row0_str = " ".join(str(c or "") for c in tbl[0]).upper()
            if "LIMIT" in row0_str and "VOLTAGE" in row0_str:
                for row in tbl[1:]:
                    if row and len(row) >= 2 and row[1]:
                        limit_v = _parse_voltage(str(row[1]))
                        if limit_v > 0:
                            specs["ovp"] = {"min": 0, "max": limit_v, "unit": "V"}
                            break

    # OCP - text patterns
    for pat in [
        r"(?:OCP|Over\s*Current)[^\n]*?([\d.]+)\s*[~\-]\s*([\d.]+)\s*(?:%|A)",
        r"(?:No\s*Damage|Auto\s*Recovery)",
    ]:
        m = re.search(pat, combined, re.IGNORECASE)
        if m and not specs["ocp"]:
            if m.lastindex and m.lastindex >= 2:
                specs["ocp"] = {"min": float(m.group(1)), "max": float(m.group(2)), "unit": "%"}
            else:
                specs["ocp"] = {"min": 110, "max": 180, "unit": "%"}

    # SCP
    m = re.search(r"(?:SCP|Short\s*Circuit)[^\n]*?(Auto\s*Recovery|LATCH|HICCUP)", combined, re.IGNORECASE)
    if m:
        specs["scp"] = {"mode": m.group(1).strip()}

    # Also check for "No Damage Auto Recovery" pattern in OCP tables
    if tables and not specs["scp"]:
        for tbl_info in tables:
            tbl = tbl_info.get("data", [])
            for row in tbl:
                row_str = " ".join(str(c or "") for c in row).upper()
                if "AUTO RECOVERY" in row_str or "NO DAMAGE" in row_str:
                    specs["scp"] = {"mode": "Auto Recovery"}
                    break

    return specs


def extract_led_specs(pages: list[dict]) -> Optional[dict]:
    """Extract LED output specs if present (TV SMPS + LED models)."""
    combined = " ".join(p["text"] for p in pages)

    if "LED OUTPUT" not in combined.upper() and "LED DRIVER" not in combined.upper():
        return None

    led = {
        "num_outputs": 0,
        "normal_current": {"typ": 0.0, "min": 0.0, "max": 0.0, "unit": "mA"},
        "ana_dimming": {"min": 0.0, "max": 0.0, "unit": "mA"},
        "pwm_dimming": {"duty_min": 0.0, "duty_max": 100.0, "freq": 0, "unit": "Hz"},
        "output_voltage": {"min": 0.0, "max": 0.0, "unit": "V"},
    }

    # Number of LED outputs
    m = re.search(r"(?:NUMBER|No\.?\s*of)\s*(?:OF\s*)?(?:LED\s*)?OUTPUT\s*[:\s]*(\d+)", combined, re.IGNORECASE)
    if m:
        led["num_outputs"] = int(m.group(1))

    # Normal current
    m = re.search(r"(?:NORMAL|RATED)\s*(?:OUTPUT\s*)?CURRENT\s*[:\s]*([\d.]+)\s*mA", combined, re.IGNORECASE)
    if m:
        led["normal_current"]["typ"] = float(m.group(1))

    # ANA dimming range
    m = re.search(r"ANA(?:LOG)?\s*DIMMING\s*.*?([\d.]+)\s*[~\-]\s*([\d.]+)\s*mA", combined, re.IGNORECASE)
    if m:
        led["ana_dimming"]["min"] = float(m.group(1))
        led["ana_dimming"]["max"] = float(m.group(2))

    # PWM dimming
    m = re.search(r"PWM\s*DIMMING\s*.*?DUTY\s*[:\s]*([\d.]+)\s*[~\-]\s*([\d.]+)\s*%", combined, re.IGNORECASE)
    if m:
        led["pwm_dimming"]["duty_min"] = float(m.group(1))
        led["pwm_dimming"]["duty_max"] = float(m.group(2))

    m_freq = re.search(r"PWM\s*.*?(?:FREQ|FREQUENCY)\s*[:\s]*([\d]+)\s*Hz", combined, re.IGNORECASE)
    if m_freq:
        led["pwm_dimming"]["freq"] = int(m_freq.group(1))

    return led


def build_test_items(
    input_specs: dict,
    output_channels: list[dict],
    protection_specs: dict,
    led_specs: Optional[dict],
    product_type: str,
) -> list[dict]:
    """Build the full list of test items with specs from parsed data."""
    items = []

    channel_names = [ch["name"] for ch in output_channels]

    # 1. Line Regulation
    line_reg_specs = {}
    for ch in output_channels:
        line_reg_specs[ch["name"]] = {
            "min": ch["voltage_min"],
            "max": ch["voltage_max"],
            "unit": "V",
        }
    items.append({
        "id": "line_regulation",
        "name": "Line Regulation",
        "category": "voltage",
        "input_condition": input_specs.get("input_voltage", "AC 90~264V"),
        "output_load": "TYP Load",
        "specs": line_reg_specs,
        "remarks": f"{input_specs.get('input_voltage', '90~264VAC')}, 25°C",
    })

    # 2. Load Regulation
    load_reg_specs = {}
    for ch in output_channels:
        load_reg_specs[ch["name"]] = {
            "min": ch["voltage_min"],
            "max": ch["voltage_max"],
            "unit": "V",
        }
    items.append({
        "id": "load_regulation",
        "name": "Load Regulation",
        "category": "voltage",
        "input_condition": "AC 230V",
        "output_load": "MIN~MAX Load",
        "specs": load_reg_specs,
        "remarks": "230VAC, Min~Max Load",
    })

    # 3. Ripple & Noise
    ripple_specs = {}
    for ch in output_channels:
        # Default 1% of output voltage or 200mVp-p
        ripple_max = max(ch["voltage_typ"] * 0.01 * 1000, 200)
        ripple_specs[ch["name"]] = {
            "min": 0,
            "max": round(ripple_max, 1),
            "unit": "mVp-p",
        }
    items.append({
        "id": "ripple_noise",
        "name": "Ripple & Noise",
        "category": "voltage",
        "input_condition": "AC 230V",
        "output_load": "MAX Load",
        "specs": ripple_specs,
        "remarks": "20MHz BW",
    })

    # 4. Efficiency
    items.append({
        "id": "efficiency",
        "name": "Efficiency",
        "category": "power",
        "input_condition": "AC 230V",
        "output_load": "MAX Load",
        "specs": {"_global": {"min": 0, "max": 0, "value": input_specs.get("efficiency", "≥ 87%"), "unit": "%"}},
        "remarks": "230VAC, Max Load, 25°C",
    })

    # 5. Power Factor
    if input_specs.get("power_factor"):
        items.append({
            "id": "power_factor",
            "name": "Power Factor",
            "category": "power",
            "input_condition": "AC 230V",
            "output_load": "MAX Load",
            "specs": {"_global": {"min": 0, "max": 0, "value": input_specs.get("power_factor", "≥ 0.9"), "unit": ""}},
            "remarks": "230VAC, Max Load",
        })

    # 6. Standby Power (DPMS)
    if input_specs.get("standby_power"):
        items.append({
            "id": "standby_power",
            "name": "Standby Power (DPMS)",
            "category": "power",
            "input_condition": "AC 230V",
            "output_load": "No Load",
            "specs": {"_global": {"min": 0, "max": 0, "value": input_specs.get("standby_power", "≤ 0.5W"), "unit": "W"}},
            "remarks": "230VAC, DPMS mode",
        })

    # 7. OVP
    if protection_specs.get("ovp"):
        ovp = protection_specs["ovp"]
        ovp_specs = {}
        for ch in output_channels:
            ovp_specs[ch["name"]] = {
                "min": ovp.get("min", 0),
                "max": ovp.get("max", 0),
                "unit": ovp.get("unit", "V"),
            }
        items.append({
            "id": "ovp",
            "name": "OVP (Over Voltage Protection)",
            "category": "safety",
            "input_condition": "AC 230V",
            "output_load": "MAX Load",
            "specs": ovp_specs,
            "remarks": "Latch / Auto Recovery",
        })

    # 8. OCP
    if protection_specs.get("ocp"):
        ocp = protection_specs["ocp"]
        items.append({
            "id": "ocp",
            "name": "OCP (Over Current Protection)",
            "category": "safety",
            "input_condition": "AC 230V",
            "output_load": "> MAX Load",
            "specs": {"_global": {
                "min": ocp.get("min", 110),
                "max": ocp.get("max", 180),
                "unit": ocp.get("unit", "%"),
            }},
            "remarks": "% of rated load",
        })

    # 9. SCP
    if protection_specs.get("scp"):
        items.append({
            "id": "scp",
            "name": "SCP (Short Circuit Protection)",
            "category": "safety",
            "input_condition": "AC 230V",
            "output_load": "Short Circuit",
            "specs": {"_global": {"min": 0, "max": 0, "value": protection_specs["scp"].get("mode", "Auto Recovery"), "unit": ""}},
            "remarks": "All outputs shorted",
        })

    # 10. Hi-Pot Test
    if input_specs.get("hipot_primary_secondary"):
        items.append({
            "id": "hipot",
            "name": "Hi-Pot Test",
            "category": "safety",
            "input_condition": input_specs.get("hipot_primary_secondary", "3.0KVac"),
            "output_load": "No Load",
            "specs": {"_global": {
                "min": 0, "max": 0,
                "value": f"{input_specs['hipot_primary_secondary']} / 10mA / 1sec",
                "unit": "",
            }},
            "remarks": "Primary-Secondary, Primary-FG",
        })

    # 11. Insulation Resistance
    if input_specs.get("insulation_resistance"):
        items.append({
            "id": "insulation_resistance",
            "name": "Insulation Resistance",
            "category": "safety",
            "input_condition": "DC 500V",
            "output_load": "No Load",
            "specs": {"_global": {
                "min": 0, "max": 0,
                "value": input_specs.get("insulation_resistance", "≥ 100MΩ"),
                "unit": "MΩ",
            }},
            "remarks": "Primary-Secondary",
        })

    # 12. Leakage Current
    if input_specs.get("leakage_current_nc"):
        items.append({
            "id": "leakage_current",
            "name": "Leakage Current",
            "category": "safety",
            "input_condition": "AC 264V",
            "output_load": "MAX Load",
            "specs": {"_global": {
                "min": 0, "max": 0,
                "value": input_specs.get("leakage_current_nc", "≤ 3.5mA"),
                "unit": "mA",
            }},
            "remarks": "N.C condition",
        })

    # 13. Discharge
    items.append({
        "id": "discharge",
        "name": "Discharge",
        "category": "safety",
        "input_condition": "AC 230V",
        "output_load": "No Load",
        "specs": {"_global": {"min": 0, "max": 5.0, "value": "", "unit": "V"}},
        "remarks": "Residual voltage after AC off",
    })

    # LED-specific items
    if led_specs and product_type in ("TV SMPS + LED", "LED SMPS"):
        # 14. LED Output (Normal)
        items.append({
            "id": "led_output",
            "name": "LED Output (Normal)",
            "category": "current",
            "input_condition": "AC 230V",
            "output_load": "LED Load",
            "specs": {"LED": {
                "min": led_specs["normal_current"].get("min", 0),
                "max": led_specs["normal_current"].get("max", 0),
                "unit": "mA",
            }},
            "remarks": f"{led_specs.get('num_outputs', '')} outputs",
        })

        # 15. PWM Dimming
        if led_specs["pwm_dimming"].get("freq", 0) > 0:
            items.append({
                "id": "pwm_dimming",
                "name": "PWM Dimming",
                "category": "current",
                "input_condition": "AC 230V",
                "output_load": "LED Load",
                "specs": {"LED": {
                    "min": led_specs["pwm_dimming"]["duty_min"],
                    "max": led_specs["pwm_dimming"]["duty_max"],
                    "unit": "%",
                    "freq": led_specs["pwm_dimming"]["freq"],
                }},
                "remarks": f"PWM {led_specs['pwm_dimming']['freq']}Hz",
            })

        # 16. ANA Dimming
        if led_specs["ana_dimming"].get("max", 0) > 0:
            items.append({
                "id": "ana_dimming",
                "name": "ANA Dimming",
                "category": "current",
                "input_condition": "AC 230V",
                "output_load": "LED Load",
                "specs": {"LED": {
                    "min": led_specs["ana_dimming"]["min"],
                    "max": led_specs["ana_dimming"]["max"],
                    "unit": "mA",
                }},
                "remarks": "Analog dimming range",
            })

    return items


def extract_all_specs(pages: list[dict], spec_pages: list[dict], spec_tables: list[dict]) -> dict:
    """
    Main entry point: extract all specs from parsed document.
    Returns structured data ready for UI display.
    """
    from parser.type_detector import detect_product_type

    product_info = extract_product_info(pages)
    input_specs = extract_input_specs(spec_pages)
    output_channels = extract_output_channels(spec_pages, spec_tables)
    protection_specs = extract_protection_specs(spec_pages, spec_tables)
    led_specs = extract_led_specs(spec_pages)

    product_type = detect_product_type(pages, output_channels, led_specs)
    product_info["product_type"] = product_type
    product_info["input_voltage"] = input_specs.get("input_voltage", "")

    test_items = build_test_items(
        input_specs, output_channels, protection_specs, led_specs, product_type
    )

    return {
        "product_info": product_info,
        "input_specs": input_specs,
        "output_channels": output_channels,
        "protection_specs": protection_specs,
        "led_specs": led_specs,
        "test_items": test_items,
    }
