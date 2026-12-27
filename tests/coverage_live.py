"""Exercise the installed MCP server against a disposable native Editor, including all 205 tools."""
import asyncio
import json
import os
from pathlib import Path
import shutil
import sys
import time
import wave

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from tomcat_skills.client import Client
from tomcat_skills.tools import BY_NAME
from test_live_framework import exercise

ENGINE = Path(os.environ["TOMCAT_ENGINE_ROOT"]).resolve()
sys.path.insert(0, str(ENGINE / "Tests/Automation"))
import workflow_test  # noqa: E402


class Bridge(workflow_test.Client):
    """Use the same calls as the two editor suites, over one real stdio session."""

    def __init__(self, session, loop):
        super().__init__()
        self.mcp, self.loop = session, loop
        self.passed = set()

    def call(self, operation, **kwargs):
        result = self.request(operation, kwargs)
        return result["data"]

    def request(self, name, arguments):
        # Only retry the explicit pre-dispatch busy rejection. Never replay an ambiguous write.
        deadline = time.monotonic() + 10
        while True:
            future = asyncio.run_coroutine_threadsafe(self.mcp.call_tool(name, arguments), self.loop)
            response = future.result(timeout=200)
            error = (response.structuredContent or {}).get("error", {})
            if error.get("code") != "EDITOR_BUSY" or time.monotonic() >= deadline:
                break
            time.sleep(.2)
        if response.isError or not response.structuredContent or not response.structuredContent["ok"]:
            raise AssertionError((name, str(response.content)[:800]))
        if name not in self.passed:
            self.passed.add(name)
            print("PASS", len(self.passed), name, flush=True)
        if name in ("project_open", "project_create"):
            self.project = response.structuredContent["data"]["project"]
        return response.structuredContent


class Framework:
    def __init__(self, bridge):
        self.bridge = bridge

    def call(self, name, arguments=None):
        return self.bridge.request(name, arguments or {})

    def available_tools(self, mode):
        return Client(project=self.bridge.project).available_tools(mode=mode)


def wait_for(read, ready, timeout=90):
    deadline = time.monotonic() + timeout
    while True:
        value = read()
        if ready(value):
            return value
        if time.monotonic() >= deadline:
            raise TimeoutError(value)
        time.sleep(.1)


def runtime(c):
    call = c.call
    call("project_create", name="Physics", path="Physics/Project.tcproj", template="3D")
    assets = Path(c.project).parent / "Assets"
    call("scene_new")
    path = call("entity_create", name="Rail")["id"]
    call("component_add", entity_id=path, component="TomCat.SplinePath")
    call("spline_set_points", entity_id=path, points=[[0, 0, 0], [5, 0, 0]])
    follower = call("entity_create", name="Follower")["id"]
    call("component_configure", entity_id=follower, component="TomCat.SplineFollower",
         add_if_missing=True, values={"SplineEntity": path})
    floor = call("entity_create", name="Floor")["id"]
    call("physics3d_configure_body", entity_id=floor, body_type="static", collider="box", size=[10, 1, 10])
    call("physics3d_set_settings", gravity=[0, -9.8, 0])
    call("physics3d_get_settings")
    camera = call("entity_create", name="Camera")["id"]
    call("component_add", entity_id=camera, component="TomCat.Camera")
    call("vfx_graph_edit", path="Burst.tcvfx", count=8)
    vfx = call("asset_import", path="Burst.tcvfx")["handle"]
    call("scene_save_as", path="Queries.tomcat")
    scene = call("asset_import", path="Queries.tomcat")["handle"]
    call("build_set_scenes", scenes=[{"handle": scene, "enabled": True}])
    wait_for(lambda: call("script_get_status"), lambda s: s["current"] and not s["building"])
    call("runtime_start", width=320, height=180)
    call("runtime_step", frames=2)
    call("runtime_spawn_vfx", handle=vfx, position=[0, 1, 0])
    call("runtime_set_spline_following", entity_id=follower, enabled=True)
    ray = dict(origin=[0, 5, 0], direction=[0, -1, 0], distance=10)
    assert call("runtime_raycast_3d", **ray)["hit"]
    assert call("physics3d_raycast", **ray)["entity_id"] == floor
    assert call("physics3d_sweep", shape="sphere", radius=.3, **ray)["hit"]
    assert floor in call("physics3d_overlap", shape="sphere", center=[0, 0, 0], radius=2)["entities"]
    call("physics3d_debug_info")
    call("editor_stop")
    assert (assets / "Queries.tomcat").is_file()
    call("editor_play")
    call("editor_pause")
    assert call("editor_step")["advanced_seconds"] > 0
    call("editor_stop")


