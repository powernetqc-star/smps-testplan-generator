"""
Local JSON storage manager for SMPS Test Plan Generator.
Stores parsed data, test plans, and app config under ~/.smps-testplan-generator/
"""

import json
import os
import shutil
from datetime import datetime
from typing import Optional

APP_DIR = os.path.join(os.path.expanduser("~"), ".smps-testplan-generator")
PROJECTS_DIR = os.path.join(APP_DIR, "projects")
CONFIG_FILE = os.path.join(APP_DIR, "config.json")


def ensure_dirs():
    """Create app directories if they don't exist."""
    os.makedirs(PROJECTS_DIR, exist_ok=True)


def _project_key(model_name: str, part_number: str) -> str:
    """Generate safe directory name from model + part number."""
    safe = f"{model_name}_{part_number}".replace("/", "_").replace("\\", "_").replace(" ", "_")
    return safe


def _project_dir(model_name: str, part_number: str, revision: str) -> str:
    """Get full path for a project revision directory."""
    key = _project_key(model_name, part_number)
    rev_safe = revision.replace(".", "").replace(" ", "_")
    return os.path.join(PROJECTS_DIR, key, rev_safe)


# --- Config ---

def load_config() -> dict:
    """Load app configuration."""
    ensure_dirs()
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"language": "en"}


def save_config(config: dict):
    """Save app configuration."""
    ensure_dirs()
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# --- Parsed Data ---

def save_parsed_data(model_name: str, part_number: str, revision: str, data: dict):
    """Save parsed document data."""
    d = _project_dir(model_name, part_number, revision)
    os.makedirs(d, exist_ok=True)
    data["save_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(os.path.join(d, "parsed.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_parsed_data(model_name: str, part_number: str, revision: str) -> Optional[dict]:
    """Load parsed document data."""
    path = os.path.join(_project_dir(model_name, part_number, revision), "parsed.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


# --- Test Plan ---

def save_testplan(model_name: str, part_number: str, revision: str, plan: dict):
    """Save test plan data."""
    d = _project_dir(model_name, part_number, revision)
    os.makedirs(d, exist_ok=True)
    plan["modified_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if "created_date" not in plan:
        plan["created_date"] = plan["modified_date"]
    with open(os.path.join(d, "testplan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)


def load_testplan(model_name: str, part_number: str, revision: str) -> Optional[dict]:
    """Load test plan data."""
    path = os.path.join(_project_dir(model_name, part_number, revision), "testplan.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


# --- Project Listing ---

def list_projects() -> list[dict]:
    """List all saved projects with their revisions."""
    ensure_dirs()
    projects = []
    if not os.path.exists(PROJECTS_DIR):
        return projects

    for proj_dir in sorted(os.listdir(PROJECTS_DIR)):
        proj_path = os.path.join(PROJECTS_DIR, proj_dir)
        if not os.path.isdir(proj_path):
            continue

        revisions = []
        for rev_dir in sorted(os.listdir(proj_path)):
            rev_path = os.path.join(proj_path, rev_dir)
            if not os.path.isdir(rev_path):
                continue

            parsed_path = os.path.join(rev_path, "parsed.json")
            testplan_path = os.path.join(rev_path, "testplan.json")

            rev_info = {"revision": rev_dir, "has_parsed": os.path.exists(parsed_path), "has_testplan": os.path.exists(testplan_path)}

            if rev_info["has_parsed"]:
                with open(parsed_path, "r", encoding="utf-8") as f:
                    parsed = json.load(f)
                    rev_info["parse_date"] = parsed.get("save_date", "")
                    rev_info["model_name"] = parsed.get("product_info", {}).get("model_name", proj_dir)
                    rev_info["part_number"] = parsed.get("product_info", {}).get("part_number", "")
                    rev_info["product_type"] = parsed.get("product_info", {}).get("product_type", "")

            revisions.append(rev_info)

        if revisions:
            projects.append({
                "dir_name": proj_dir,
                "revisions": revisions,
                "model_name": revisions[0].get("model_name", proj_dir),
                "part_number": revisions[0].get("part_number", ""),
            })

    return projects


def delete_project(model_name: str, part_number: str, revision: Optional[str] = None):
    """Delete a project or specific revision."""
    if revision:
        d = _project_dir(model_name, part_number, revision)
        if os.path.exists(d):
            shutil.rmtree(d)
    else:
        key = _project_key(model_name, part_number)
        d = os.path.join(PROJECTS_DIR, key)
        if os.path.exists(d):
            shutil.rmtree(d)


# --- Revision Comparison ---

def compare_revisions(
    model_name: str, part_number: str, rev_a: str, rev_b: str
) -> list[dict]:
    """Compare test items between two revisions. Returns list of differences."""
    data_a = load_parsed_data(model_name, part_number, rev_a)
    data_b = load_parsed_data(model_name, part_number, rev_b)

    if not data_a or not data_b:
        return []

    items_a = {item["id"]: item for item in data_a.get("test_items", [])}
    items_b = {item["id"]: item for item in data_b.get("test_items", [])}

    all_ids = set(list(items_a.keys()) + list(items_b.keys()))
    diffs = []

    for item_id in sorted(all_ids):
        a = items_a.get(item_id)
        b = items_b.get(item_id)

        if a and not b:
            diffs.append({
                "item_id": item_id,
                "item_name": a["name"],
                "status": "removed",
                "details": [],
            })
        elif b and not a:
            diffs.append({
                "item_id": item_id,
                "item_name": b["name"],
                "status": "added",
                "details": [],
            })
        elif a and b:
            changes = _compare_item_specs(a, b)
            if changes:
                diffs.append({
                    "item_id": item_id,
                    "item_name": a["name"],
                    "status": "changed",
                    "details": changes,
                })

    return diffs


def _compare_item_specs(a: dict, b: dict) -> list[dict]:
    """Compare specs between two versions of the same test item."""
    changes = []
    specs_a = a.get("specs", {})
    specs_b = b.get("specs", {})

    all_channels = set(list(specs_a.keys()) + list(specs_b.keys()))

    for ch in sorted(all_channels):
        sa = specs_a.get(ch, {})
        sb = specs_b.get(ch, {})

        for field in ["min", "max", "value"]:
            va = sa.get(field)
            vb = sb.get(field)
            if va != vb:
                changes.append({
                    "channel": ch,
                    "field": field,
                    "old": va,
                    "new": vb,
                })

    return changes
