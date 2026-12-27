"""Compatibility with legacy, tagged 1.0.0, and extended Editors."""
import json
import os
from pathlib import Path
import unittest

from tomcat_skills.client import Client, AutomationError
from tomcat_skills.tools import BY_NAME, LEGACY_V1_NAMES, READ_ONLY, TOOLS


class Editor(Client):
    def __init__(self, modern=True):
        super().__init__(project=__file__, port=8091, token="test-token-0123456789")
        self.health = dict(project=self.project, session_id="A", protocol_version=1, scene_version="2:3")
        if modern:
            self.health["project_open_pending"] = False
        self.info = {"tools": ["editor_get_status", "automation_get_capabilities", "project_open",
                               "build_set_scenes", "player_set_settings", "future_tool"]}
        self.calls = []

    def _send(self, path, payload=None):
        if path == "/health":
            return {"ok": True, "data": self.health.copy()}
        self.calls.append(payload)
        if payload["tool"] == "automation_get_capabilities":
            return {"ok": True, "data": self.info}
        if payload["tool"] == "project_open":
            self.health["project_open_pending"] = True
            return {"ok": True, "data": {"project": "New.tcproj", "pending": True}}
        return {"ok": True, "data": {}}


class CompatibilityTests(unittest.TestCase):
    def test_catalog_intersection_and_legacy_arguments(self):
        def catalog(editor):
            return {t["name"]: t["inputSchema"] for t in editor.available_tools()}
        old = catalog(Editor(False))
        self.assertNotIn("future_tool", old)
        self.assertNotIn("asset_get_schema", old)
        self.assertNotIn("async", old["project_open"]["properties"])
        self.assertNotIn("native_resolution", old["player_set_settings"]["properties"])
        self.assertIn("entry_scene", old["build_set_scenes"]["required"])
        tagged = catalog(Editor())
        self.assertIn("async", tagged["project_open"]["properties"])
        self.assertIn("native_resolution", tagged["player_set_settings"]["properties"])
        self.assertNotIn("entry_scene", tagged["build_set_scenes"]["required"])
        limited = Editor()
        limited.info["features"] = ["project_open.async"]
        self.assertNotIn("native_resolution", catalog(limited)["player_set_settings"]["properties"])

    def test_tagged_1_0_catalog_in_every_mode(self):
        extensions = {
            "asset_get_schema", "asset_check_text", "graphics_get_capabilities",
            "navigation_find_path", "spline_sample", "terrain_sample", "runtime_get_actions",
            "runtime_get_world", "runtime_raycast_3d", "runtime_spawn_vfx",
            "runtime_set_spline_following", "spline_set_points", "component_configure",
        }
        tagged = LEGACY_V1_NAMES - extensions
        self.assertEqual(len(tagged), 72)
        for mode in ("all", "compat", "core"):
            editor = Editor()
            editor.info["tools"] = sorted(tagged)
            tools = {t["name"]: t["inputSchema"] for t in editor.available_tools(mode)}
            self.assertEqual(set(tools), tagged)
            self.assertNotIn("component", tools["component_set"]["properties"])
            self.assertTrue({"component_id", "property_id"} <= set(tools["component_set"]["required"]))

    def test_async_open_rebinds_only_after_completion(self):
        editor = Editor()
        original = editor.project
        self.assertTrue(editor.call("project_open", {"path": "New.tcproj", "async": True})["ok"])
        self.assertEqual(editor.project, original)
        self.assertTrue(editor.call("editor_get_status")["data"]["project_open_pending"])
        self.assertEqual(editor.call("scene_save")["error"]["code"], "EDITOR_BUSY")
        self.assertEqual(len(editor.calls), 1)
        editor.health.update(project_open_pending=False, project="New.tcproj")
        self.assertTrue(editor.call("editor_get_status")["ok"])
        self.assertEqual(editor.project, "New.tcproj")
        self.assertTrue(editor.call("scene_save")["ok"])
        self.assertEqual(editor.calls[-1]["project"], "New.tcproj")

    def test_project_switch_failure_and_unrelated_projects(self):
        editor = Editor()
        original = editor.project
        editor.call("project_open", {"path": "New.tcproj", "async": True})
        editor.health.update(project_open_pending=False, project_open_error="failed")
        self.assertEqual(editor.call("editor_get_status")["data"]["project_open_error"], "failed")
        self.assertEqual(editor.project, original)
        editor.health["project"] = "unrelated.tcproj"
        self.assertEqual(editor.call("scene_save")["error"]["code"], "PROJECT_MISMATCH")

    def test_invalid_managed_document_is_not_sent(self):
        editor = Editor()
        for text in ("not JSON", '{"Version": NaN}', "[]"):
            result = editor.call("asset_write_text", {"path": "Example.tcbt", "text": text})
            self.assertEqual(result["error"]["code"], "INVALID_ASSET")
        self.assertEqual(editor.calls, [])

    def test_offline_discovery(self):
        editor = Editor()
        def offline(*args):
            raise AutomationError("OUTCOME_UNKNOWN", "offline")
        editor._send = offline
        self.assertEqual({t["name"] for t in editor.available_tools()},
                         {"editor_get_status", "automation_get_capabilities"})

    def test_all_tool_envelopes(self):
        self.assertEqual(len(BY_NAME), len(TOOLS))
        for name, item in BY_NAME.items():
            props = item["inputSchema"]["properties"]
            self.assertEqual(item["annotations"]["readOnlyHint"], name in READ_ONLY)
            for key in ("request_id", "scene_version"):
                self.assertEqual(key in props, name not in READ_ONLY)

    @unittest.skipUnless(os.getenv("TOMCAT_ENGINE_ROOT"), "Set TOMCAT_ENGINE_ROOT for catalog comparison")
    def test_native_catalog(self):
        manifest = Path(os.environ["TOMCAT_ENGINE_ROOT"]) / "docs" / "AutomationTools.json"
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8")), TOOLS)

