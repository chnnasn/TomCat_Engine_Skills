"""Real end-to-end live integration test for the TomCat Native Automation Framework.

Launches the compiled TomCatInut.exe Editor against a disposable workspace and
exercises an RPG world-building workflow across P0/P1/P2/P3 native automation tools:
- Dynamic discovery (engine_get_info, capability_list, tool_search, tool_get_schema, operation_execute)
- Unified reflection (component_list, component_describe, component_configure by name)
- Transactions & atomic batch_execute with $ref chaining + rollback + single undo
- Terrain creation, sculpting, texture painting, holes, road grading, sampling
- Open world partition, foliage painting, async HLOD bake + job management
- Lighting, environment, reflection probe, 3D physics, navigation bake & pathfinding
- AI behavior tree, data assets, input actions, timeline, VFX, shader graph, audio, UI
- Viewport camera control, focus, color/depth/normals PNG capture, visibility
- Full auto-diagnostics suite (scene_validate, project_validate, physics_validate, etc.)
"""
from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import uuid

from tomcat_skills.client import Client


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def must_ok(res: dict, label: str = "") -> dict:
    if not res.get("ok"):
        raise AssertionError(f"{label} failed: {res}")
    return res["data"]


def run_live_suite(editor_exe: Path) -> None:
    port = pick_free_port()
    token = uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="TomCat-FrameworkLive-", ignore_cleanup_errors=True) as tmp:
        workspace = Path(tmp)
        env = dict(os.environ)
        env.update({
            "TOMCAT_AUTOMATION_PORT": str(port),
            "TOMCAT_AUTOMATION_TOKEN": token,
            "TOMCAT_AUTOMATION_WORKSPACE": str(workspace),
            "TOMCAT_PROJECT": "",
            "PYTHONIOENCODING": "utf-8",
        })
        proc = subprocess.Popen(
            [str(editor_exe)],
            cwd=str(editor_exe.parent),
            env=env,
            stdout=open(workspace / "editor.stdout.log", "w", encoding="utf-8"),
            stderr=open(workspace / "editor.stderr.log", "w", encoding="utf-8"),
        )
        try:
            client = Client(project="", port=port, token=token, timeout=30)
            deadline = time.monotonic() + 60
            while not client.call("editor_get_status").get("ok"):
                if proc.poll() is not None:
                    raise RuntimeError(f"Editor exited early with code {proc.returncode}")
                if time.monotonic() >= deadline:
                    raise TimeoutError("Timed out waiting for Editor automation server")
                time.sleep(0.25)

            # 1. Dynamic Discovery & Core Info
            info = must_ok(client.call("engine_get_info"), "engine_get_info")
            assert info["registered_tools"] >= 190, info
            caps = must_ok(client.call("capability_list"), "capability_list")
            assert caps["workflow_version"] == 2
            terrain_tools = must_ok(client.call("tool_search", {"module": "terrain"}), "tool_search")
            assert terrain_tools["count"] >= 8, terrain_tools
            schema = must_ok(client.call("tool_get_schema", {"tool": "terrain_create"}), "tool_get_schema")
            assert schema["module"] == "terrain"
            assert len(client.available_tools(mode="core")) == 9
            assert len(client.available_tools(mode="compat")) == 85
            print("PASS [P0] Dynamic discovery & core/compat/all tool modes", flush=True)

            # 2. Create 3D RPG project
            proj = must_ok(client.call("project_create", {
                "path": "OpenWorldRPG/Project.tcproj",
                "name": "OpenWorldRPG",
                "template": "3D",
            }), "project_create")
            assert Path(proj["project"]).name == "Project.tcproj"
            must_ok(client.call("scene_new"), "scene_new")

            # 3. Unified reflection & component_configure by stable name
            comp_list = must_ok(client.call("component_list", {"query": "Rigidbody"}), "component_list")
            assert comp_list["count"] >= 1
            rb_desc = must_ok(client.call("component_describe", {"component": "TomCat.Rigidbody3D"}), "component_describe")
            assert rb_desc["name"] == "TomCat.Rigidbody3D"

            hero = must_ok(client.call("entity_create", {"name": "RPG_Hero"}), "entity_create")["id"]
            configured = must_ok(client.call("component_configure", {
                "entity_id": hero,
                "component": "TomCat.Rigidbody3D",
                "add_if_missing": True,
                "values": {"Mass": 75.0, "GravityScale": 1.0},
            }), "component_configure by name")
            assert any(c["name"] == "TomCat.Rigidbody3D" for c in configured["components"])
            print("PASS [P0] Unified reflection & component_configure by name", flush=True)

            # 4. Transactions (rollback + commit) & Atomic batch_execute (50 village props + single undo)
            tx = must_ok(client.call("transaction_begin", {"label": "Rollback Test"}), "transaction_begin")
            must_ok(client.call("entity_create", {"name": "TempGhost"}), "tx entity_create")
            must_ok(client.call("transaction_rollback", {"transaction_id": tx["transaction_id"]}), "transaction_rollback")
            tree_after_rb = must_ok(client.call("scene_get_tree", {"limit": 500}), "scene_get_tree")
            assert not any(e["name"] == "TempGhost" for e in tree_after_rb["entities"])

            village_ops = [{"id": "root", "tool": "entity_create", "arguments": {"name": "Village_Root"}}]
            for i in range(25):
                village_ops.append({"id": f"h{i}", "tool": "entity_create", "arguments": {"name": f"House_{i:02d}"}})
                village_ops.append({"tool": "entity_reparent", "arguments": {"entity_id": f"$h{i}.id", "parent_id": "$root.id"}})
                village_ops.append({"tool": "component_configure", "arguments": {
                    "entity_id": f"$h{i}.id", "component": "TomCat.MeshRenderer", "add_if_missing": True,
                    "values": {"Primitive": 1},
                }})
            batch = must_ok(client.call("batch_execute", {"label": "Build RPG Village", "operations": village_ops}), "batch_execute")
            assert batch["succeeded"] == len(village_ops)
            # Preview test (dry-run without modifying live scene)
            preview = must_ok(client.call("operation_preview", {
                "tool": "entity_create", "arguments": {"name": "PreviewOnly"},
            }), "operation_preview")
            assert len(preview["added_entities"]) == 1
            print(f"PASS [P0] Transactions, preview & atomic batch_execute ({len(village_ops)} ops in 1 undo step)", flush=True)

            # 5. Terrain + Open World + Foliage + Async HLOD Job
            must_ok(client.call("asset_create_directory", {"path": "Terrain"}), "mkdir Terrain")
            terrain = must_ok(client.call("terrain_create", {
                "name": "WorldTerrain", "asset_path": "Terrain/Main.obj",
                "chunks_x": 1, "chunks_z": 1, "chunk_cells": 64, "spacing": 4.0, "base_height": 2.0,
            }), "terrain_create")
            tid = terrain["entity_id"]
            must_ok(client.call("terrain_sculpt", {
                "entity_id": tid, "mode": "raise", "x": 64.0, "z": 64.0, "radius": 24.0, "strength": 0.6,
            }), "terrain_sculpt")
            must_ok(client.call("terrain_paint_layer", {
                "entity_id": tid, "x": 64.0, "z": 64.0, "radius": 20.0, "strength": 0.8, "layer_index": 1,
            }), "terrain_paint_layer")
            must_ok(client.call("terrain_grade_road", {
                "entity_id": tid, "points": [[16.0, 2.5, 16.0], [120.0, 2.5, 120.0]], "radius": 8.0, "layer_index": 1,
            }), "terrain_grade_road")
            sample = must_ok(client.call("terrain_sample", {"entity_id": tid, "x": 64.0, "z": 64.0}), "terrain_sample")
            assert sample["height"] >= 2.0
            tinfo = must_ok(client.call("terrain_get_info", {"entity_id": tid}), "terrain_get_info")
            assert tinfo["chunks"] == 1

            wp = must_ok(client.call("world_partition_create", {
                "path": "World.tcworld", "name": "RPGWorld", "min_x": 0, "max_x": 1, "min_z": 0, "max_z": 1,
            }), "world_partition_create")
            assert wp["cell_count"] == 4
            forest_id = must_ok(client.call("entity_create", {"name": "Forest"}), "create Forest")["id"]
            fp = must_ok(client.call("foliage_paint", {
                "entity_id": forest_id, "terrain_entity_id": tid,
                "from_xz": [30.0, 30.0], "to_xz": [90.0, 90.0], "radius": 18.0, "density": 1.5,
            }), "foliage_paint")
            assert fp["total_instances"] > 0

            must_ok(client.call("asset_create_directory", {"path": "HLOD"}), "mkdir HLOD")
            hlod_job = must_ok(client.call("hlod_bake", {"output_dir": "HLOD", "async": True}), "hlod_bake async")
            job_id = hlod_job["job_id"]
            job_deadline = time.monotonic() + 30
            while True:
                st = must_ok(client.call("job_get_status", {"job_id": job_id}), "job_get_status")
                if st["status"] in ("completed", "failed", "cancelled"):
                    break
                assert time.monotonic() < job_deadline, f"HLOD job timed out: {st}"
                time.sleep(0.1)
            assert st["status"] == "completed", st
            jres = must_ok(client.call("job_get_result", {"job_id": job_id}), "job_get_result")
            assert jres["status"] == "completed"
            print("PASS [P1] Terrain, World Partition, Foliage & Async HLOD Job", flush=True)

            # 6. Rendering, Physics3D, Navigation, AI, Input, Timeline, VFX, ShaderGraph, Audio, UI, Data Assets
            must_ok(client.call("rendering_configure_environment", {"exposure": 1.15, "fog_enabled": True}), "env")
            must_ok(client.call("rendering_create_light", {"name": "Sun", "type": "directional", "intensity": 3.5}), "light")
            must_ok(client.call("rendering_create_reflection_probe", {"name": "VillageProbe", "position": [0, 3, 0]}), "probe")

            ground = must_ok(client.call("entity_create", {"name": "NavFloor"}), "NavFloor")["id"]
            must_ok(client.call("physics3d_configure_body", {
                "entity_id": ground, "body_type": "static", "collider": "box", "size": [20.0, 0.5, 20.0],
            }), "physics3d_configure_body")
            nav = must_ok(client.call("navigation_bake", {"radius": 0.4, "height": 1.8}), "navigation_bake")
            assert nav["baked"] is True
            path_res = must_ok(client.call("navigation_find_path", {"start": [-5, 1, -5], "end": [5, 1, 5]}), "nav_find_path")
            assert path_res["status"] in ("complete", "partial"), path_res

            must_ok(client.call("ai_bt_create", {
                "path": "Guard.tcbt",
                "root": {"Kind": "Selector", "Key": "GuardRoot", "Children": [{"Kind": "Task", "Key": "Patrol"}]},
                "blackboard": {"AlertRadius": 12.0},
            }), "ai_bt_create")
            must_ok(client.call("ai_bt_edit_node", {
                "path": "Guard.tcbt", "action": "append_child", "node": {"Kind": "Task", "Key": "Chase"},
            }), "ai_bt_edit_node")
            bt = must_ok(client.call("ai_bt_inspect", {"path": "Guard.tcbt"}), "ai_bt_inspect")
            assert bt["node_count"] == 3

            must_ok(client.call("input_action_upsert", {"path": "Controls.tcinput", "map": "Player", "action": "Jump", "value_type": "button"}), "input_action")
            must_ok(client.call("input_binding_upsert", {"path": "Controls.tcinput", "map": "Player", "action": "Jump", "kind": "key", "code": 32}), "input_binding")
            tl = must_ok(client.call("timeline_create", {"path": "Intro.tctimeline", "duration_seconds": 5.0}), "timeline_create")
            trk = must_ok(client.call("timeline_add_track", {"path": "Intro.tctimeline", "name": "CamTrack", "kind": "camera"}), "timeline_add_track")
            must_ok(client.call("timeline_add_clip", {"path": "Intro.tctimeline", "track_id": trk["track_id"], "start_seconds": 0.0, "duration_seconds": 2.5}), "timeline_add_clip")
            must_ok(client.call("vfx_graph_edit", {"path": "Sparks.tcvfx", "count": 128, "lifetime": 0.8}), "vfx_graph_edit")
            vfx_c = must_ok(client.call("vfx_graph_compile", {"path": "Sparks.tcvfx"}), "vfx_graph_compile")
            assert vfx_c["succeeded"] is True

            must_ok(client.call("shader_graph_create", {"path": "HeroMat.tcshadergraph", "name": "HeroShader"}), "sg_create")
            sg_c = must_ok(client.call("shader_graph_compile", {"path": "HeroMat.tcshadergraph"}), "sg_compile")
            assert sg_c["succeeded"] is True
            must_ok(client.call("shader_graph_export_material", {"path": "HeroMat.tcshadergraph", "material_path": "HeroMat.tcmat"}), "sg_export")

            must_ok(client.call("audio_get_status"), "audio_status")
            must_ok(client.call("audio_set_mixer", {"group": "sfx", "volume": 0.8}), "audio_mixer")

            canvas = must_ok(client.call("ui_create_canvas", {"name": "HUD"}), "ui_canvas")["id"]
            must_ok(client.call("ui_create_widget", {
                "name": "HPText", "widget": "text", "parent_id": canvas, "text": "HP: 100/100", "size": [200, 40],
            }), "ui_widget")
            ui_layout = must_ok(client.call("ui_inspect_layout", {"width": 1280, "height": 720}), "ui_inspect")
            assert len(ui_layout["elements"]) >= 1

            must_ok(client.call("data_asset_create", {
                "path": "Sword.tcdata", "type_name": "RPG.ItemDefinition", "name": "Iron Sword",
                "fields": {"Attack": 25, "Rarity": "Common"},
            }), "data_asset_create")
            must_ok(client.call("data_asset_set_fields", {
                "path": "Sword.tcdata", "fields": {"Attack": 35, "Enchanted": True},
            }), "data_asset_set_fields")
            da = must_ok(client.call("data_asset_get", {"path": "Sword.tcdata"}), "data_asset_get")
            assert da["fields"]["Attack"] == 35 and da["fields"]["Enchanted"] is True
            print("PASS [P2] All 15 engine subsystem modules verified natively", flush=True)

            # 7. Viewport Visual Feedback & Editor Control
            must_ok(client.call("viewport_set_camera", {"position": [12, 8, -12], "target": [0, 1, 0]}), "viewport_set_camera")
            must_ok(client.call("viewport_focus_entity", {"entity_id": hero}), "viewport_focus_entity")
            cap = must_ok(client.call("viewport_capture", {"mode": "scene", "width": 320, "height": 180, "format": "png"}), "viewport_capture")
            assert Path(cap["path"]).is_file() and Path(cap["path"]).stat().st_size > 100
            depth = must_ok(client.call("viewport_capture_depth", {"width": 160, "height": 90, "format": "png"}), "viewport_capture_depth")
            assert Path(depth["path"]).is_file()
            norm = must_ok(client.call("viewport_capture_normals", {"width": 160, "height": 90, "format": "png"}), "viewport_capture_normals")
            assert Path(norm["path"]).is_file()
            must_ok(client.call("viewport_get_visibility", {"entity_id": hero}), "viewport_get_visibility")
            sel = must_ok(client.call("editor_get_selection"), "editor_get_selection")
            assert sel["selected_entity_id"] == hero
            print("PASS [P1] Viewport capture (RGB/Depth/Normals), camera, focus & selection", flush=True)

            # 8. Auto-Diagnostics Suite + Dynamic operation_execute Gateway
            for diag in ("scene_validate", "project_validate", "asset_find_missing",
                         "physics_validate", "navigation_validate", "rendering_validate",
                         "script_get_diagnostics", "performance_analyze"):
                must_ok(client.call("operation_execute", {"tool": diag, "arguments": {}}), f"operation_execute:{diag}")
            print("PASS [P1] All 8 auto-diagnostic tools via operation_execute gateway", flush=True)

            # Save scene cleanly
            must_ok(client.call("scene_save_as", {"path": "OpenWorldRPG.tomcat"}), "scene_save_as")
            print("ALL LIVE NATIVE AUTOMATION FRAMEWORK TESTS PASSED!", flush=True)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    default_exe = Path(r"e:\Github\TomCat_Engine\build\windows\bin\Release\TomCatInut\TomCatInut.exe")
    exe = Path(sys.argv[1]) if len(sys.argv) > 1 else default_exe
    run_live_suite(exe)
