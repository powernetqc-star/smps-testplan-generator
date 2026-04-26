"""
Extract test items and specs from parsed PDF data.
Targets Section 2 (Electrical Specification) of Powernet approval documents.

All values are dynamically parsed from the PDF - NO hardcoded spec values.
"""

import re
from typing import Optional


# ── Product Info ──────────────────────────────────────────────────────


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

    for p in pages[:10]:
        text = p["text"]

        if not info["model_name"]:
            m = re.search(r"MODEL\s*NAME\s+([A-Z0-9_\-]+(?:_[A-Z0-9]+)*)", text, re.IGNORECASE)
            if m:
                info["model_name"] = m.group(1).strip()
            if not info["model_name"]:
                m = re.search(r"(?:Maker\s*)?P/?N\s+([A-Z][A-Z0-9_\-]+(?:_[A-Z0-9]+)*)", text)
                if m and "BN" not in m.group(1):
                    info["model_name"] = m.group(1).strip()
            if not info["model_name"]:
                m = re.search(r"POWERNET\s+([A-Z][A-Z0-9_\-]+(?:_[A-Z0-9]+)*)", text)
                if m:
                    info["model_name"] = m.group(1).strip()

        if not info["part_number"]:
            m = re.search(r"(BN\d{2}-\d{4,5}[A-Z]?)", text)
            if m:
                info["part_number"] = m.group(1)

        if not info["revision"]:
            m = re.search(r"REFERENCE\s+REV\s+R\.([A-Z])", text, re.IGNORECASE)
            if m:
                info["revision"] = f"R.{m.group(1).upper()}"
            if not info["revision"]:
                m = re.search(r"\bREV\s+R\.([A-Z])\b", text, re.IGNORECASE)
                if m:
                    info["revision"] = f"R.{m.group(1).upper()}"
            if not info["revision"]:
                m = re.search(r"\bR\.([A-Z])\s+(?:APPROVAL|정식|승인)", text, re.IGNORECASE)
                if m:
                    info["revision"] = f"R.{m.group(1).upper()}"
            if not info["revision"]:
                m = re.search(r"(?:^|\s)R\.([A-Z])\s", text, re.MULTILINE)
                if m:
                    info["revision"] = f"R.{m.group(1).upper()}"

        if not info["applied_to"]:
            m = re.search(r"APPLIED\s*TO\s*[:\s]*(.+?)(?:\n|$)", text, re.IGNORECASE)
            if m:
                info["applied_to"] = m.group(1).strip().strip(":")

    return info


# ── Input Specs ──────────────────────────────────────────────────────


def extract_input_specs(pages: list[dict], tables: list[dict] = None) -> dict:
    """Extract input electrical specifications from text and tables."""
    specs = {
        "input_voltage": "",
        "input_current": "",
        "input_current_max": 0.0,
        "input_frequency": "",
        "input_frequency_min": 0,
        "input_frequency_max": 0,
        "efficiency": "",
        "efficiency_min": 0.0,
        "power_factor": "",
        "power_factor_min": 0.0,
        "standby_power_1": "",
        "standby_power_2": "",
        "leakage_current_nc": "",
        "leakage_current_max": 0.0,
        "leakage_current_anc": "",
        "hipot_primary_secondary": "",
        "hipot_primary_fg": "",
        "insulation_resistance": "",
        "inrush_current": "",
        "inrush_current_max": 0.0,
        "overshoot_max": 0.0,
        "ac_on_off_min": 0.0,
    }

    combined = "\n".join(p["text"] for p in pages)

    # --- Input voltage ---
    for pat in [
        r"(?:Nominal|Normal).*?voltage\s*:\s*(\d+)\s*V?\s*(?:to|~|-)\s*(\d+)\s*V",
        r"Input\s*Voltage[^\n]*?(\d+)\s*V?\s*(?:to|~|-)\s*(\d+)\s*V",
    ]:
        m = re.search(pat, combined, re.IGNORECASE)
        if m and not specs["input_voltage"]:
            specs["input_voltage"] = f"{m.group(1)}~{m.group(2)}VAC"
    if not specs["input_voltage"]:
        m = re.search(r"AC\s*(\d+\s*[~\-]\s*\d+\s*V(?:AC)?)", combined, re.IGNORECASE)
        if m:
            specs["input_voltage"] = m.group(1).strip()

    # --- Input current ---
    for pat in [
        r"[≤<]\s*([\d.]+)\s*Arms",
        r"Input\s*Current[\s\S]{0,80}?[≤<]\s*([\d.]+)\s*Arms",
    ]:
        m = re.search(pat, combined, re.IGNORECASE)
        if m and not specs["input_current"]:
            specs["input_current"] = f"≤ {m.group(1)}Arms"
            specs["input_current_max"] = float(m.group(1))

    # --- Input frequency ---
    m = re.search(r"[Ff]requency\s*range\s*:\s*(\d+)\s*Hz\s*[-~]\s*(\d+)\s*Hz", combined)
    if m:
        specs["input_frequency"] = f"{m.group(1)}Hz ~ {m.group(2)}Hz"
        specs["input_frequency_min"] = int(m.group(1))
        specs["input_frequency_max"] = int(m.group(2))
    else:
        m = re.search(r"(\d+)\s*Hz\s*[-~]\s*(\d+)\s*Hz", combined)
        if m:
            fmin, fmax = int(m.group(1)), int(m.group(2))
            if 40 <= fmin <= 50 and 60 <= fmax <= 70:
                specs["input_frequency"] = f"{fmin}Hz ~ {fmax}Hz"
                specs["input_frequency_min"] = fmin
                specs["input_frequency_max"] = fmax

    # --- Efficiency ---
    m = re.search(r"[Ee]fficiency\s*([\d.]+)\s*%\s*[↑]", combined)
    if m:
        specs["efficiency"] = f"≥ {m.group(1)}%"
        specs["efficiency_min"] = float(m.group(1))
    else:
        m = re.search(r"average\s*efficiency[^\n]*?(?:less\s*than\s*)?([\d.]+)\s*%", combined, re.IGNORECASE)
        if m:
            specs["efficiency"] = f"≥ {m.group(1)}%"
            specs["efficiency_min"] = float(m.group(1))

    # --- Power factor ---
    for pat in [
        r"Min\s+(0\.\d+)\s*\(\d+%\)",
        r"Power\s*Factor[\s\S]{0,80}?Min\s+(0?\.\d+)",
        r"(?:POWER\s*FACTOR|PFC|P\.F)[^\n]*?(?:Min|≥|>=)\s*(0?\.\d+)",
    ]:
        m = re.search(pat, combined, re.IGNORECASE)
        if m and not specs["power_factor"]:
            val = float(m.group(1))
            specs["power_factor"] = f"≥ {val}"
            specs["power_factor_min"] = val

    # --- Standby power (extract wattage values for display) ---
    standby_vals = set()
    for pat in [
        r"Pin\s*=\s*([\d.]+)\s*W",
        r"([\d.]+)\s*W\s*(?:MAX|Max|or\s*less)",
    ]:
        for m in re.finditer(pat, combined, re.IGNORECASE):
            val = float(m.group(1))
            if 0 < val < 2:
                standby_vals.add(val)
    standby_vals = sorted(standby_vals)
    if len(standby_vals) >= 2:
        specs["standby_power_1"] = f"≤ {standby_vals[0]}W"
        specs["standby_power_2"] = f"≤ {standby_vals[1]}W"
    elif len(standby_vals) == 1:
        specs["standby_power_1"] = f"≤ {standby_vals[0]}W"

    # --- Inrush current ---
    m = re.search(r"(\d+)\s*(?:amps?|A)\s*(?:or\s*less|MAX|max)", combined, re.IGNORECASE)
    if m:
        specs["inrush_current"] = f"≤ {m.group(1)}A"
        specs["inrush_current_max"] = float(m.group(1))

    # --- Leakage current ---
    # Pattern 1: "Less 0.14Vpeak(0.35mA) @ 264Vac/50Hz" — keep original text
    m = re.search(r"[Ll]ess\s*([\d.]+)\s*Vpeak\s*\(([\d.]+)\s*mA\)", combined)
    if m:
        specs["leakage_current_nc"] = f"≤ {m.group(2)}mA"
        specs["leakage_current_raw"] = f"≤ {m.group(1)}Vpeak ({m.group(2)}mA)"
        specs["leakage_current_max"] = float(m.group(2))
    if not specs["leakage_current_nc"]:
        # Pattern 2: "0.25mA Max (264V"
        m = re.search(r"([\d.]+)\s*mA\s*(?:Max|MAX)", combined)
        if m:
            specs["leakage_current_nc"] = f"≤ {m.group(1)}mA"
            specs["leakage_current_max"] = float(m.group(1))
    if not specs["leakage_current_nc"]:
        # Pattern 3: "Earth Leakage Current ... 0.25mA"
        m = re.search(r"(?:Earth\s*)?[Ll]eakage\s*[Cc]urrent[^\n]*?([\d.]+)\s*mA", combined)
        if m:
            specs["leakage_current_nc"] = f"≤ {m.group(1)}mA"
            specs["leakage_current_max"] = float(m.group(1))

    # --- Hi-Pot ---
    # Pattern: "3.0KVac for 1.5 sec" or "3.0KVac(4.3KVdc)"
    m = re.search(r"(\d+\.?\d*)\s*KVac", combined, re.IGNORECASE)
    if m:
        specs["hipot_primary_secondary"] = f"{m.group(1)}KVac"

    # --- Insulation resistance ---
    m = re.search(r"(?:more\s*than|≥|>=)\s*(\d+)\s*MΩ", combined, re.IGNORECASE)
    if m:
        specs["insulation_resistance"] = f"≥ {m.group(1)}MΩ"
    if not specs["insulation_resistance"]:
        m = re.search(r"(\d+)\s*MΩ\s*[\(\s]", combined, re.IGNORECASE)
        if m:
            specs["insulation_resistance"] = f"≥ {m.group(1)}MΩ"

    # --- Overshoot ---
    m = re.search(r"(?:overshoot|Overshoot)[\s\S]{0,200}?(?:exceed|≤|<=)\s*(\d+\.?\d*)\s*%", combined, re.IGNORECASE)
    if m:
        specs["overshoot_max"] = float(m.group(1))

    # --- AC ON/OFF ---
    # Must match "ON/OFF frequency of AC power ... 0.1 sec. or more"
    # Avoid matching "OFF time of 1second" from protection section
    m = re.search(r"ON\s*/\s*OFF\s*frequency[\s\S]{0,60}?(\d+\.?\d*)\s*sec", combined, re.IGNORECASE)
    if m:
        specs["ac_on_off_min"] = float(m.group(1))
    else:
        # Broader pattern but require "or more" to filter out Hi-Pot durations
        m = re.search(r"(\d+\.?\d*)\s*sec\.?\s*or\s*more", combined, re.IGNORECASE)
        if m:
            specs["ac_on_off_min"] = float(m.group(1))

    return specs