def domains(c):
    call = c.call
    assets = Path(c.project).parent / "Assets"
    ids = {e["name"]: e["id"] for e in call("scene_get_tree", limit=500)["entities"]}
    hero, terrain, forest = ids["RPG_Hero"], ids["WorldTerrain"], ids["Forest"]
    call("operation_validate", tool="entity_create", arguments={"name": "Checked"})
    tx = call("transaction_begin", label="Commit test")
    temp = call("entity_create", name="Committed")["id"]
    call("transaction_commit", transaction_id=tx["transaction_id"])
    assert call("entity_get", entity_id=temp)["name"] == "Committed"
    call("editor_select_entities", entity_id=hero)
    call("editor_set_gizmo", mode="translate", space="world")
    call("editor_set_visibility", entity_id=hero, action="hide")
    call("editor_set_visibility", entity_id=hero, action="show")
    call("editor_align_entities", action="drop_to_ground", entity_id=hero)
    call("viewport_pick_entity", x=160, y=90, width=320, height=180)
    visible = call("editor_get_panels")["Foliage"]
    call("editor_set_panel", panel="Foliage", visible=not visible)
    assert call("editor_get_panels")["Foliage"] != visible
    call("editor_set_panel", panel="Foliage", visible=visible)
    for name in ("project_validate", "scene_validate", "asset_find_missing", "script_get_diagnostics",
                 "physics_validate", "navigation_validate", "rendering_validate", "performance_analyze",
                 "console_get_entries", "job_list", "navigation_get_info", "ai_debug_inspect",
                 "rendering_get_settings", "data_asset_list_types"):
        call(name)
    assert call("terrain_set_holes", entity_id=terrain, cells=[{"x": 3, "z": 4}])["hole_cells"] > 0
    assert call("terrain_manage_chunks", entity_id=terrain, action="add", chunk_x=1, chunk_z=0)["chunks"] == 2
    call("terrain_configure_layers", entity_id=terrain, action="add", name="Moss")
    assert any(layer["name"] == "Moss" for layer in call("terrain_configure_layers", entity_id=terrain, action="list")["layers"])
    call("world_partition_set_cell", path="World.tcworld", x=0, z=0, scene_path="OpenWorldRPG.tomcat")
    assert any(cell["scene_path"] == "OpenWorldRPG.tomcat" for cell in call("world_partition_get_info", path="World.tcworld")["cells"])
    call("foliage_get_info", entity_id=forest)
    call("foliage_erase", entity_id=forest, from_xz=[30, 30], to_xz=[90, 90], radius=10)
    text = call("asset_get_schema", extension=".tcpcg")["formats"][0]["template"]
    call("asset_write_text", path="Spawn.tcpcg", text=text)
    call("pcg_bake", path="Spawn.tcpcg", max_instances=4)
    call("ai_blackboard_configure", path="Guard.tcbt", values={"AlertRadius": 24})
    call("navigation_configure_agent", path="Zone.tcnav", portals=[])
    assert json.loads(call("asset_read_text", path="Zone.tcnav")["text"]) == {"Version": 1, "Portals": []}
    call("input_asset_get", path="Controls.tcinput")
    player = call("input_player_assign", path="Controls.tcinput", player_slot=1)
    assert any(x["name"] == "TomCat.PlayerInput" for x in call("entity_get", entity_id=player["entity_id"])["components"])
    call("physics3d_configure_joint", entity_id=hero, joint_component="TomCat.FixedJoint3D",
         connected_entity_id=ids["NavFloor"])
    call("timeline_bind_entity", entity_id=hero, timeline_handle=call("asset_import", path="Intro.tctimeline")["handle"])
    call("timeline_control", entity_id=hero, action="seek", time_seconds=.5)
    call("particle_system_configure", entity_id=temp, dimension="3D", values={"Loop": False})
    call("vfx_graph_get", path="Sparks.tcvfx")
    call("shader_graph_edit", path="HeroMat.tcshadergraph", add_node={"kind": "ConstantFloat", "name": "Probe"})
    call("shader_graph_get", path="HeroMat.tcshadergraph")
    call("ui_configure_layout", entity_id=ids["HUD"], values={"Spacing": 5})
    call("ui_configure_theme", entity_id=ids["HUD"], component="TomCat.UILocalization", values={"Locale": "zh-CN"})
    call("data_asset_get_references", path="Sword.tcdata")
    with wave.open(str(assets / "Silence.wav"), "wb") as wav:
        wav.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(44100))
    clip = call("asset_import", path="Silence.wav")["handle"]
    call("audio_sound_graph_create", path="Walk.tcsound", clip_handle=clip)
    graph = call("audio_sound_graph_edit", path="Walk.tcsound", event_name="Step", max_polyphony=3,
                 add_node={"id": "11", "kind": "Clip", "clip_handle": clip},
                 add_edge={"from_node": "11", "from_port": "Clip", "to_node": "9", "to_port": "Clip", "kind": "ClipRef"})
    assert graph["node_count"] == 11 and graph["edge_count"] == 13
    voice = call("audio_preview_play", clip_handle=clip, volume=0, loop=True)
    call("audio_preview_stop", voice_id=voice["voice_id"])
    call("asset_find_references", handle=clip)
    shutil.copyfile(ENGINE / "Tests/Renderer3DRegression/fixtures/Armature.fbx", assets / "Rig.fbx")
    imported = call("asset_import", path="Rig.fbx")
    rig = imported["handle"]
    imported = call("asset_validate", handle=rig)
    clips = [item["handle"] for item in imported["sub_assets"] if item["type"] == "SkeletalClip"]
    assert clips, imported
    motion = clips[0]
    assert call("avatar_guess", skeleton_handle=rig)["bone_count"] > 0
    validation = call("avatar_validate", skeleton_handle=rig, mapping_text="schema: 1\nmappings: []")
    assert validation["valid"] or validation["errors"]
    call("animator_3d_configure", entity_id=hero, speed=1.25)
    call("avatar_set_ik_goal", entity_id=hero, bone="Hips", weight=.25)
    assert call("animator_3d_control", entity_id=hero, action="pause")["playing"] is False
    call("montage_create", path="Move.tcmontage", segments=[{"clip_handle": motion}], sections=[{"name": "Intro"}])
    call("montage_edit", path="Move.tcmontage", blend_in_ticks=1)
    assert call("asset_list")["total"] > 0
    shutil.copyfile(assets / "Silence.wav", assets / "Discard.wav")
    call("asset_delete", handle=call("asset_import", path="Discard.wav")["handle"])
    assert not (assets / "Discard.wav").exists()
    call("scene_save")


