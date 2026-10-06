"""Public V1 tool catalog, shared by MCP, CLI help and tests."""

ID = {"type": "string", "pattern": "^[0-9]+$", "description": "Decimal uint64 string; never convert IDs to floating point."}
ENTITY = {"entity_id": ID}
COMPONENT = {**ENTITY, "component_id": ID}
READ_ONLY = {"editor_get_status", "scene_get_tree", "entity_get", "component_get_schema", "console_get_entries"}
READ_ONLY.update({"automation_get_capabilities", "scene_get_archive", "asset_list", "asset_read_text",
                  "script_get_status", "build_get_settings", "profiler_get_frames", "runtime_get_input", "runtime_assert"})
READ_ONLY.update({"runtime_get_ui", "runtime_scene_status", "module_list", "save_list", "project_get_settings", "player_get_settings"})
READ_ONLY.add("prefab_get_overrides")


def tool(name, description, properties=None, required=()):
    properties = dict(properties or {})
    if name not in READ_ONLY:
        properties["request_id"] = {"type": "string", "description": "Only for retrying an ambiguous call: use its returned request_id in this same MCP session. Omit for a new operation."}
        properties["scene_version"] = {"type": "string", "description": "Optional optimistic precondition from editor_get_status or scene_get_tree."}
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False},
            "annotations": {"readOnlyHint": name in READ_ONLY, "openWorldHint": False,
                            "destructiveHint": name not in READ_ONLY}}