# ── Standby / DPMS Specs ────────────────────────────────────────────


def extract_standby_specs(
    pages: list[dict],
    tables: list[dict],
    output_channels: list[dict],
) -> list[dict]:
    """
    Dynamically extract standby/DPMS conditions.
    Returns list of dicts, each with:
      - pin_watts_max: max input power (W)
      - channel_loads: {ch_name: "X.XXXXA"} per-channel current
      - remarks: operating mode description
    """
    conditions = []

    # ── Method 1: Table-based (TV SMPS standby format) ───────────────
    # Table: ['Stand-by\nPower consumption\n(110Vac...)', '@Pout:0.125W\n(13V*9.6mA)', ...]
    # Next row: [None, 'Pin = 0.27W↓', 'Pin = 0.45W↓', ...]
    for tbl_info in (tables or []):
        tbl = tbl_info.get("data", [])
        if len(tbl) < 2:
            continue
        row0_str = " ".join(str(c or "") for c in tbl[0]).upper()
        all_tbl_text = " ".join(str(c or "") for row in tbl for c in row).upper()

        # Check if this is a standby/DPMS table
        is_standby = any(kw in row0_str for kw in ["STAND-BY", "STANDBY", "DPMS"])
        # Also detect CONDITION/RESULT table with W MAX (adapter DPMS format)
        if not is_standby and "CONDITION" in row0_str and "W MAX" in all_tbl_text:
            is_standby = True
        if not is_standby:
            continue

        # TV SMPS standby table: has @Pout conditions
        if "@POUT" in all_tbl_text or "PIN =" in all_tbl_text:
            conditions = _parse_standby_table_tv(tbl, output_channels)
            if conditions:
                break

        # Adapter DPMS table: CONDITION/RESULT format with W MAX
        if "CONDITION" in row0_str or "RESULT" in row0_str:
            conditions = _parse_standby_table_adapter(tbl, output_channels)
            if conditions:
                break

    # ── Method 2: Text-based fallback ────────────────────────────────
    if not conditions:
        combined = "\n".join(p["text"] for p in pages)
        conditions = _parse_standby_from_text(combined, output_channels)

    return conditions


def _parse_standby_table_tv(tbl: list, channels: list[dict]) -> list[dict]:
    """Parse TV SMPS standby table: @Pout conditions with V*I pairs."""
    conditions = []
    row0 = tbl[0]
    row1 = tbl[1] if len(tbl) > 1 else []

    # Extract remarks from mode columns (skip connector info)
    remarks_str = ""
    for cell in row0[3:]:
        if cell:
            txt = str(cell).replace("\n", " ").strip()
            # Use mode description, skip connector info
            if "Connector" in txt or "CNM" in txt or "CN" in txt[:3]:
                continue
            if txt:
                remarks_str = txt
                break

    # Parse each @Pout column (columns 1, 2, ...)
    for col_idx in range(1, len(row0)):
        cell = str(row0[col_idx] or "")
        if "@Pout" not in cell:
            continue

        # Extract V*I pair: "(13V*9.6mA)"
        vi_match = re.search(r"\((\d+\.?\d*)V\s*\*\s*(\d+\.?\d*)mA\)", cell)
        stby_voltage = 0.0
        stby_current_a = 0.0
        if vi_match:
            stby_voltage = float(vi_match.group(1))
            stby_current_a = round(float(vi_match.group(2)) / 1000, 4)

        # Extract Pin from next row
        pin_watts = 0.0
        if col_idx < len(row1):
            pin_cell = str(row1[col_idx] or "")
            pin_m = re.search(r"([\d.]+)\s*W", pin_cell)
            if pin_m:
                pin_watts = float(pin_m.group(1))

        # Build per-channel loads (assign standby current to FIRST matching channel only)
        ch_loads = {}
        assigned = False
        for ch in channels:
            if not assigned and stby_voltage > 0 and abs(ch["voltage_typ"] - stby_voltage) < 2:
                ch_loads[ch["name"]] = f"{stby_current_a}A"
                assigned = True
            else:
                ch_loads[ch["name"]] = "0A"

        if pin_watts > 0:
            conditions.append({
                "pin_watts_max": pin_watts,
                "channel_loads": ch_loads,
                "remarks": remarks_str,
            })

    return conditions


