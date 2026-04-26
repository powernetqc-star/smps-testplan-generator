"""
SMPS Test Plan Generator - Flask Application
Powernet Technologies Corp.

Single-user desktop app: serves SPA + REST API for PDF parsing,
test plan building, export, and revision history.
"""

import json
import os
from io import BytesIO

from flask import Flask, jsonify, request, render_template, send_file

from parser.pdf_parser import parse_document
from parser.spec_extractor import extract_all_specs
from parser.type_detector import get_default_process_items
from export.excel_export import generate_excel, build_columns
from export.pdf_export import generate_pdf
from data.storage import (
    load_config, save_config,
    save_parsed_data, load_parsed_data,
    save_testplan, load_testplan,
    list_projects, delete_project, compare_revisions,
)

app = Flask(__name__)
app.secret_key = "smps-testplan-local"

# ── In-memory state (single user desktop app) ──────────────────────
_state = {
    "parsed_result": None,
    "builder_state": None,
}


def _get_translations(lang: str) -> dict:
    """Load translation dict for given language code."""
    i18n_dir = os.path.join(os.path.dirname(__file__), "i18n")
    path = os.path.join(i18n_dir, f"{lang}.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    # Fallback to English
    en_path = os.path.join(i18n_dir, "en.json")
    with open(en_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ── Pages ───────────────────────────────────────────────────────────

@app.route("/")
def index():
    config = load_config()
    lang = config.get("language", "en")
    translations = _get_translations(lang)
    return render_template("index.html", lang=lang, t=translations)


# ── Language ────────────────────────────────────────────────────────

@app.route("/api/lang", methods=["POST"])
def set_language():
    lang = request.json.get("lang", "en")
    config = load_config()
    config["language"] = lang
    save_config(config)
    return jsonify({"ok": True, "lang": lang, "translations": _get_translations(lang)})


@app.route("/api/lang", methods=["GET"])
def get_language():
    config = load_config()
    lang = config.get("language", "en")
    return jsonify({"lang": lang, "translations": _get_translations(lang)})


# ── Upload & Parse ──────────────────────────────────────────────────

@app.route("/api/upload", methods=["POST"])
def upload_pdf():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    f = request.files["file"]
    pdf_bytes = f.read()

    # Parse
    doc = parse_document(pdf_bytes)
    if "error" in doc:
        return jsonify({"error": doc["error"]}), 400

    result = extract_all_specs(
        doc["pages"],
        doc["spec_pages"],
        doc["spec_tables"],
    )

    _state["parsed_result"] = result
    _state["builder_state"] = None  # Reset builder on new upload

    return jsonify({
        "ok": True,
        "product_info": result["product_info"],
        "output_channels": result["output_channels"],
        "test_items": result["test_items"],
        "input_specs": result.get("input_specs", {}),
        "protection_specs": result.get("protection_specs", {}),
        "led_specs": result.get("led_specs"),
        "item_count": len(result["test_items"]),
    })


@app.route("/api/parsed", methods=["GET"])
def get_parsed():
    r = _state["parsed_result"]
    if not r:
        return jsonify({"error": "No data parsed yet"}), 404
    return jsonify({
        "product_info": r["product_info"],
        "output_channels": r["output_channels"],
        "test_items": r["test_items"],
    })


# ── Builder ─────────────────────────────────────────────────────────

@app.route("/api/builder/state", methods=["GET"])
def get_builder_state():
    r = _state["parsed_result"]
    if not r:
        return jsonify({"error": "No data"}), 404

    # Auto-init if needed
    if _state["builder_state"] is None:
        ptype = r["product_info"].get("product_type", "SMPS")
        _state["builder_state"] = _init_builder(r["test_items"], ptype)

    return jsonify({
        "builder": _state["builder_state"],
        "items": r["test_items"],
        "product_info": r["product_info"],
        "output_channels": r["output_channels"],
    })


@app.route("/api/builder/add", methods=["POST"])
def builder_add_item():
    data = request.json
    proc = data["process"]
    item_id = data["item_id"]

    bs = _state["builder_state"]
    if proc not in bs:
        bs[proc] = {"items": []}

    items = bs[proc]["items"]
    # Prevent duplicates
    if any(e["item_id"] == item_id for e in items):
        return jsonify({"ok": False, "msg": "Already exists"})

    items.append({"item_id": item_id, "order": len(items) + 1, "spec_overrides": {}})
    return jsonify({"ok": True, "builder": bs})


@app.route("/api/builder/remove", methods=["POST"])
def builder_remove_item():
    data = request.json
    proc = data["process"]
    idx = data["index"]

    items = _state["builder_state"][proc]["items"]
    if 0 <= idx < len(items):
        items.pop(idx)
        for i, e in enumerate(items):
            e["order"] = i + 1

    return jsonify({"ok": True, "builder": _state["builder_state"]})


@app.route("/api/builder/move", methods=["POST"])
def builder_move_item():
    data = request.json
    proc = data["process"]
    from_idx = data["from"]
    to_idx = data["to"]

    items = _state["builder_state"][proc]["items"]
    if 0 <= from_idx < len(items) and 0 <= to_idx < len(items):
        items[from_idx], items[to_idx] = items[to_idx], items[from_idx]
        for i, e in enumerate(items):
            e["order"] = i + 1

    return jsonify({"ok": True, "builder": _state["builder_state"]})


@app.route("/api/builder/update-spec", methods=["POST"])
def builder_update_spec():
    data = request.json
    proc = data["process"]
    idx = data["index"]
    overrides = data["overrides"]  # dict of {channel: {min, max, value}}

    entry = _state["builder_state"][proc]["items"][idx]
    entry["spec_overrides"] = overrides

    return jsonify({"ok": True})


@app.route("/api/builder/reset", methods=["POST"])
def builder_reset():
    r = _state["parsed_result"]
    if not r:
        return jsonify({"error": "No data"}), 404

    ptype = r["product_info"].get("product_type", "SMPS")
    _state["builder_state"] = _init_builder(r["test_items"], ptype)
    return jsonify({"ok": True, "builder": _state["builder_state"]})


@app.route("/api/builder/save", methods=["POST"])
def builder_save():
    r = _state["parsed_result"]
    bs = _state["builder_state"]
    if not r or not bs:
        return jsonify({"error": "No data"}), 404

    info = r["product_info"]
    model = info.get("model_name", "unknown")
    pn = info.get("part_number", "unknown")
    rev = info.get("revision", "RA")

    # Save parsed data
    save_parsed_data(model, pn, rev, {
        "product_info": info,
        "output_channels": r["output_channels"],
        "test_items": r["test_items"],
        "input_specs": r.get("input_specs", {}),
        "protection_specs": r.get("protection_specs", {}),
        "led_specs": r.get("led_specs"),
    })

    # Save test plan
    save_testplan(model, pn, rev, {
        "model_name": model,
        "part_number": pn,
        "revision": rev,
        "processes": bs,
    })

    return jsonify({"ok": True, "msg": f"Saved: {model} / {rev}"})


# ── Export ──────────────────────────────────────────────────────────

@app.route("/api/export/excel")
def export_excel():
    r = _state["parsed_result"]
    bs = _state["builder_state"]
    if not r or not bs:
        return jsonify({"error": "No data"}), 404

    info = r["product_info"]
    items = r["test_items"]
    channels = r["output_channels"]
    item_map = {it["id"]: it for it in items}

    excel_bytes = generate_excel(info, items, channels, bs, item_map)

    fname = f"TestPlan_{info.get('model_name', '')}_{info.get('revision', '')}.xlsx"
    return send_file(
        BytesIO(excel_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=fname,
    )


@app.route("/api/export/pdf")
def export_pdf_route():
    r = _state["parsed_result"]
    bs = _state["builder_state"]
    if not r or not bs:
        return jsonify({"error": "No data"}), 404

    info = r["product_info"]
    items = r["test_items"]
    channels = r["output_channels"]
    item_map = {it["id"]: it for it in items}

    pdf_bytes = generate_pdf(info, items, channels, bs, item_map)

    fname = f"TestPlan_{info.get('model_name', '')}_{info.get('revision', '')}.pdf"
    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=fname,
    )


# ── History ─────────────────────────────────────────────────────────

@app.route("/api/history")
def get_history():
    return jsonify({"projects": list_projects()})


@app.route("/api/history/load", methods=["POST"])
def history_load():
    data = request.json
    model = data["model"]
    pn = data["part_number"]
    rev = data["revision"]

    parsed = load_parsed_data(model, pn, rev)
    if not parsed:
        return jsonify({"error": "Not found"}), 404

    _state["parsed_result"] = parsed

    plan = load_testplan(model, pn, rev)
    if plan:
        _state["builder_state"] = plan.get("processes")
    else:
        ptype = parsed.get("product_info", {}).get("product_type", "SMPS")
        _state["builder_state"] = _init_builder(parsed.get("test_items", []), ptype)

    return jsonify({
        "ok": True,
        "product_info": parsed["product_info"],
        "output_channels": parsed.get("output_channels", []),
        "test_items": parsed.get("test_items", []),
        "builder": _state["builder_state"],
    })


@app.route("/api/history/delete", methods=["POST"])
def history_delete():
    data = request.json
    delete_project(data["model"], data["part_number"], data.get("revision"))
    return jsonify({"ok": True})


@app.route("/api/history/compare", methods=["POST"])
def history_compare():
    data = request.json
    diffs = compare_revisions(
        data["model"], data["part_number"],
        data["rev_a"], data["rev_b"],
    )
    return jsonify({"diffs": diffs})


# ── Helpers ─────────────────────────────────────────────────────────

def _init_builder(items, product_type):
    defaults = get_default_process_items(product_type)
    item_map = {it["id"]: it for it in items}

    state = {}
    for proc_name, item_ids in defaults.items():
        proc_items = []
        order = 1
        for iid in item_ids:
            if iid in item_map:
                proc_items.append({"item_id": iid, "order": order, "spec_overrides": {}})
                order += 1
        state[proc_name] = {"items": proc_items}
    return state


# ── Run ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
