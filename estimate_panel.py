# -*- coding: utf-8 -*-
"""Smart AI CAD 估價面板 — 材質下拉選單（協作單 tkt_f9f7a3af5b52）。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

_ROOT = Path(__file__).resolve().parent
_CONFIG_PATH = _ROOT / "estimate_panel_config.json"
_CAD_ROOT = _ROOT / "Smart AI CAD"
if str(_CAD_ROOT) not in sys.path:
    sys.path.insert(0, str(_CAD_ROOT))

from core.quote_engine import estimate_from_facts  # noqa: E402


def load_config(path: Path | None = None) -> Dict[str, Any]:
    cfg_path = path or _CONFIG_PATH
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    options = data.get("material_options") or []
    if not options:
        raise ValueError("material_options must not be empty")
    return data


def material_choices(config: Dict[str, Any]) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for item in config.get("material_options") or []:
        value = str(item.get("value") or "").strip()
        if not value:
            continue
        label = str(item.get("label") or value).strip()
        out.append((value, label))
    if not out:
        raise ValueError("material_options has no valid entries")
    return out


def default_material(config: Dict[str, Any], choices: List[Tuple[str, str]]) -> str:
    default = str((config.get("panel") or {}).get("default_material") or "").strip()
    values = {v for v, _ in choices}
    if default in values:
        return default
    return choices[0][0]


def build_quote_facts(config: Dict[str, Any], material: str) -> Dict[str, Any]:
    facts = dict(config.get("demo_quote_facts") or {})
    facts["material"] = material
    facts.setdefault("schema_version", "0.1")
    facts.setdefault("source_id", "estimate_panel")
    facts.setdefault("units", "mm")
    facts.setdefault("qty", 1)
    return facts


def run_self_test(config_path: Path | None = None) -> None:
    config = load_config(config_path)
    choices = material_choices(config)
    default = default_material(config, choices)
    values = [v for v, _ in choices]

    assert default in values, "default material must exist in material_options"
    assert "S50C" in values and "AL6061" in values, "expected common materials in options"

    facts = build_quote_facts(config, default)
    result = estimate_from_facts(facts)
    assert result.get("ok") is True
    assert result.get("material") == default

    alt = "S50C" if default != "S50C" else values[-1]
    alt_result = estimate_from_facts(build_quote_facts(config, alt))
    assert alt_result.get("material") == alt
    assert alt_result.get("subtotal") != result.get("subtotal") or alt == default

    print(
        json.dumps(
            {
                "ok": True,
                "material_options": [{"value": v, "label": l} for v, l in choices],
                "default_material": default,
                "sample_quote": {"material": result["material"], "subtotal": result["subtotal"]},
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def create_material_dropdown(parent: Any, config: Dict[str, Any]) -> Tuple[Any, Any]:
    import tkinter as tk
    from tkinter import ttk

    choices = material_choices(config)
    default = default_material(config, choices)
    labels = [label for _, label in choices]
    label_to_value = {label: value for value, label in choices}
    value_to_label = {value: label for value, label in choices}

    material_var = tk.StringVar(value=value_to_label[default])
    material_dropdown = ttk.Combobox(
        parent,
        textvariable=material_var,
        values=labels,
        state="readonly",
        width=24,
    )
    material_dropdown.grid(row=2, column=1, padx=5, pady=5, sticky="w")

    def selected_material() -> str:
        label = material_var.get()
        return label_to_value.get(label, default)

    return material_dropdown, selected_material


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart AI CAD estimate panel")
    parser.add_argument("--self-test", action="store_true", help="Run config/quote checks without GUI")
    parser.add_argument("--config", type=Path, default=_CONFIG_PATH, help="Path to panel config JSON")
    args = parser.parse_args()

    if args.self_test:
        run_self_test(args.config)
        return

    import tkinter as tk
    from tkinter import ttk

    config = load_config(args.config)
    panel_cfg = config.get("panel") or {}

    root = tk.Tk()
    root.title(str(panel_cfg.get("title") or "Smart AI CAD 估價面板"))

    frame = tk.Frame(root, padx=12, pady=12)
    frame.pack(fill="both", expand=True)

    tk.Label(frame, text="材質").grid(row=2, column=0, padx=5, pady=5, sticky="e")
    _, selected_material = create_material_dropdown(frame, config)

    result_var = tk.StringVar(value="請選擇材質後按「估價」")
    tk.Label(frame, textvariable=result_var, justify="left", wraplength=360).grid(
        row=4, column=0, columnspan=2, padx=5, pady=10, sticky="w"
    )

    def on_quote() -> None:
        material = selected_material()
        result = estimate_from_facts(build_quote_facts(config, material))
        result_var.set(
            f"材質: {result['material']}\n"
            f"數量: {result['qty']}\n"
            f"小計: {result['subtotal']} {result['currency']}\n"
            f"{result.get('note', '')}"
        )

    ttk.Button(frame, text="估價", command=on_quote).grid(row=3, column=0, columnspan=2, pady=8)
    root.mainloop()


if __name__ == "__main__":
    main()
