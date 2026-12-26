"""Public TomCat automation tool catalog, synced from TomCat_Engine/docs/AutomationTools.json.

Supports three MCP tool exposure modes:
- "core":   Compact dynamic-discovery core toolset (engine_get_info, capability_list,
            tool_search, tool_get_schema, operation_execute, batch_execute,
            job_get_status, editor_get_status, automation_get_capabilities).
- "compat": Legacy 85-tool V1 compatibility catalog.
- "all":    All mutually supported native automation tools.
"""
from __future__ import annotations

import json
from pathlib import Path

_CATALOG_FILE = Path(__file__).with_name("catalog.json")


def load_catalog() -> list[dict]:
    return json.loads(_CATALOG_FILE.read_text(encoding="utf-8"))


TOOLS: list[dict] = load_catalog()
BY_NAME: dict[str, dict] = {item["name"]: item for item in TOOLS}
READ_ONLY: set[str] = {
    item["name"] for item in TOOLS if item.get("annotations", {}).get("readOnlyHint", False)
}

CORE_DISCOVERY_NAMES: set[str] = {
    "engine_get_info",
    "capability_list",
    "tool_search",
    "tool_get_schema",
    "operation_execute",
    "batch_execute",
    "job_get_status",
    "editor_get_status",
    "automation_get_capabilities",
}

LEGACY_V1_NAMES: set[str] = {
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


def filter_tools(catalog: list[dict], mode: str = "all") -> list[dict]:
    """Filter a mutually-supported tool catalog by exposure mode."""
    if mode not in ("all", "core", "compat"):
        raise ValueError(f"Unsupported tool mode: {mode!r}. Expected 'core', 'compat' or 'all'.")
    if mode == "all":
        return catalog
    if mode == "compat":
        return [item for item in catalog if item["name"] in LEGACY_V1_NAMES]
    # Dynamic discovery core mode: fall back to full mutually-supported list
    # when connected to a legacy V1 Editor that does not advertise operation_execute.
    names = {item["name"] for item in catalog}
    if "operation_execute" not in names or "tool_search" not in names:
        return catalog
    return [item for item in catalog if item["name"] in CORE_DISCOVERY_NAMES]