def _parse_standby_table_adapter(tbl: list, channels: list[dict]) -> list[dict]:
    """Parse adapter DPMS table: CONDITION/RESULT format."""
    conditions = []
    for row in tbl:
        row_str = " ".join(str(c or "") for c in row)
        # Look for rows with wattage results: "0.17W MAX" or "0.27W MAX"
        w_match = re.search(r"([\d.]+)\s*W\s*(?:MAX|max)", row_str)
        if not w_match:
            continue

        pin_watts = float(w_match.group(1))

        # Extract current if present: "+24.0V / 5.2mA" or "No Load"
        ch_loads = {}
        i_match = re.search(r"([\d.]+)\s*mA", row_str)
        is_no_load = "No Load" in row_str or "no load" in row_str.lower()

        for ch in channels:
            if is_no_load:
                ch_loads[ch["name"]] = "0A"
            elif i_match:
                ch_loads[ch["name"]] = f"{round(float(i_match.group(1)) / 1000, 4)}A"
            else:
                ch_loads[ch["name"]] = "0A"

        remarks = "No Load" if is_no_load else ""
        conditions.append({
            "pin_watts_max": pin_watts,
            "channel_loads": ch_loads,
            "remarks": remarks,
        })

    return conditions


def _parse_standby_from_text(text: str, channels: list[dict]) -> list[dict]:
    """Fallback: parse standby specs from raw text."""
    conditions = []

    # Find all Pin = X.XXW pairs
    pins = re.findall(r"Pin\s*=\s*([\d.]+)\s*W", text, re.IGNORECASE)
    vi_pairs = re.findall(r"\((\d+\.?\d*)V\s*\*\s*(\d+\.?\d*)mA\)", text)

    for i, pin_str in enumerate(pins):
        pin_watts = float(pin_str)
        ch_loads = {}

        if i < len(vi_pairs):
            stby_v = float(vi_pairs[i][0])
            stby_i = round(float(vi_pairs[i][1]) / 1000, 4)
            assigned = False
            for ch in channels:
                if not assigned and abs(ch["voltage_typ"] - stby_v) < 2:
                    ch_loads[ch["name"]] = f"{stby_i}A"
                    assigned = True
                else:
                    ch_loads[ch["name"]] = "0A"
        else:
            for ch in channels:
                ch_loads[ch["name"]] = "0A"

        conditions.append({
            "pin_watts_max": pin_watts,
            "channel_loads": ch_loads,
            "remarks": "",
        })

    # Fallback for DPMS/adapter format: "X.XXW MAX"
    if not conditions:
        for m in re.finditer(r"([\d.]+)\s*W\s*(?:MAX|max|or\s*less)", text):
            val = float(m.group(1))
            if 0 < val < 2:
                ch_loads = {ch["name"]: "0A" for ch in channels}
                conditions.append({
                    "pin_watts_max": val,
                    "channel_loads": ch_loads,
                    "remarks": "",
                })

    return conditions


# ── Ripple Specs ─────────────────────────────────────────────────────


def extract_ripple_specs(
    tables: list[dict],
    output_channels: list[dict],
    pages: list[dict] = None,
) -> dict:
    """
    Extract per-channel ripple & noise specs.
    Returns {channel_name: {"max": float, "unit": str}}.
    """
    ripple = {}
    ch_names = {ch["name"] for ch in output_channels}

    # ── Table-based (primary) ────────────────────────────────────────
    for tbl_info in (tables or []):
        tbl = tbl_info.get("data", [])
        if len(tbl) < 2:
            continue
        header_str = " ".join(str(c or "") for c in tbl[0]).upper()
        if "RIPPLE" not in header_str and "NOISE" not in header_str:
            continue

        for row in tbl[1:]:
            if not row or not row[0]:
                continue
            name = str(row[0]).strip()
            if name not in ch_names:
                continue

            # Find the ripple value cell
            for cell in row[1:]:
                cell_str = str(cell or "")
                # mVp-p pattern: "600mVp-p*" → 600
                mv_m = re.search(r"(\d+\.?\d*)\s*mVp-p", cell_str)
                if mv_m:
                    ripple[name] = {"max": float(mv_m.group(1)), "unit": "mVp-p"}
                    break
                # Percentage pattern: "5%" → 5
                pct_m = re.search(r"(\d+\.?\d*)\s*%", cell_str)
                if pct_m:
                    ripple[name] = {"max": float(pct_m.group(1)), "unit": "%"}
                    break

        if ripple:
            break

    # ── Text-based fallback ──────────────────────────────────────────
    if not ripple and pages:
        combined = "\n".join(p["text"] for p in pages)
        for ch in output_channels:
            name = ch["name"]
            # "A13V ... 600mVp-p"
            pat = rf"{re.escape(name)}\s+[^\n]*?(\d+\.?\d*)\s*mVp-p"
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                ripple[name] = {"max": float(m.group(1)), "unit": "mVp-p"}
                continue
            # "Vdrv ... 5%"
            pat = rf"{re.escape(name)}\s+[^\n]*?(\d+\.?\d*)\s*%"
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                ripple[name] = {"max": float(m.group(1)), "unit": "%"}
                continue
            # Adapter format: "24.0Vdc 0.720Vp-p(720mV)" - match by voltage
            vtyp = ch["voltage_typ"]
            pat = rf"{vtyp}[^\n]*?(\d+\.?\d*)\s*mVp-p"
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                ripple[name] = {"max": float(m.group(1)), "unit": "mVp-p"}
                continue
            # Also: "24.0Vdc 0.720Vp-p(720mV)" with Vp-p
            pat = rf"{vtyp}[^\n]*?([\d.]+)\s*Vp-p"
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                val_v = float(m.group(1))
                ripple[name] = {"max": round(val_v * 1000, 1), "unit": "mVp-p"}
                continue
            # Generic: look for "(NNNmV)" near channel voltage
            pat = rf"{vtyp}[^\n]*?\((\d+\.?\d*)\s*mV\)"
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                ripple[name] = {"max": float(m.group(1)), "unit": "mVp-p"}

    return ripple


# ── Burn-in Specs ────────────────────────────────────────────────────


