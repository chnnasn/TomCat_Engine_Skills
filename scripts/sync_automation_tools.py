"""Synchronize and validate AutomationTools.json between TomCat_Engine and TomCat_Engine_Skills.

Usage:
    python scripts/sync_automation_tools.py --engine-root e:/Github/TomCat_Engine
    python scripts/sync_automation_tools.py --engine-root e:/Github/TomCat_Engine --export
    python scripts/sync_automation_tools.py --engine-root e:/Github/TomCat_Engine --check
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = REPO_ROOT / "src" / "tomcat_skills" / "catalog.json"
SKILLS_DIR = REPO_ROOT / "skills"

LEGACY_V1_85_TOOLS = {
    "editor_get_status", "scene_get_tree", "entity_get", "component_get_schema",
    "console_get_entries", "entity_create", "entity_delete", "entity_reparent",
    "component_add", "component_remove", "component_set", "editor_play",
    "editor_pause", "editor_step", "editor_stop", "scene_save", "history_undo",
    "history_redo", "automation_get_capabilities", "project_create", "project_open",
    "scene_new", "scene_open", "scene_save_as", "scene_get_archive",
    "scene_set_archive", "asset_list", "asset_read_text", "asset_write_text",
    "asset_import", "asset_set_import_settings", "asset_move", "asset_delete",
    "script_compile", "script_attach", "script_get_status", "build_get_settings",
    "build_set_scenes", "build_player", "prefab_save", "prefab_instantiate",
    "prefab_update", "prefab_get_overrides", "prefab_action",
    "profiler_set_recording", "profiler_get_frames", "runtime_start",
    "runtime_step", "runtime_get_input", "runtime_assert", "asset_validate",
    "asset_create_directory", "runtime_get_ui", "runtime_capture",
    "runtime_scene_status", "runtime_scene_load", "runtime_scene_unload",
    "runtime_scene_cancel", "runtime_scene_activation", "runtime_animator",
    "tilemap_set_cells", "module_list", "module_invoke", "save_list", "save_read",
    "save_write", "save_delete", "profiler_export", "project_get_settings",
    "project_set_settings", "player_get_settings", "player_set_settings",
    "asset_get_schema", "asset_check_text", "graphics_get_capabilities",
    "navigation_find_path", "spline_sample", "terrain_sample",
    "runtime_get_actions", "runtime_get_world", "runtime_raycast_3d",
    "runtime_spawn_vfx", "runtime_set_spline_following", "spline_set_points",
    "component_configure",
}

CORE_DISCOVERY_TOOLS = {
    "engine_get_info", "capability_list", "tool_search", "tool_get_schema",
    "operation_execute", "batch_execute", "job_get_status", "editor_get_status",
    "automation_get_capabilities",
}

TOOL_REF_PATTERN = re.compile(r"`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)`")
KNOWN_NON_TOOL_IDENTIFIERS = {
    "request_id", "scene_version", "entity_id", "component_id", "property_id",
    "parent_id", "target_id", "audio_handle", "expected_text", "entry_scene",
    "native_resolution", "data_version", "payload_hex", "project_open_pending",
    "project_open_error", "protocol_version", "workflow_version", "add_if_missing",
    "scene_path", "session_id", "is_pbr", "output_path", "output_directory",
    "job_id", "transaction_id", "chunk_cells", "base_height", "max_cut_fill",
    "layer_index", "clip_handle", "slot_id", "track_id", "font_size", "box_size",
    "window_mode", "save_directory", "log_directory", "crash_directory",
    "collision_masks", "layer_names", "flip_x", "flip_y", "maximum_units",
    "read_only", "tool_mode", "tomcat_skills", "tomcat_mcp", "run_command",
    "input_coordinates", "product_version", "engine_build", "managed_api",
    "scene_handle", "base_revision", "entity_ids", "from_xz", "to_xz",
    "default_albedo", "default_roughness", "tiling_scale", "min_spacing",
    "min_slope_deg", "max_slope_deg", "scale_min", "scale_max", "cell_size",
    "target_triangles", "active_radius", "retain_radius", "blend_in_ticks",
    "blend_out_ticks", "clip_name", "controller_handle", "blend_duration",
    "enable_retargeting", "avatar_mapping", "overlay_clip", "overlay_mask_bone",
    "overlay_weight", "duration_seconds", "display_rate", "start_seconds",
    "source_handle", "timeline_handle", "target_entity_id", "play_on_start",
    "time_seconds", "cell_height", "tag_filter", "value_type", "press_point",
    "dead_zone", "replace_existing", "player_slot", "body_type", "gravity_factor",
    "linear_damping", "angular_damping", "is_trigger", "joint_component",
    "connected_entity_id", "include_triggers", "layer_mask", "half_extents",
    "fixed_timestep", "collision_steps", "end_size", "end_color", "add_node",
    "remove_node_id", "add_link", "remove_link", "shader_path", "material_path",
    "event_name", "bus_name", "max_polyphony", "add_edge", "voice_id",
    "sky_color", "ground_color", "ambient_intensity", "bloom_strength",
    "ao_strength", "fog_enabled", "fog_color", "fog_start", "fog_end", "aa_mode",
    "realtime_gi", "inner_angle", "outer_angle", "cast_shadows", "box_projection",
    "use_gpu", "render_mode", "reference_resolution", "anchor_min", "anchor_max",
    "type_name", "near_clip", "far_clip", "focal_point", "mode_2d", "axis_view",
    "severity_min", "include_components", "include_assets", "addable_only",
    "after_sequence", "step_id", "open_total_ms", "open_first_response_ms",
    "open_main_max_ms", "open_script_slice_ms", "open_runtime_ms", "open_scene_ms",
    "build_id", "max_samples", "max_texture_slots", "gpu_timestamps",
    "async_readback", "point_count", "cell_count", "attachment_id",
    "activation_frames", "peak_ms", "keys_held", "keys_pressed", "keys_released",
    "advanced_seconds", "texture_bytes", "draw_calls", "cpu_ms", "gpu_ms",
    "asset_types", "allow_subassets", "schema_version", "display_name",
    "entity_reference", "used_by", "depends_on", "min_depth", "max_depth",
    "hit_pixels", "in_frustum", "editor_hidden", "selected_entity_id",
    "hovered_entity_id", "gizmo_mode", "gizmo_space", "gizmo_pivot",
    "drop_to_ground", "align_camera_to_view", "unhide_all", "toggle_hide",
    "continue_boundary", "batch_expand", "replace_root", "append_child",
    "update_blackboard", "keyboard_mouse", "mouse_button", "gamepad_button",
    "gamepad_axis", "gamepad_stick2d", "double_tap", "input_field", "scroll_view",
    "apply_property", "revert_property", "set_height", "set_speed", "set_clip",
    "save_as", "expect_error", "wait_until", "timeout_seconds",
}


def find_editor_exe(engine_root: Path, config: str) -> Path | None:
    candidate = engine_root / "build" / "windows" / "bin" / config / "TomCatInut" / "TomCatInut.exe"
    return candidate if candidate.is_file() else None


def validate_catalog(tools: list[dict]) -> list[str]:
    errors: list[str] = []
    if not isinstance(tools, list) or not tools:
        return ["Catalog must be a non-empty JSON list."]
    names = [t.get("name") for t in tools]
    if len(set(names)) != len(names):
        errors.append("Duplicate tool names found in catalog.")
    name_set = set(names)
    missing_legacy = sorted(LEGACY_V1_85_TOOLS - name_set)
    if missing_legacy:
        errors.append(f"Missing legacy V1 tools ({len(missing_legacy)}): {missing_legacy[:10]}")
    missing_core = sorted(CORE_DISCOVERY_TOOLS - name_set)
    if missing_core:
        errors.append(f"Missing core discovery tools: {missing_core}")
    for t in tools:
        name = t.get("name", "<unnamed>")
        schema = t.get("inputSchema")
        ann = t.get("annotations")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            errors.append(f"{name}: invalid inputSchema")
            continue
        if not isinstance(ann, dict) or not isinstance(ann.get("readOnlyHint"), bool):
            errors.append(f"{name}: missing boolean annotations.readOnlyHint")
            continue
        props = schema.get("properties", {})
        ro = ann["readOnlyHint"]
        for key in ("request_id", "scene_version"):
            if (key in props) != (not ro):
                errors.append(f"{name}: write envelope key '{key}' mismatch for readOnlyHint={ro}")
    return errors


def check_skill_tool_references(valid_tool_names: set[str]) -> list[str]:
    """Verify tool-like identifiers referenced in SKILL.md files."""
    warnings: list[str] = []
    # Prefixes that strongly identify MCP tool names rather than generic snake_case identifiers.
    tool_prefixes = (
        "editor_", "scene_", "entity_", "component_", "console_", "history_",
        "automation_", "project_", "player_", "asset_", "script_", "build_",
        "prefab_", "profiler_", "runtime_", "tilemap_", "module_", "save_",
        "graphics_", "navigation_", "spline_", "terrain_", "world_partition_",
        "foliage_", "hlod_", "pcg_", "avatar_", "montage_", "animator_3d_",
        "timeline_", "ai_", "input_", "physics3d_", "vfx_graph_", "particle_system_",
        "shader_graph_", "audio_", "rendering_", "ui_", "data_asset_",
        "viewport_", "transaction_", "batch_", "job_", "engine_", "capability_",
        "tool_", "operation_", "physics_", "performance_",
    )
    for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        for match in TOOL_REF_PATTERN.finditer(text):
            ident = match.group(1)
            if ident in valid_tool_names or ident in KNOWN_NON_TOOL_IDENTIFIERS:
                continue
            if ident.startswith(tool_prefixes):
                warnings.append(f"{skill_md.relative_to(REPO_ROOT)}: references unknown tool `{ident}`")
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-root", type=Path,
                        default=Path(os.environ.get("TOMCAT_ENGINE_ROOT", str(REPO_ROOT.parent / "TomCat_Engine"))))
    parser.add_argument("--config", default="Release", choices=("Debug", "Release", "Dist"))
    parser.add_argument("--export", action="store_true", help="Invoke TomCatInut.exe --export-automation-tools first.")
    parser.add_argument("--check", action="store_true", help="Verify sync and compatibility without modifying files.")
    args = parser.parse_args()

    engine_manifest = args.engine_root / "docs" / "AutomationTools.json"
    if args.export:
        exe = find_editor_exe(args.engine_root, args.config)
        if exe is None:
            print(f"ERROR: TomCatInut.exe not found under {args.engine_root} ({args.config})", file=sys.stderr)
            return 1
        subprocess.run([str(exe), "--export-automation-tools", str(engine_manifest)], check=True)
        raw = json.loads(engine_manifest.read_text(encoding="utf-8"))
        engine_manifest.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if not engine_manifest.is_file():
        print(f"ERROR: Engine manifest not found: {engine_manifest}", file=sys.stderr)
        return 1

    engine_tools = json.loads(engine_manifest.read_text(encoding="utf-8"))
    errors = validate_catalog(engine_tools)
    if errors:
        for err in errors:
            print("ERROR:", err, file=sys.stderr)
        return 1

    formatted = json.dumps(engine_tools, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not CATALOG_PATH.is_file():
            print(f"ERROR: Missing synced catalog: {CATALOG_PATH}", file=sys.stderr)
            return 1
        local_tools = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        if local_tools != engine_tools:
            print("ERROR: src/tomcat_skills/catalog.json is out of sync with TomCat_Engine/docs/AutomationTools.json. Run sync_automation_tools.py.", file=sys.stderr)
            return 1
    else:
        CATALOG_PATH.write_text(formatted, encoding="utf-8")

    skill_issues = check_skill_tool_references({t["name"] for t in engine_tools})
    if skill_issues:
        for issue in skill_issues:
            print("ERROR:", issue, file=sys.stderr)
        return 1

    ro_count = sum(1 for t in engine_tools if t["annotations"]["readOnlyHint"])
    print(f"OK: {len(engine_tools)} tools ({len(LEGACY_V1_85_TOOLS)} legacy compat, {ro_count} read-only, {len(engine_tools) - ro_count} write) synced and verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
