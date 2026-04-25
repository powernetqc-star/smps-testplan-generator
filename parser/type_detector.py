"""
Auto-detect product type from approval document content.
Product types: Adapter, TV SMPS, TV SMPS + LED, LED SMPS
"""

import re
from typing import Optional


def detect_product_type(
    pages: list[dict],
    output_channels: list[dict],
    led_specs: Optional[dict],
) -> str:
    """
    Detect product type based on document content.

    Detection logic:
    1. Check "APPLIED TO" field for keywords (TV, MONITOR, etc.)
    2. Check for LED OUTPUT section presence
    3. Check output channel count (single = adapter, multi = TV SMPS)
    """
    combined_text = " ".join(p["text"] for p in pages[:20]).upper()

    has_led = led_specs is not None
    has_led_section = "LED OUTPUT" in combined_text or "LED DRIVER" in combined_text
    channel_count = len(output_channels)

    # Check APPLIED TO field
    applied_to = ""
    m = re.search(r"APPLIED\s*TO\s*[:\s]*(.+?)(?:\n|$)", combined_text)
    if m:
        applied_to = m.group(1).strip()

    # Detection rules
    is_tv = any(kw in applied_to for kw in ["TV", "UHD", "OLED", "QLED", "LED TV"])
    is_monitor = any(kw in applied_to for kw in ["MONITOR", "DISPLAY"])
    is_adapter = "ADAPTER" in combined_text or "AC ADAPTER" in combined_text

    if is_tv and (has_led or has_led_section):
        return "TV SMPS + LED"
    elif is_tv:
        return "TV SMPS"
    elif has_led or has_led_section:
        return "LED SMPS"
    elif is_monitor or is_adapter or channel_count <= 1:
        return "Adapter"
    elif channel_count >= 2:
        return "TV SMPS"
    else:
        return "SMPS"


def get_default_process_items(product_type: str) -> dict[str, list[str]]:
    """
    Get default test item assignments for each process based on product type.
    Returns dict of process -> list of item IDs.
    """
    common_safety = ["hipot", "insulation_resistance", "leakage_current", "discharge"]
    common_functional = [
        "line_regulation", "load_regulation", "ripple_noise",
        "efficiency", "power_factor", "standby_power",
        "ovp", "ocp", "scp",
    ]
    led_items = ["led_output", "pwm_dimming", "ana_dimming"]

    if product_type == "TV SMPS + LED":
        return {
            "FT1": common_safety,
            "FT2": common_safety + common_functional + led_items,
            "OQC": ["line_regulation", "load_regulation", "hipot"] + led_items,
        }
    elif product_type == "Adapter":
        return {
            "FT1": common_safety,
            "FT2": common_safety + common_functional,
            "OQC": ["line_regulation", "load_regulation", "hipot"],
        }
    else:  # TV SMPS, LED SMPS, SMPS
        return {
            "FT1": common_safety,
            "FT2": common_safety + common_functional,
            "OQC": ["line_regulation", "load_regulation", "hipot"],
        }