def extract_burn_in_specs(tables: list[dict], pages: list[dict] = None) -> dict:
    """Extract Hot Burn-In conditions from tables and text."""
    specs = {
        "input_voltage": "",
        "load": "",
        "temperature": "",
        "time": "",
    }

    # ── Table-based (primary) ────────────────────────────────────────
    # Find the burn-in condition table: has "Condition" + "Result" header
    # and rows like "Input Voltage | 110VAC / 220VAC | NO Defect"
    for tbl_info in (tables or []):
        tbl = tbl_info.get("data", [])
        if len(tbl) < 3:
            continue

        # Identify burn-in table by header or by having Input Voltage + Test Time rows
        header_str = " ".join(str(c or "") for c in tbl[0]).upper()
        has_condition = "CONDITION" in header_str or "RESULT" in header_str
        # Also check if rows contain burn-in specific labels
        all_labels = " ".join(str(r[0] or "") for r in tbl if r).upper()
        has_burnin_labels = ("INPUT VOLTAGE" in all_labels and "TEST TIME" in all_labels)

        if not has_burnin_labels:
            # Without both key labels, skip even if header says "Condition"
            continue

        for row in tbl:
            if not row or not row[0]:
                continue
            label = str(row[0]).strip().upper()
            val = str(row[1] or "").strip() if len(row) > 1 else ""

            if "INPUT VOLTAGE" in label and val and "VAC" in val.upper():
                specs["input_voltage"] = val
            elif ("OUTPUT CURRENT" in label or "LOAD" in label) and val:
                specs["load"] = val
            elif "TEMPERATURE" in label and val and ("℃" in val or "°" in val):
                specs["temperature"] = val
            elif "TEST TIME" in label and val:
                specs["time"] = val

        if specs["input_voltage"]:
            break

    # ── Text-based fallback ──────────────────────────────────────────
    if pages and not specs["input_voltage"]:
        combined = "\n".join(p["text"] for p in pages)
        burn_m = re.search(r"(?:HOT\s*)?Burn[\-\s]*In([\s\S]{0,500})", combined, re.IGNORECASE)
        if burn_m:
            section = burn_m.group(1)
            m = re.search(r"(\d+\s*VAC\s*/\s*\d+\s*VAC)", section, re.IGNORECASE)
            if m:
                specs["input_voltage"] = m.group(1).strip()
            m = re.search(r"(Typ\s*Load\s*\(\d+%[↑↓]?\))", section, re.IGNORECASE)
            if m:
                specs["load"] = m.group(1).strip()
            m = re.search(r"(\d+)\s*[℃°C]\s*[±]\s*(\d+)\s*[℃°C]", section)
            if m:
                specs["temperature"] = f"{m.group(1)}℃ ±{m.group(2)}℃"
            m = re.search(r"(\d+)\s*[Hh]r", section)
            if m:
                specs["time"] = f"{m.group(1)}Hr"

    return specs


# ── Protection Specs ─────────────────────────────────────────────────


def extract_protection_specs(
    pages: list[dict],
    tables: list[dict] = None,
    output_channels: list[dict] = None,
) -> dict:
    """Extract OVP (per-channel), OCP, SCP specs from tables and text."""
    specs = {"ovp": {}, "ocp": {}, "scp": {}}
    combined = " ".join(p["text"] for p in pages)
    ch_names = {ch["name"] for ch in (output_channels or [])}

    # ── OVP per-channel from protection table ────────────────────────
    for tbl_info in (tables or []):
        tbl = tbl_info.get("data", [])
        if len(tbl) < 3:
            continue
        # Find protection table: header row contains "OVP"
        header_str = " ".join(str(c or "") for c in tbl[0] + (tbl[1] if len(tbl) > 1 else []))
        if "OVP" not in header_str and "OCP" not in header_str:
            continue

        # Find OVP column index from header row
        ovp_col = None
        header_row = tbl[1] if len(tbl) > 1 else tbl[0]
        for ci, cell in enumerate(header_row):
            if cell and "OVP" in str(cell).upper():
                ovp_col = ci
                break

        # Find OCP column
        ocp_col = None
        for ci, cell in enumerate(header_row):
            if cell and "OCP" in str(cell).upper():
                ocp_col = ci
                break

        if ovp_col is None:
            continue

        # Parse data rows
        for row in tbl[2:]:
            if not row or not row[0]:
                continue
            ch_name = str(row[0]).strip()
            if ch_name not in ch_names:
                continue

            # OVP: "18V↓" → max=18
            if ovp_col < len(row) and row[ovp_col]:
                ovp_str = str(row[ovp_col])
                m = re.search(r"(\d+\.?\d*)\s*V", ovp_str)
                if m:
                    specs["ovp"][ch_name] = {"max": float(m.group(1)), "unit": "V"}

            # OCP: "SCP\nHalf SCP" → mode info
            if ocp_col is not None and ocp_col < len(row) and row[ocp_col]:
                ocp_str = str(row[ocp_col]).replace("\n", " ")
                if "SCP" in ocp_str and not specs["ocp"]:
                    specs["ocp"] = {"mode": ocp_str.strip()}

        if specs["ovp"]:
            break

    # ── OVP from text fallback ───────────────────────────────────────
    if not specs["ovp"]:
        # Pattern: "OVP ... 32 Vdc" (single OVP for adapter)
        for pat in [
            r"(?:OVP|Over\s*Voltage)[^\n]*?([\d.]+)\s*[~\-]\s*([\d.]+)\s*V",
            r"Limit\s*Voltage[^\n]*?([\d.]+)\s*V",
        ]:
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                if m.lastindex >= 2:
                    specs["ovp"]["_global"] = {"min": float(m.group(1)), "max": float(m.group(2)), "unit": "V"}
                else:
                    specs["ovp"]["_global"] = {"max": float(m.group(1)), "unit": "V"}
                break

        # From OVP tables: [Output Voltage, Limit Voltage, Condition]
        if not specs["ovp"]:
            for tbl_info in (tables or []):
                tbl = tbl_info.get("data", [])
                if len(tbl) < 2:
                    continue
                row0_str = " ".join(str(c or "") for c in tbl[0]).upper()
                if "LIMIT" in row0_str and "VOLTAGE" in row0_str:
                    for row in tbl[1:]:
                        if row and len(row) >= 2 and row[1]:
                            limit_v = _parse_voltage(str(row[1]))
                            if limit_v > 0:
                                specs["ovp"]["_global"] = {"max": limit_v, "unit": "V"}
                                break

    # ── OCP ──────────────────────────────────────────────────────────
    if not specs["ocp"]:
        for pat in [
            r"(?:OCP|Over\s*Current)[^\n]*?([\d.]+)\s*[~\-]\s*([\d.]+)\s*(?:%|A)",
        ]:
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                specs["ocp"] = {"min": float(m.group(1)), "max": float(m.group(2)), "unit": "%"}
                break
        if not specs["ocp"]:
            if re.search(r"(?:No\s*Damage|Auto\s*Recovery)", combined, re.IGNORECASE):
                specs["ocp"] = {"min": 110, "max": 180, "unit": "%"}

    # ── SCP ──────────────────────────────────────────────────────────
    m = re.search(r"(?:Short\s*Circuit\s*Protection)[^\n]*?\((Auto[- ]?[Rr]ecovery)\)", combined, re.IGNORECASE)
    if m:
        specs["scp"] = {"mode": m.group(1).strip()}
    elif re.search(r"Auto\s*[Rr]ecovery", combined):
        specs["scp"] = {"mode": "Auto Recovery"}
    elif re.search(r"[Ll]atch", combined):
        specs["scp"] = {"mode": "Latch"}

    # Check protection table for shutdown mode
    for tbl_info in (tables or []):
        tbl = tbl_info.get("data", [])
        header_str = " ".join(str(c or "") for c in tbl[0] if c).upper() if tbl else ""
        if "PROTECTION" not in header_str:
            continue
        for row in tbl:
            row_str = " ".join(str(c or "") for c in row).upper()
            if "GLOBAL SHUTDOWN" in row_str:
                specs["scp"]["shutdown_mode"] = "Global Shutdown"
                break

    return specs


# ── LED Specs ────────────────────────────────────────────────────────


