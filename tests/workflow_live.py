"""Full MCP workflow. Run via scripts/Run-AutomationRegression.ps1 -Scenario tests/workflow_live.py."""
import asyncio
import os
from pathlib import Path
import subprocess
import sys
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from tomcat_skills.client import Client


PROBE = """using TomCat;
public sealed class MoveProbe : MonoBehaviour
{
    private void FixedUpdate()
    {
        if (!Input.IsKeyHeld(KeyCode.D)) return;
        Vector3 p = Transform.Position;
        p.X += 1;
        Transform.Position = p;
    }
}
"""


async def exercise(session, workspace):
    async def call(tool, **args):
        result = await session.call_tool(tool, args)
        if result.isError:
            raise AssertionError((tool, result.content))
        return result.structuredContent["data"]

    async def wait_for(tool, ready):
        deadline = time.monotonic() + 120
        while True:
            status = await call(tool)
            if ready(status):
                return status
            if time.monotonic() >= deadline or status.get("state") == "failed":
                raise AssertionError((tool, status, await call("console_get_entries")))
            await asyncio.sleep(.2)

    await session.initialize()
    names = {item.name for item in (await session.list_tools()).tools}
    assert "component_configure" in names
    await wait_for("script_get_status", lambda s: not s["building"])
    project = await call("project_create", name="McpProbe", path="Probe/Project.tcproj", template="2D")
    assert Path(project["project"]).resolve() == workspace / "Probe" / "Project.tcproj"
    schema = {item["name"]: item for item in (await call("component_get_schema"))["components"]}
    actor = (await call("entity_create", name="MCP actor"))["id"]
    await call("component_configure", entity_id=actor, component_id=schema["TomCat.SpriteRenderer"]["id"],
               add_if_missing=True, values={"Color": [.2, .4, 1, 1]})
    script = await call("asset_write_text", path="MoveProbe.cs", text=PROBE)
    await wait_for("script_get_status", lambda s: not s["building"])
    await call("script_compile")
    await wait_for("script_get_status", lambda s: s["current"] and not s["building"])
    await call("script_attach", entity_id=actor, handle=script["handle"])
    await call("scene_save_as", path="Start.tomcat")
    scene = (await call("asset_import", path="Start.tomcat"))["handle"]
    settings = await call("build_set_scenes", scenes=[{"handle": scene, "enabled": True}])
    assert settings["entry_scene"] == scene
    print("PASS MCP project, component, C# and build settings", flush=True)
    transform = schema["TomCat.Transform"]
    pos = next(field["id"] for field in transform["properties"] if field["name"] == "Translation")
    await call("runtime_start", width=640, height=360)
    try:
        await call("runtime_step", frames=3, events=[{"type": "key", "code": 68, "action": "press"}])
        await call("runtime_assert", entity_id=actor, component_id=transform["id"], property_id=pos,
                   value=[3, 0, 0], tolerance=.0001)
    finally:
        await call("editor_stop")
    await call("runtime_assert", entity_id=actor, component_id=transform["id"], property_id=pos,
               value=[0, 0, 0], tolerance=.0001)
    output = Path((await call("build_player", development=False))["output_directory"]).resolve()
    if not output.is_relative_to(workspace / "Probe" / "Build"):
        raise RuntimeError("Unexpected build output directory")
    package, = output.glob("*_Data/Game.tcpak")
    subprocess.run([str(package.parent / "TomCatPlayer.exe"), "--validate-package", str(package)],
                   cwd=package.parent, check=True, timeout=120)
    print("PASS MCP fixed steps, stop restoration, Player build and package validation", flush=True)
    await call("project_open", path="Project.tcproj", **{"async": True})
    status = await wait_for("editor_get_status", lambda s: not s["project_open_pending"])
    assert not status["project_open_error"] and Path(status["project"]).resolve() == workspace / "Project.tcproj"
    print("PASS MCP async project switch", flush=True)


async def main():
    workspace = Path(os.environ["TOMCAT_AUTOMATION_WORKSPACE"]).resolve()
    if not workspace.name.startswith("TomCat-Automation-") or workspace / "Project.tcproj" != Path(os.environ["TOMCAT_PROJECT"]).resolve():
        raise RuntimeError("Expected the launcher's disposable workspace")
    client = Client(timeout=2)
    deadline = time.monotonic() + 60
    while not client.call("editor_get_status")["ok"]:
        if time.monotonic() >= deadline:
            raise TimeoutError("Editor startup")
        await asyncio.sleep(.25)
    params = StdioServerParameters(command=sys.executable, args=["-m", "tomcat_skills.server"], env=dict(os.environ))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await exercise(session, workspace)


if __name__ == "__main__":
    asyncio.run(main())