def lighting(call, receiver):
    job = call("rendering_bake_lightmap", resolution=64, bounces=0, samples=1, use_gpu=False)["job_id"]
    wait_for(lambda: call("job_get_progress", job_id=job), lambda s: s["status"] in ("failed", "completed"))
    report = call("job_get_result", job_id=job)
    print("LIGHTMAP", report, flush=True)
    assert report["status"] == "completed" and report["result"]["atlas_resolution"] == 64
    assert report["result"]["applied"] > 0 and report["result"]["pages"] > 0
    call("job_get_logs", job_id=job)
    call("component_configure", entity_id=receiver, component="TomCat.Transform", values={"Scale": [35, 35, 35]})
    job = call("rendering_bake_lightmap", resolution=512, bounces=2, samples=128, use_gpu=False)["job_id"]
    call("job_cancel", job_id=job)
    assert call("job_get_status", job_id=job)["status"] == "cancelled"


def run(c, workspace):
    call = c.call
    status = call("editor_get_status")
    assert Path(status["project"]).resolve() == workspace / "Project.tcproj"
    info = call("engine_get_info")
    assert info["registered_tools"] == len(BY_NAME) == 205
    assert info["product_version"] == "1.1.0" and info["workflow_version"] == 2
    wait_for(lambda: call("script_get_status"), lambda s: not s["building"])
    exercise(Framework(c))
    domains(c)
    receiver = call("entity_create", name="Receiver")["id"]
    call("component_configure", entity_id=receiver, component="TomCat.MeshRenderer", add_if_missing=True,
         values={"Primitive": 1, "ReceiveLightmap": True, "ContributeGI": True})
    lighting(call, receiver)
    call("scene_save")
    # Load the engine's own SDK fixture in the initial, disposable project.
    module = workspace / "Modules/TestWeather"
    module.mkdir(parents=True)
    shutil.copyfile(ENGINE / "build/windows/bin/Release/TestModule/TestModule.dll", module / "TestModule.dll")
    (module / "module.tomcat").write_text(
        "ModuleVersion: 1\nName: TestWeather\nDisplayName: Test Weather\nVersion: 1.0.0\n"
        f"EngineBuildID: {info['engine_build']}\nLibrary: TestModule.dll\n", encoding="utf-8")
    wait_for(lambda: call("script_get_status"), lambda s: not s["building"])
    call("project_open", path="Project.tcproj")
    wait_for(lambda: call("script_get_status"), lambda s: not s["building"])
    assert any(m["name"] == "TestWeather" for m in call("module_list")["loaded"])
    call("module_invoke", module="TestWeather", command="TestModule: Ping")
    workflow_test.main(c)
    runtime(c)


async def main():
    workspace = Path(os.environ["TOMCAT_AUTOMATION_WORKSPACE"]).resolve()
    if not workspace.name.startswith("TomCat-Automation-") or workspace / "Project.tcproj" != Path(os.environ["TOMCAT_PROJECT"]).resolve():
        raise RuntimeError("Run only through Run-AutomationRegression.ps1")
    wait_for(lambda: Client(timeout=2).call("editor_get_status"), lambda result: result["ok"])
    params = StdioServerParameters(command=sys.executable, args=["-m", "tomcat_skills.server", "--tool-mode", "all"],
                                   env=dict(os.environ))
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        tools = (await session.list_tools()).tools
        assert {t.name for t in tools} == set(BY_NAME)
        client = Bridge(session, asyncio.get_running_loop())
        try:
            await asyncio.to_thread(run, client, workspace)
        finally:
            missing = sorted(set(BY_NAME) - client.passed)
            report = {"passed": sorted(client.passed), "missing": missing}
            (workspace / "coverage.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print("MCP coverage", len(client.passed), "/", len(BY_NAME), "missing", missing, flush=True)
        assert not missing, missing


if __name__ == "__main__":
    asyncio.run(main())