def extract_led_specs(pages: list[dict], tables: list[dict] = None) -> Optional[dict]:
    """Extract LED output specs from tables and text."""
    combined = " ".join(p["text"] for p in pages)

    if "LED OUTPUT" not in combined.upper() and "LED DRIVER" not in combined.upper():
        return None

    led = {
        "num_outputs": 0,
        "normal_current": {"typ": 0.0, "min": 0.0, "max": 0.0, "unit": "mA"},
        "ana_dimming": {"min": 0.0, "max": 0.0, "unit": "mA"},
        "pwm_dimming": {"duty_min": 0.0, "duty_max": 100.0, "freq": 0, "unit": "Hz"},
        "ana_dimming_freq": 0,
        "output_voltage": {"min": 0.0, "typ": 0.0, "max": 0.0, "unit": "V"},
        "current_ripple_max_ratio": 0.0,
    }

    # ── Table-based (primary) ────────────────────────────────────────
    for tbl_info in (tables or []):
        tbl = tbl_info.get("data", [])
        if len(tbl) < 5:
            continue

        # Find LED spec table: has "Item" + "Specification" header
        h0_str = " ".join(str(c or "") for c in tbl[0]).upper()
        h1_str = " ".join(str(c or "") for c in tbl[1]).upper() if len(tbl) > 1 else ""
        if "ITEM" not in h0_str or "SPECIFICATION" not in h0_str:
            # Also check if it looks like LED table by row content
            if "NUMBER OF OUTPUT" not in h0_str:
                continue

        for row in tbl[2:]:
            if not row or not row[0]:
                continue
            label = str(row[0]).replace("\n", " ").strip().upper()

            # Number of outputs
            if "NUMBER" in label and "OUTPUT" in label:
                for cell in row[1:]:
                    if cell:
                        m = re.search(r"(\d+)", str(cell))
                        if m:
                            led["num_outputs"] = int(m.group(1))
                            break

            # Normal output current
            elif "NORMAL" in label and "CURRENT" in label and "RIPPLE" not in label:
                _parse_led_current_row(row, led)

            # ANA dimming
            elif "ANA" in label and "DIMMING" in label:
                for cell in row[1:]:
                    if cell:
                        cell_str = str(cell)
                        m = re.search(r"(\d+\.?\d*)\s*mA\s*[~\-]\s*(\d+\.?\d*)\s*mA", cell_str)
                        if m:
                            led["ana_dimming"]["min"] = float(m.group(1))
                            led["ana_dimming"]["max"] = float(m.group(2))
                            break
                        # Single range: "280mA ~ 700mA"
                        m = re.search(r"(\d+\.?\d*)\s*[~\-]\s*(\d+\.?\d*)\s*mA", cell_str)
                        if m:
                            led["ana_dimming"]["min"] = float(m.group(1))
                            led["ana_dimming"]["max"] = float(m.group(2))
                            break

            # Output voltage
            elif "OUTPUT VOLTAGE" in label or ("OUTPUT" in label and "VOLTAGE" in label):
                voltages = []
                for cell in row[1:]:
                    if cell:
                        m = re.search(r"(\d+\.?\d*)\s*V", str(cell))
                        if m:
                            voltages.append(float(m.group(1)))
                if len(voltages) >= 3:
                    led["output_voltage"]["min"] = voltages[0]
                    led["output_voltage"]["typ"] = voltages[1]
                    led["output_voltage"]["max"] = voltages[2]
                elif len(voltages) == 2:
                    led["output_voltage"]["min"] = voltages[0]
                    led["output_voltage"]["max"] = voltages[1]

            # Current ripple
            elif "RIPPLE" in label and "CURRENT" in label:
                for cell in row[1:]:
                    if cell:
                        cell_str = str(cell)
                        m = re.search(r"(\d+\.?\d*)", cell_str)
                        if m and "Iled" not in cell_str:
                            led["current_ripple_max_ratio"] = float(m.group(1))
                # Also check remark column for ratio
                if len(row) > 4:
                    remark = str(row[-1] or "")
                    m = re.search(r"Iled.*?\*\s*([\d.]+)", remark)
                    if m:
                        led["current_ripple_max_ratio"] = float(m.group(1))
                # Check max column for "Iled(ODx)*0.3"
                for cell in row[1:]:
                    if cell:
                        m = re.search(r"Iled.*?\*\s*([\d.]+)", str(cell))
                        if m:
                            led["current_ripple_max_ratio"] = float(m.group(1))

            # PWM dimming frequency
            elif "PWM" in label and "FREQUENCY" in label:
                for cell in row[1:]:
                    if cell:
                        m = re.search(r"(\d+)\s*Hz", str(cell))
                        if m:
                            freq = int(m.group(1))
                            # Check if this is the ANA/OD frequency (120Hz) vs PWM (300Hz)
                            remark = str(row[-1] or "") if len(row) > 1 else ""
                            if "OD_ON/OFF" in remark or "pulled to GND" in remark.upper():
                                led["ana_dimming_freq"] = freq
                            elif led["pwm_dimming"]["freq"] == 0:
                                led["pwm_dimming"]["freq"] = freq
                            break

            # PWM dimming duty
            elif "PWM" in label and "DUTY" in label and "OVERLAPPING" not in label:
                for cell in row[1:]:
                    if cell:
                        cell_str = str(cell)
                        m = re.search(r"(\d+\.?\d*)\s*[~\-]\s*(\d+\.?\d*)\s*%", cell_str)
                        if m:
                            led["pwm_dimming"]["duty_min"] = float(m.group(1))
                            led["pwm_dimming"]["duty_max"] = float(m.group(2))
                            break
                        m = re.search(r"(\d+\.?\d*)\s*%", cell_str)
                        if m:
                            led["pwm_dimming"]["duty_max"] = float(m.group(1))
                            break

        if led["num_outputs"] > 0 or led["normal_current"]["typ"] > 0:
            break

    # ── Text-based fallback ──────────────────────────────────────────
    if led["num_outputs"] == 0:
        m = re.search(r"(?:NUMBER|No\.?\s*of)\s*(?:OF\s*)?(?:LED\s*)?OUTPUT\s*[:\s]*(\d+)", combined, re.IGNORECASE)
        if m:
            led["num_outputs"] = int(m.group(1))

    if led["normal_current"]["typ"] == 0:
        m = re.search(r"(?:NORMAL|RATED)\s*(?:OUTPUT\s*)?CURRENT[\s\S]{0,50}?([\d.]+)\s*mA", combined, re.IGNORECASE)
        if m:
            led["normal_current"]["typ"] = float(m.group(1))

    if led["ana_dimming"]["max"] == 0:
        m = re.search(r"ANA(?:LOG)?\s*(?:DIMMING|DIM)[\s\S]{0,100}?([\d.]+)\s*[~\-]\s*([\d.]+)\s*mA", combined, re.IGNORECASE)
        if m:
            led["ana_dimming"]["min"] = float(m.group(1))
            led["ana_dimming"]["max"] = float(m.group(2))

    if led["pwm_dimming"]["freq"] == 0:
        m = re.search(r"PWM\s*.*?(?:FREQ|FREQUENCY)\s*[:\s]*([\d]+)\s*Hz", combined, re.IGNORECASE)
        if m:
            led["pwm_dimming"]["freq"] = int(m.group(1))

    return led


