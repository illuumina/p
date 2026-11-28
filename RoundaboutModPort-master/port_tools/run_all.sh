#!/bin/bash
# Re-runs every codemod, in order, against a pristine 1.20.1 tree.  Usage: port_tools/run_all.sh <repo-root>
set -e; ROOT="${1:-.}"; cd "$(dirname "$0")"
python3 00_misc_fixes.py "$ROOT"
for i in 1 2 3; do python3 01_resource_location.py "$ROOT" | grep -v ' 0 constructions' || true; done
python3 03_synched_data.py "$ROOT"
python3 04_render_color.py "$ROOT"
python3 06_signatures.py "$ROOT"
python3 07_effects.py "$ROOT"
python3 08_renames.py "$ROOT"
python3 09_disc_components.py "$ROOT"
python3 10_api_renames.py "$ROOT"
python3 11_item_data.py "$ROOT"
python3 12_stack_serialization.py "$ROOT"
python3 13_overrides.py "$ROOT"
python3 14_potions_food.py "$ROOT"
python3 15_enchantments.py "$ROOT"
python3 16_vertex_builder.py "$ROOT"
python3 17_skins.py "$ROOT"
