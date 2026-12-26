"""Unit tests for the TomCat Native Automation Framework (v2):
dynamic discovery modes, component-by-name reflection, transactions/batch,
async jobs, viewport feedback, auto-diagnostics, and dual-repo sync."""
from pathlib import Path
import subprocess
import sys
import unittest

from tomcat_skills.client import Client
from tomcat_skills.tools import (
    BY_NAME,
    CORE_DISCOVERY_NAMES,
    LEGACY_V1_NAMES,
    READ_ONLY,
    TOOLS,
    filter_tools,
)


class MockModernEditor(Client):
    def __init__(self, features=None, tool_names=None, tool_mode="all"):
        super().__init__(project=__file__, port=8091, token="test-token-0123456789", tool_mode=tool_mode)
        self._tool_names = tool_names if tool_names is not None else list(BY_NAME.keys())
        self._advertised_features = features if features is not None else [
            "project_open.async", "build.first_enabled", "player.native_resolution",
            "automation.discovery", "automation.transactions", "automation.batch",
            "automation.jobs", "automation.viewport", "automation.diagnostics",
            "component.by_name",
        ]
        self.calls = []

    def _send(self, path, payload=None):
        if path == "/health":
            return {"ok": True, "data": {
                "project": self.project, "session_id": "S1", "protocol_version": 1,
                "scene_version": "1:1", "project_open_pending": False,
            }}
        self.calls.append(payload)
        if payload["tool"] == "automation_get_capabilities":
            return {"ok": True, "data": {
                "tools": self._tool_names,
                "workflow_version": 2,
                "features": self._advertised_features,
            }}
        return {"ok": True, "data": {"echo": payload["tool"]}}


class FrameworkTests(unittest.TestCase):
    def test_catalog_counts_and_sets(self):
        self.assertGreaterEqual(len(TOOLS), 190)
        self.assertTrue(LEGACY_V1_NAMES.issubset(set(BY_NAME)))
        self.assertEqual(len(LEGACY_V1_NAMES), 85)
        self.assertTrue(CORE_DISCOVERY_NAMES.issubset(set(BY_NAME)))

    def test_tool_modes_core_compat_all(self):
        all_tools = MockModernEditor(tool_mode="all").available_tools()
        core_tools = MockModernEditor(tool_mode="core").available_tools()
        compat_tools = MockModernEditor(tool_mode="compat").available_tools()

        self.assertEqual(len(all_tools), len(TOOLS))
        self.assertEqual({t["name"] for t in core_tools}, CORE_DISCOVERY_NAMES)
        self.assertEqual({t["name"] for t in compat_tools}, LEGACY_V1_NAMES)

    def test_core_mode_falls_back_cleanly_on_legacy_editor(self):
        legacy = MockModernEditor(
            features=["project_open.async", "build.first_enabled", "player.native_resolution"],
            tool_names=sorted(LEGACY_V1_NAMES),
            tool_mode="core",
        )
        advertised = {t["name"]: t["inputSchema"] for t in legacy.available_tools()}
        self.assertEqual(set(advertised), LEGACY_V1_NAMES)
        # Legacy editors without component.by_name should require component_id and omit component.
        self.assertNotIn("component", advertised["component_configure"]["properties"])
        self.assertIn("component_id", advertised["component_configure"]["required"])

    def test_modern_component_configure_supports_component_name(self):
        modern = MockModernEditor(tool_mode="all")
        advertised = {t["name"]: t["inputSchema"] for t in modern.available_tools()}
        self.assertIn("component", advertised["component_configure"]["properties"])
        res = modern.call("component_configure", {
            "entity_id": "123456",
            "component": "TomCat.Rigidbody3D",
            "add_if_missing": True,
            "values": {"Mass": 10},
        })
        self.assertTrue(res["ok"])
        self.assertEqual(modern.calls[-1]["arguments"]["component"], "TomCat.Rigidbody3D")

    def test_core_discovery_and_batch_and_jobs_are_callable(self):
        editor = MockModernEditor(tool_mode="core")
        for ro_tool, args in [
            ("engine_get_info", {}),
            ("capability_list", {}),
            ("tool_search", {"module": "terrain"}),
            ("tool_get_schema", {"tool": "terrain_create"}),
            ("job_list", {}),
            ("job_get_status", {"job_id": "job-1"}),
            ("scene_validate", {}),
            ("project_validate", {}),
        ]:
            self.assertIn(ro_tool, READ_ONLY)
            self.assertTrue(editor.call(ro_tool, args)["ok"], ro_tool)
        batch = editor.call("batch_execute", {
            "label": "Create Village",
            "operations": [
                {"id": "h1", "tool": "entity_create", "arguments": {"name": "House_1"}},
                {"tool": "component_configure", "arguments": {"entity_id": "$h1.id", "component": "TomCat.Mesh", "add_if_missing": True, "values": {"PrimitiveType": 1}}},
            ],
        })
        self.assertTrue(batch["ok"])
        self.assertIn("request_id", batch)

    def test_filter_tools_invalid_mode(self):
        with self.assertRaises(ValueError):
            filter_tools(TOOLS, "invalid")

    def test_all_fifteen_domain_modules_present(self):
        required_tools = [
            # Terrain
            "terrain_create", "terrain_sculpt", "terrain_paint_layer", "terrain_set_holes", "terrain_grade_road",
            # Open World
            "world_partition_create", "foliage_paint", "hlod_bake", "pcg_bake",
            # Skeletal Animation
            "avatar_guess", "avatar_validate", "montage_create", "animator_3d_configure",
            # Timeline
            "timeline_create", "timeline_add_track", "timeline_add_clip", "timeline_bind_entity",
            # Navigation
            "navigation_bake", "navigation_find_path", "navigation_validate",
            # AI
            "ai_bt_create", "ai_bt_edit_node", "ai_bt_inspect", "ai_blackboard_configure",
            # Input
            "input_asset_get", "input_action_upsert", "input_binding_upsert",
            # 3D Physics
            "physics3d_configure_body", "physics3d_raycast", "physics3d_overlap", "physics3d_sweep",
            # VFX
            "vfx_graph_edit", "vfx_graph_compile", "particle_system_configure",
            # Shader Graph
            "shader_graph_create", "shader_graph_edit", "shader_graph_compile", "shader_graph_export_material",
            # Audio
            "audio_get_status", "audio_set_mixer", "audio_sound_graph_create", "audio_preview_play",
            # Rendering
            "rendering_configure_environment", "rendering_create_light", "rendering_create_reflection_probe",
            # UI
            "ui_create_canvas", "ui_create_widget", "ui_inspect_layout",
            # Data Assets
            "data_asset_create", "data_asset_get", "data_asset_set_fields",
            # Viewport & Diagnostics
            "viewport_capture", "viewport_capture_depth", "viewport_capture_normals", "viewport_focus_entity",
            "viewport_set_camera", "viewport_pick_entity", "viewport_get_visibility",
            "project_validate", "scene_validate", "asset_find_missing", "asset_find_references",
            "script_get_diagnostics", "physics_validate", "rendering_validate", "performance_analyze",
        ]
        for tool_name in required_tools:
            self.assertIn(tool_name, BY_NAME, f"Missing native tool: {tool_name}")

    def test_sync_script_check_passes_when_engine_available(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "sync_automation_tools.py"
        engine_root = Path(__file__).resolve().parents[2] / "TomCat_Engine"
        if not (engine_root / "docs" / "AutomationTools.json").is_file():
            self.skipTest("Sibling TomCat_Engine repo not present")
        proc = subprocess.run(
            [sys.executable, str(script), "--engine-root", str(engine_root), "--check"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