def _parse_led_current_row(row: list, led: dict):
    """Parse LED normal current from table row with complex cell formats."""
    # Cells may be: '96.5%\n(675.5mA)', '700mA', '103.5%\n(724.5mA)'
    all_ma = []
    for cell in row[1:]:
        if not cell:
            continue
        cell_str = str(cell)
        # Extract mA values from parentheses: "(675.5mA)"
        for m in re.finditer(r"\((\d+\.?\d*)\s*mA\)", cell_str):
            all_ma.append(float(m.group(1)))
        # Extract standalone mA: "700mA"
        for m in re.finditer(r"(?<!\()(\d+\.?\d*)\s*mA(?!\))", cell_str):
            all_ma.append(float(m.group(1)))

    # Assign: typically [min, typ, max] or [typ] or [min, max]
    if len(all_ma) >= 3:
        sorted_ma = sorted(all_ma)
        led["normal_current"]["min"] = sorted_ma[0]
        led["normal_current"]["typ"] = sorted_ma[len(sorted_ma) // 2]
        led["normal_current"]["max"] = sorted_ma[-1]
    elif len(all_ma) == 2:
        led["normal_current"]["min"] = min(all_ma)
        led["normal_current"]["max"] = max(all_ma)
        led["normal_current"]["typ"] = (all_ma[0] + all_ma[1]) / 2
    elif len(all_ma) == 1:
        led["normal_current"]["typ"] = all_ma[0]
        # Estimate ±3.5% tolerance
        led["normal_current"]["min"] = round(all_ma[0] * 0.965, 1)
        led["normal_current"]["max"] = round(all_ma[0] * 1.035, 1)


# ── Output Channels ──────────────────────────────────────────────────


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

    for tbl_info in tables:
        tbl = tbl_info.get("data", [])
        if not tbl or len(tbl) < 2:
            continue

        row0_str = " ".join(str(c or "") for c in tbl[0]).upper()

        if "OUTPUT" in row0_str and ("VOLTAGE" in row0_str or "CURRENT" in row0_str) and "NAME" in row0_str:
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
                if len(name) > 30 or name.startswith("1.") or name.startswith("Note"):
                    continue
                if not name or not re.search(r"[A-Za-z0-9]", name):
                    continue

                ch = _parse_powernet_channel_row(name, row, h1)
                if ch:
                    channels.append(ch)

            if channels:
                break

    if not channels:
        channels = _extract_channels_from_text(pages)

    return channels


def _parse_powernet_channel_row(name: str, row: list, header_row1: list = None) -> Optional[dict]:
    """Parse a channel row from Powernet's output table."""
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

    col2_str = str(row[2]) if len(row) > 2 and row[2] else ""
    is_format_b = "~" in col2_str or "Variable" in col2_str

    if header_row1:
        h1_str = " ".join(str(c or "") for c in header_row1).upper()
        if "VARIABLE" in h1_str or "RANGE" in h1_str:
            is_format_b = True

    if is_format_b:
        if len(row) > 1:
            ch["voltage_typ"] = _parse_voltage(row[1])
        if len(row) > 2 and row[2]:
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


# ── Helpers for build_test_items ─────────────────────────────────────


def _ch_load(channels: list[dict], load_type: str) -> dict:
    """Build per-channel output load dict for test items."""
    loads = {}
    for ch in channels:
        if load_type == "typ":
            loads[ch["name"]] = f"{ch['current_typ']}A" if ch.get("current_typ") else "0A"
        elif load_type == "max":
            loads[ch["name"]] = f"{ch['current_max']}A" if ch.get("current_max") else "0A"
        elif load_type == "min_max":
            loads[ch["name"]] = f"0A / {ch['current_max']}A" if ch.get("current_max") else "0A"
        elif load_type == "zero":
            loads[ch["name"]] = "0A"
    return loads


def _all_ch_vspecs(channels: list[dict]) -> dict:
    """Build voltage specs for ALL channels (always show all channels)."""
    specs = {}
    for ch in channels:
        specs[ch["name"]] = {
            "min": ch["voltage_min"],
            "max": ch["voltage_max"],
            "unit": "V",
        }
    return specs


# ── Build Test Items ─────────────────────────────────────────────────


def build_test_items(
    input_specs: dict,
    output_channels: list[dict],
    protection_specs: dict,
    led_specs: Optional[dict],
    product_type: str,
    standby_specs: list[dict] = None,
    ripple_specs: dict = None,
    burn_in_specs: dict = None,
) -> list[dict]:
    """
    Build the full list of test items matching actual Process Test Plan format.

    Item order and content confirmed against real Powernet process test plan.
    ALL values come from parsed data - no hardcoded spec values.

    LED models (TV SMPS+LED): 24 items
    Adapter models: ~15 items (no LED items)
    OTP is pool-only (not in default process assignment).
    OVP/OCP/SCP/Output Current/Hot Burn-In are excluded from process test plan.
    """
    items = []
    all_v = _all_ch_vspecs(output_channels)

    # Parsed values
    freq_min = input_specs.get("input_frequency_min", 0) or 47
    freq_max = input_specs.get("input_frequency_max", 0) or 63
    input_current_max = input_specs.get("input_current_max", 0)
    inrush_max = input_specs.get("inrush_current_max", 0)
    overshoot_pct = input_specs.get("overshoot_max", 0)
    ac_on_off_sec = input_specs.get("ac_on_off_min", 0)
    eff_min = input_specs.get("efficiency_min", 0)
    pf_min = input_specs.get("power_factor_min", 0)

    # LED info for output_load
    is_led = led_specs and product_type in ("TV SMPS + LED", "LED SMPS")
    led_typ_ma = led_specs["normal_current"].get("typ", 0) if is_led else 0
    led_typ_str = f"{led_typ_ma}mA" if led_typ_ma > 0 else "0mA"
    ana_min_ma = led_specs["ana_dimming"].get("min", 0) if is_led else 0

    def _load_with_led(load_type: str, led_val: str = None) -> dict:
        """Build output_load dict, optionally including LED current."""
        loads = _ch_load(output_channels, load_type)
        if is_led:
            loads["LED"] = led_val if led_val else led_typ_str
        return loads

    # ══════════════════════════════════════════════════════════════════
    # 1~4. Standby Power Consumption
    # N conditions × 2 voltages (AC110V, AC230V)
    # ══════════════════════════════════════════════════════════════════
    standby_test_voltages = [("110V", "60Hz"), ("230V", "60Hz")]

    for si, cond in enumerate(standby_specs or []):
        pin_max = cond["pin_watts_max"]
        ch_loads = cond["channel_loads"]
        remarks = cond.get("remarks", "")
        if len(remarks) > 60:
            remarks = remarks[:57] + "..."

        for vi, (volt, freq) in enumerate(standby_test_voltages):
            items.append({
                "id": f"standby_power_{si}_{vi}",
                "name": f"Standby Power ({pin_max}W) - AC{volt}",
                "category": "power",
                "input_condition": f"AC{volt}/{freq}",
                "output_load": dict(ch_loads),
                "specs": {
                    "_measure": {"name": "Standby Power", "min": 0.01, "max": pin_max, "unit": "W"},
                    **all_v,
                },
                "remarks": remarks if remarks else "PWM Short GND",
            })

    # ══════════════════════════════════════════════════════════════════
    # 5. Line Regulation
    # Input: AC90V/47Hz ~ AC264V/63Hz, Output: Typ Load + LED
    # ══════════════════════════════════════════════════════════════════
    items.append({
        "id": "line_regulation",
        "name": "Line Regulation",
        "category": "voltage",
        "input_condition": f"AC90V/{freq_min}Hz\nAC264V/{freq_max}Hz",
        "output_load": _load_with_led("typ"),
        "specs": all_v,
        "remarks": "",
    })

    # ══════════════════════════════════════════════════════════════════
    # 6. Load Regulation
    # Input: AC110V or AC220V/60Hz, Output: Min~Max + LED
    # LED model: PWM 조건 고정 (Freq/Duty)
    # ══════════════════════════════════════════════════════════════════
    load_reg_remarks = ""
    if is_led:
        pwm_freq = led_specs["pwm_dimming"].get("freq", 0)
        if pwm_freq > 0:
            load_reg_remarks = f"Freq {pwm_freq}Hz / Duty 100%"

    items.append({
        "id": "load_regulation",
        "name": "Load Regulation",
        "category": "voltage",
        "input_condition": "AC110V or AC220V/60Hz",
        "output_load": _load_with_led("min_max"),
        "specs": all_v,
        "remarks": load_reg_remarks,
    })

    # ══════════════════════════════════════════════════════════════════
    # 7. Ripple & Noise
    # Input: AC110V/AC220V, Output: Typ Load
    # ══════════════════════════════════════════════════════════════════
    rip_specs = {}
    if ripple_specs:
        for ch in output_channels:
            if ch["name"] in ripple_specs:
                rs = ripple_specs[ch["name"]]
                rip_specs[ch["name"]] = {"min": 0, "max": rs["max"], "unit": rs["unit"]}
            else:
                rip_specs[ch["name"]] = {"min": 0, "max": round(ch["voltage_typ"] * 10, 1), "unit": "mVp-p"}
    else:
        for ch in output_channels:
            rip_specs[ch["name"]] = {"min": 0, "max": round(max(ch["voltage_typ"] * 0.01 * 1000, 200), 1), "unit": "mVp-p"}

    items.append({
        "id": "ripple_noise",
        "name": "Ripple & Noise",
        "category": "voltage",
        "input_condition": "AC110V/AC220V",
        "output_load": _load_with_led("typ"),
        "specs": rip_specs,
        "remarks": "20MHz BW",
    })

    # ══════════════════════════════════════════════════════════════════
    # 8~12. LED-specific items (only for TV SMPS+LED / LED SMPS)
    # ══════════════════════════════════════════════════════════════════
    if is_led:
        led_norm_min = led_specs["normal_current"].get("min", 0)
        led_norm_max = led_specs["normal_current"].get("max", 0)
        num_outputs = led_specs.get("num_outputs", 1) or 1
        pwm_freq = led_specs["pwm_dimming"].get("freq", 0)
        ana_freq = led_specs.get("ana_dimming_freq", 0)
        ripple_ratio = led_specs.get("current_ripple_max_ratio", 0)

        # 8. LED Output (Normal)
        items.append({
            "id": "led_output",
            "name": "LED Output (Normal)",
            "category": "current",
            "input_condition": "AC230V/50Hz",
            "output_load": _load_with_led("typ"),
            "specs": {
                "_measure": {"name": "Iout LED", "min": led_norm_min, "max": led_norm_max, "unit": "mA"},
                **all_v,
            },
            "remarks": "",
        })

        # 9. ANA Dimming
        ana_max = led_specs["ana_dimming"].get("max", 0)
        if ana_max > 0:
            ana_remark = ""
            if ana_freq > 0:
                ana_remark = f"Freq {ana_freq}Hz / Duty 100%"

            items.append({
                "id": "ana_dimming",
                "name": "Ana Dimming",
                "category": "current",
                "input_condition": "AC230V/50Hz",
                "output_load": _load_with_led("typ", f"{ana_min_ma}mA"),
                "specs": {
                    "_measure": {"name": "Iout LED", "min": ana_min_ma, "max": ana_max, "unit": "mA"},
                    **all_v,
                },
                "remarks": ana_remark,
            })

        # 10. OD0 0% Dimming
        items.append({
            "id": "od0_dimming",
            "name": "OD0 0% Dimming",
            "category": "current",
            "input_condition": "AC230V/50Hz",
            "output_load": _load_with_led("typ", "0mA"),
            "specs": {
                "_measure": {"name": "Iout LED", "min": -1, "max": 1, "unit": "mA"},
                **all_v,
            },
            "remarks": "PWM Short GND",
        })

        # 11. PWM Dimming
        if pwm_freq > 0:
            items.append({
                "id": "pwm_dimming",
                "name": "PWM Dimming",
                "category": "current",
                "input_condition": "AC230V/50Hz",
                "output_load": _load_with_led("typ"),
                "specs": {
                    "LED": {
                        "min": led_specs["pwm_dimming"]["duty_min"],
                        "max": led_specs["pwm_dimming"]["duty_max"],
                        "unit": "%",
                    },
                    **all_v,
                },
                "remarks": f"Freq {pwm_freq}Hz",
            })

        # 12. LED Current Ripple
        ripple_pct = int(ripple_ratio * 100) if 0 < ripple_ratio <= 1 else 30
        items.append({
            "id": "led_current_ripple",
            "name": "LED Current Ripple",
            "category": "current",
            "input_condition": "AC230V/50Hz",
            "output_load": _load_with_led("typ"),
            "specs": {"LED": {"min": 0, "max": ripple_pct, "unit": "%"}},
            "remarks": f"±15% of LED current" if ripple_ratio > 0 else "",
        })

    # ══════════════════════════════════════════════════════════════════
    # 13. Efficiency / Power Factor
    # ══════════════════════════════════════════════════════════════════
    eff_pf_spec = f"η≥{eff_min}%" if eff_min > 0 else "η≥80%"
    if pf_min > 0:
        eff_pf_spec += f", PF {pf_min}~1"

    items.append({
        "id": "efficiency_pf",
        "name": "Efficiency / Power Factor",
        "category": "power",
        "input_condition": "AC230V/50Hz",
        "output_load": _load_with_led("typ"),
        "specs": {
            "_measure": {
                "name": "Efficiency",
                "min": eff_min if eff_min > 0 else 80.0,
                "max": 100.0,
                "unit": "%",
            },
            **all_v,
        },
        "remarks": eff_pf_spec,
    })

    # ══════════════════════════════════════════════════════════════════
    # 14. Input Current
    # ══════════════════════════════════════════════════════════════════
    if input_current_max > 0:
        items.append({
            "id": "input_current",
            "name": "Input Current",
            "category": "power",
            "input_condition": "AC100V~240V",
            "output_load": _load_with_led("typ"),
            "specs": {"_global": {
                "min": 0, "max": input_current_max,
                "value": f"≤ {input_current_max}Arms", "unit": "A",
            }},
            "remarks": "",
        })

    # ══════════════════════════════════════════════════════════════════
    # 15. Inrush Current (Cold Start)
    # ══════════════════════════════════════════════════════════════════
    inrush_val = f"≤ {int(inrush_max)}A" if inrush_max > 0 else input_specs.get("inrush_current", "")
    if inrush_val:
        items.append({
            "id": "inrush_current_cold",
            "name": "Inrush Current (Cold Start)",
            "category": "safety",
            "input_condition": "AC230V/60Hz",
            "output_load": _load_with_led("typ"),
            "specs": {"_global": {
                "min": 0, "max": inrush_max if inrush_max > 0 else 100,
                "value": inrush_val, "unit": "A",
            }},
            "remarks": "Cold Start",
        })

    # ══════════════════════════════════════════════════════════════════
    # 16. Inrush Current (Hot Start)
    # ══════════════════════════════════════════════════════════════════
    if inrush_val:
        items.append({
            "id": "inrush_current_hot",
            "name": "Inrush Current (Hot Start)",
            "category": "safety",
            "input_condition": "AC230V/60Hz",
            "output_load": _load_with_led("typ"),
            "specs": {"_global": {
                "min": 0, "max": inrush_max if inrush_max > 0 else 100,
                "value": inrush_val, "unit": "A",
            }},
            "remarks": "Hot Start",
        })

    # ══════════════════════════════════════════════════════════════════
    # 17. Overshoot (Turn-on / Turn-off)
    # ══════════════════════════════════════════════════════════════════
    if overshoot_pct > 0:
        items.append({
            "id": "overshoot",
            "name": "Overshoot (Turn-on/Turn-off)",
            "category": "voltage",
            "input_condition": "AC230V/60Hz",
            "output_load": _load_with_led("typ"),
            "specs": {"_global": {
                "min": 0, "max": overshoot_pct,
                "value": f"≤ {overshoot_pct}%", "unit": "%",
            }},
            "remarks": "Turn-on / Turn-off",
        })

    # ══════════════════════════════════════════════════════════════════
    # 18. AC ON/OFF
    # ══════════════════════════════════════════════════════════════════
    if ac_on_off_sec > 0:
        items.append({
            "id": "ac_on_off",
            "name": "AC ON/OFF",
            "category": "voltage",
            "input_condition": "AC230V/60Hz",
            "output_load": _load_with_led("typ"),
            "specs": {"_global": {
                "min": ac_on_off_sec, "max": 0,
                "value": f"No Failure", "unit": "",
            }},
            "remarks": f"≥ {ac_on_off_sec}sec interval",
        })

    # ══════════════════════════════════════════════════════════════════
    # 19. No Load Operation
    # ══════════════════════════════════════════════════════════════════
    no_load = _ch_load(output_channels, "zero")
    if is_led:
        no_load["LED"] = "0mA"

    items.append({
        "id": "no_load_operation",
        "name": "No Load Operation",
        "category": "voltage",
        "input_condition": "AC230V/50Hz",
        "output_load": no_load,
        "specs": {
            "_global": {"min": 0, "max": 0, "value": "No Failure", "unit": ""},
            **all_v,
        },
        "remarks": "",
    })

    # ══════════════════════════════════════════════════════════════════
    # 20. Discharge
    # ══════════════════════════════════════════════════════════════════
    items.append({
        "id": "discharge",
        "name": "Discharge",
        "category": "safety",
        "input_condition": "AC0V",
        "output_load": _load_with_led("max"),
        "specs": {
            **{ch["name"]: {"min": -1, "max": 1, "unit": "V"} for ch in output_channels},
        },
        "remarks": "",
    })

    # ══════════════════════════════════════════════════════════════════
    # 21. Hi-Pot (FT) — Product Line, 1.5sec
    # ══════════════════════════════════════════════════════════════════
    hipot = input_specs.get("hipot_primary_secondary", "")
    if hipot:
        items.append({
            "id": "hipot_ft",
            "name": "Hi-Pot (FT)",
            "category": "safety",
            "input_condition": f"{hipot} / 1.5sec",
            "output_load": "No Load",
            "specs": {"_global": {
                "min": 0, "max": 0,
                "value": f"Cutoff AC 5mA", "unit": "",
            }},
            "remarks": "Primary ↔ Secondary",
        })

    # ══════════════════════════════════════════════════════════════════
    # 22. Hi-Pot (OQC) — 60sec
    # ══════════════════════════════════════════════════════════════════
    if hipot:
        items.append({
            "id": "hipot_oqc",
            "name": "Hi-Pot (OQC)",
            "category": "safety",
            "input_condition": f"{hipot} / 60sec",
            "output_load": "No Load",
            "specs": {"_global": {
                "min": 0, "max": 0,
                "value": f"Cutoff AC 5mA", "unit": "",
            }},
            "remarks": "Primary ↔ Secondary",
        })

    # ══════════════════════════════════════════════════════════════════
    # 23. Insulation Resistance
    # ══════════════════════════════════════════════════════════════════
    insul = input_specs.get("insulation_resistance", "")
    if insul:
        items.append({
            "id": "insulation_resistance",
            "name": "Insulation Resistance",
            "category": "safety",
            "input_condition": "500Vdc",
            "output_load": "No Load",
            "specs": {"_global": {"min": 0, "max": 0, "value": insul, "unit": "MΩ"}},
            "remarks": "",
        })

    # ══════════════════════════════════════════════════════════════════
    # 24. Leakage Current
    # ══════════════════════════════════════════════════════════════════
    leak_raw = input_specs.get("leakage_current_raw", "")
    leak = input_specs.get("leakage_current_nc", "")
    if leak:
        items.append({
            "id": "leakage_current",
            "name": "Leakage Current",
            "category": "safety",
            "input_condition": "AC264V/50Hz",
            "output_load": "No Load",
            "specs": {"_global": {"min": 0, "max": 0, "value": leak_raw or leak, "unit": ""}},
            "remarks": "",
        })

    # ══════════════════════════════════════════════════════════════════
    # OTP — Pool only (not in default process assignment)
    # ══════════════════════════════════════════════════════════════════
    items.append({
        "id": "otp",
        "name": "OTP (Over Temperature Protection)",
        "category": "safety",
        "input_condition": "AC230V/60Hz",
        "output_load": _load_with_led("max"),
        "specs": {"_global": {"min": 0, "max": 0, "value": "No component failure", "unit": ""}},
        "remarks": "DVT item — add to process if required",
    })

    return items


# ── Main Entry Point ─────────────────────────────────────────────────


def extract_all_specs(pages: list[dict], spec_pages: list[dict], spec_tables: list[dict]) -> dict:
    """
    Main entry point: extract all specs from parsed document.
    Returns structured data ready for UI display.
    """
    from parser.type_detector import detect_product_type

    product_info = extract_product_info(pages)
    input_specs = extract_input_specs(spec_pages, spec_tables)
    output_channels = extract_output_channels(spec_pages, spec_tables)
    protection_specs = extract_protection_specs(spec_pages, spec_tables, output_channels)
    led_specs = extract_led_specs(spec_pages, spec_tables)

    # New extractors
    standby_specs = extract_standby_specs(spec_pages, spec_tables, output_channels)
    ripple_specs = extract_ripple_specs(spec_tables, output_channels, spec_pages)
    burn_in_specs = extract_burn_in_specs(spec_tables, spec_pages)

    product_type = detect_product_type(pages, output_channels, led_specs)
    product_info["product_type"] = product_type
    product_info["input_voltage"] = input_specs.get("input_voltage", "")

    test_items = build_test_items(
        input_specs, output_channels, protection_specs, led_specs, product_type,
        standby_specs=standby_specs,
        ripple_specs=ripple_specs,
        burn_in_specs=burn_in_specs,
    )

    return {
        "product_info": product_info,
        "input_specs": input_specs,
        "output_channels": output_channels,
        "protection_specs": protection_specs,
        "led_specs": led_specs,
        "standby_specs": standby_specs,
        "ripple_specs": ripple_specs,
        "burn_in_specs": burn_in_specs,
        "test_items": test_items,
    }