TOOLS = [
    tool("editor_get_status", "Read connected project, session ID, scene version, edit/play/pause state and dirty flag."),
    tool("scene_get_tree", "Read active scene entities with parent IDs and component IDs (runtime scene during Play).",
         {"offset": {"type": "integer", "minimum": 0}, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}),
    tool("entity_get", "Read one active-scene entity and its registered component property values.", ENTITY, ["entity_id"]),
    tool("component_get_schema", "Discover actual component/property IDs, kinds, names and supported writes. Query before editing; do not guess IDs."),
    tool("console_get_entries", "Read compiler/runtime diagnostics. Severity 0=trace, 1=info, 2=warning, 3=error. Play may clear older entries.",
         {"after": ID, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}),
    tool("entity_create", "Create an entity in the Edit scene with one undo entry; returns its actual unique name and ID.",
         {"name": {"type": "string", "minLength": 1, "maxLength": 256}}, ["name"]),
    tool("entity_delete", "Delete an entity subtree in Edit mode, using the engine structural command validator.", ENTITY, ["entity_id"]),
    tool("entity_reparent", "Change parent in Edit mode; parent_id=null makes a root. Cycles are rejected.",
         {**ENTITY, "parent_id": {"anyOf": [ID, {"type": "null"}]}}, ["entity_id", "parent_id"]),
    tool("component_add", "Add an engine-owned component supported by the discovered schema, in Edit mode.", COMPONENT, list(COMPONENT)),
    tool("component_remove", "Remove a removable engine-owned component in Edit mode.", COMPONENT, list(COMPONENT)),
    tool("component_set", "Set one property through its registered validator. Vectors are arrays; int64/uint64 are decimal strings. Edit mode only.",
         {**COMPONENT, "property_id": ID, "value": {"anyOf": [{"type": "boolean"}, {"type": "number"}, {"type": "string"},
            {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 4}]}},
         [*COMPONENT, "property_id", "value"]),
    tool("editor_play", "Start the current scene using normal Editor Play checks. Read console diagnostics on failure."),
    tool("editor_pause", "Pause Play; an already-paused scene stays paused."),
    tool("editor_step", "Advance a paused runtime scene by exactly one fixed 1/60 second step; returns after the step completes."),
    tool("editor_stop", "Stop Play and restore the authoring scene; runtime modifications are discarded."),
    tool("scene_save", "Save the authoring scene to its existing path in Edit mode. Use scene_save_as for an unsaved scene."),
    tool("history_undo", "Undo one scene edit in Edit mode, including manual edits. Inspect scene before undoing."),
    tool("history_redo", "Redo one scene edit in Edit mode."),
]
TEXT = {"type": "string"}
PATH = {"type": "string", "description": "Relative path. Asset operations are relative to Assets; project operations to TOMCAT_AUTOMATION_WORKSPACE."}
BOOL = {"type": "boolean"}
TOOLS += [
    tool("automation_get_capabilities", "List tools implemented by the connected native service; check before using new workflow APIs."),
    tool("project_create", "Create and open a project in a new/empty workspace directory. Current scene must be saved.", {"path": PATH, "name": TEXT, "template": {"enum": ["2D", "3D"]}}, ["path", "name"]),
    tool("project_open", "Open a project within the configured automation workspace. Current scene must be saved.", {"path": PATH}, ["path"]),
    tool("scene_new", "Create an empty authoring scene. Save the current scene first."),
    tool("scene_open", "Open an existing scene asset. Save the current scene first.", {"path": PATH}, ["path"]),
    tool("scene_save_as", "Save an authoring scene to a new .tomcat asset, without a file dialog.", {"path": PATH}, ["path"]),
    tool("scene_get_archive", "Read the canonical scene document, including complex UI, animation, tilemap and script fields."),
    tool("scene_set_archive", "Validate and atomically replace the authoring scene from a canonical document, with undo. Read the current archive and preserve identities.", {"document": TEXT}, ["document"]),
    tool("asset_list", "List registered assets and handles in stable path order.", {"offset": {"type": "integer", "minimum": 0}, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}),
    tool("asset_read_text", "Read a text asset up to 512 KiB.", {"path": PATH}, ["path"]),
    tool("asset_write_text", "Atomically write/register a script or supported text asset. Replacing a file requires its exact prior contents as expected_text.", {"path": PATH, "text": TEXT, "expected_text": TEXT}, ["path", "text"]),
    tool("asset_import", "Register an existing project asset and return its stable handle.", {"path": PATH}, ["path"]),
    tool("asset_set_import_settings", "Set import settings through the native asset manager.", {"handle": ID, "settings": {"type": "object", "additionalProperties": TEXT}}, ["handle", "settings"]),
    tool("asset_move", "Move an asset and its identity sidecar together.", {"handle": ID, "path": PATH}, ["handle", "path"]),
    tool("asset_delete", "Delete an unreferenced asset. Referenced assets are rejected.", {"handle": ID}, ["handle"]),
    tool("script_compile", "Start asynchronous C# compilation. Poll script_get_status and inspect console diagnostics."),
    tool("script_attach", "Attach a compiled C# script with metadata defaults and undo.", {**ENTITY, "handle": ID}, ["entity_id", "handle"]),
    tool("script_get_status", "Read compilation state and whether current source has a validated build."),
    tool("build_get_settings", "Read entry scene and ordered build scenes."),
    tool("build_set_scenes", "Validate and persist entry scene and ordered scene list.", {"entry_scene": ID, "scenes": {"type": "array", "maxItems": 256, "items": {"type": "object", "properties": {"handle": ID, "enabled": BOOL}, "required": ["handle"], "additionalProperties": False}}}, ["entry_scene", "scenes"]),
    tool("build_player", "Build the current project through the native Player pipeline. Long builds may return OUTCOME_UNKNOWN; retain request_id and inspect/retry that same request only.", {"development": BOOL}),
    tool("prefab_save", "Save an entity subtree as a new .tcprefab asset.", {**ENTITY, "path": PATH}, ["entity_id", "path"]),
    tool("prefab_instantiate", "Create a linked prefab instance with fresh identities and undo.", {"handle": ID, "parent_id": ID}, ["handle"]),
    tool("prefab_update", "Refresh a linked prefab instance; revert=true also discards its overrides. Undoable.", {**ENTITY, "revert": BOOL}, ["entity_id"]),
    tool("prefab_get_overrides", "Read linked-instance override paths.", ENTITY, ["entity_id"]),
    tool("prefab_action", "Apply all overrides, unpack, or apply/revert one property using the same native file/scene undo path as the Inspector.", {**ENTITY, "action": {"enum": ["apply", "unpack", "apply_property", "revert_property"]}, "target_id": ID, "component_id": ID, "property_id": ID}, ["entity_id", "action"]),
    tool("profiler_set_recording", "Enable or disable bounded native frame profiling.", {"enabled": BOOL}, ["enabled"]),
    tool("profiler_get_frames", "Read up to 240 captured frame summaries, GPU/CPU timing and resource usage."),
    tool("runtime_start", "Start Play paused at frame zero, with isolated test input. Compile/save/enable the scene first.", {"width": {"type": "integer", "minimum": 16, "maximum": 4096}, "height": {"type": "integer", "minimum": 16, "maximum": 4096}}),
    tool("runtime_step", "Advance 1..600 fixed frames. First-frame events support key/button(code,action=press/release/repeat), pointer/scroll(x,y), text(text), focus(focused). Coordinates are game framebuffer pixels.", {"frames": {"type": "integer", "minimum": 1, "maximum": 600}, "events": {"type": "array", "maxItems": 1024, "items": {"type": "object"}}}),
    tool("runtime_get_input", "Read the last deterministic input snapshot and frame number."),
    tool("runtime_assert", "Assert an active-scene registered property equals value; float/vector tolerance is optional.", {**COMPONENT, "property_id": ID, "value": {}, "tolerance": {"type": "number", "minimum": 0}}, [*COMPONENT, "property_id", "value"]),
]
TOOLS += [
    tool("asset_validate", "Import and validate the current source through the native artifact pipeline.", {"handle": ID}, ["handle"]),
    tool("asset_create_directory", "Create one Assets subdirectory; its parent must exist.", {"path": PATH}, ["path"]),
    tool("runtime_get_ui", "Read runtime UI rectangles, transformed centers, resolved text and click state."),
    tool("runtime_capture", "Render the deterministic runtime to a PPM artifact without advancing time; returns its local path."),
    tool("runtime_scene_status", "Read streaming state, progress, loaded scenes and activation timings."),
    tool("runtime_scene_load", "Request asynchronous scene loading. In deterministic sessions, runtime_step advances activation.", {"handle": ID, "additive": BOOL}, ["handle"]),
    tool("runtime_scene_unload", "Queue unloading one loaded scene.", {"handle": ID}, ["handle"]),
    tool("runtime_scene_cancel", "Cancel a pending scene load when the engine permits it."),
    tool("runtime_scene_activation", "Gate activation and optionally set its native work budget. Supply both budget fields together.", {"allow": BOOL, "maximum_units": {"type": "integer", "minimum": 1}, "milliseconds": {"type": "number", "minimum": 0}}, ["allow"]),
    tool("runtime_animator", "Drive or inspect a running sprite animator.", {**ENTITY, "action": {"enum": ["status", "play", "stop", "bool", "int", "float", "trigger"]}, "name": TEXT, "value": {}}, ["entity_id", "action"]),
    tool("tilemap_set_cells", "Paint or erase a bounded cell batch with one undo entry. Cells contain x,y,sprite or erase, optional tint/flip_x/flip_y/rotation.", {**ENTITY, "cells": {"type": "array", "maxItems": 10000, "items": {"type": "object"}}}, ["entity_id", "cells"]),
    tool("module_list", "List loaded native modules and their published editor commands."),
    tool("module_invoke", "Invoke a uniquely named command published by an already loaded native module.", {"module": TEXT, "command": TEXT}, ["module", "command"]),
    tool("save_list", "List slots in the isolated runtime_start save directory."),
    tool("save_read", "Read and verify an isolated save slot; may recover its backup. Payload is returned as hex bytes.", {"slot": TEXT}, ["slot"]),
    tool("save_write", "Write a text payload using the engine's atomic save container in the isolated test directory.", {"slot": TEXT, "text": TEXT, "data_version": {"type": "integer", "minimum": 0}}, ["slot", "text", "data_version"]),
    tool("save_delete", "Delete one isolated test slot and its backup.", {"slot": TEXT}, ["slot"]),
    tool("profiler_export", "Export a Chrome trace artifact from captured native frames."),
    tool("project_get_settings", "Read project tags, layer names and collision masks."),
    tool("project_set_settings", "Validate and persist project tags, layers and collision masks.", {"tags": {"type": "array", "items": TEXT}, "layer_names": {"type": "array", "items": TEXT, "minItems": 16, "maxItems": 16}, "collision_masks": {"type": "array", "items": {"type": "integer", "minimum": 0, "maximum": 65535}, "minItems": 16, "maxItems": 16}}),
    tool("player_get_settings", "Read product, window, icon and data-directory settings."),
    tool("player_set_settings", "Validate and persist Player settings.", {**{key: TEXT for key in ("product", "company", "version", "window_mode", "save_directory", "log_directory", "crash_directory")}, "icon": ID, "width": {"type": "integer"}, "height": {"type": "integer"}, "resizable": BOOL, "vsync": BOOL}),
]
BY_NAME = {item["name"]: item for item in TOOLS}
