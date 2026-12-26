---
name: tomcat-editor
description: Drive the TomCat desktop Editor through its local automation API or MCP tools to inspect scenes, create entities, edit registered components, control Play, and read diagnostics. Use when asked to operate a running TomCat project; conceptual engine questions do not require a connection.
---

# TomCat Editor automation

Use the connected TomCat MCP tools if available. Otherwise use `tomcat-skills`
on PATH, or `scripts/tomcat.py` with a Python environment containing the installed
`tomcat-engine-skills` package. Do not assume a checkout location, adjacent engine
repository, specific drive, or virtual environment name.

Connections use `~/.tomcat/automation.json` with `project`, `port`, and `token`.
Choose another file using `--config` (CLI/MCP startup) or
`TOMCAT_AUTOMATION_CONFIG`. Explicit Client parameters / CLI `--project` override
environment variables, which override file fields. Existing `TOMCAT_PROJECT`,
`TOMCAT_AUTOMATION_PORT`, and `TOMCAT_AUTOMATION_TOKEN` remain supported; the port
defaults to 8091. Relative project paths in files resolve beside the config file.
Keep connection settings outside the Skill; never echo tokens or commit them.
The Editor must separately enable its Automation API with matching port/token.
A config file does not start or discover an Editor. Missing configuration calls
for selecting the intended project/connection, not scanning for an arbitrary one.
Restart MCP after changing connection settings; verify project and session again.

## Engine compatibility and feature routing

The original v1.0.0 tag provides 72 tools. Legacy v1 extended builds expose 85 tools.
The Native Automation Framework (workflow v2) provides **205 native tools** across all
15 engine subsystems plus dynamic discovery, unified reflection, transactions, async jobs,
viewport visual feedback, and auto-diagnostics:
- **Dynamic discovery**: `engine_get_info`, `capability_list`, `tool_search`, `tool_get_schema`, `operation_execute`, `operation_validate`, `operation_preview`.
- **Unified component reflection**: `component_list`, `component_describe`, and stable component-name support (`component: "TomCat.Rigidbody3D"`) on `component_configure`, `component_add`, `component_remove`, `component_set`.
- **Transactions & atomic batch**: `transaction_begin`, `transaction_commit`, `transaction_rollback`, `batch_execute` (supports `$step_id.id` and `$prev.id` references with one undo entry).
- **Async jobs**: `job_list`, `job_get_status`, `job_get_progress`, `job_get_result`, `job_cancel`, `job_get_logs`.
- **Viewport & visual feedback**: `viewport_capture`, `viewport_capture_depth`, `viewport_capture_normals`, `viewport_focus_entity`, `viewport_set_camera`, `viewport_pick_entity`, `viewport_get_visibility`, plus `editor_select_entities`, `editor_get_selection`, `editor_set_visibility`, `editor_set_gizmo`, `editor_align_entities`, `editor_get_panels`, `editor_set_panel`.
- **Auto-diagnostics**: `project_validate`, `scene_validate`, `asset_find_missing`, `asset_find_references`, `script_get_diagnostics`, `physics_validate`, `navigation_validate`, `rendering_validate`, `performance_analyze`.
Check project_open_pending and project_open_error after asynchronous project_open.
Read component_get_schema for asset_types and writable properties. When available,
component_configure applies stable property names in one undoable edit.
Installing this client does not update or launch the Editor.
Query `automation_get_capabilities` before workflow calls; source/CLI work remains
available when a service is absent. Local `list` only lists client schemas, not live engine capabilities.
The browser's `tomcat.web.v1` RPC is a separate protocol, not this HTTP backend.
Do not translate browser transactions into desktop MCP calls without an adapter.

For feature work, load the relevant module if installed; each module also works
independently for its documented UI/source workflow:

| Skill | Task |
| --- | --- |
| tomcat-prefab | Linked instances, overrides, nesting and variants |
| tomcat-runtime-ui | Canvas controls, themes and localization |
| tomcat-scene-streaming | C# async/additive loading and persistent roots |
| tomcat-profiler | CPU/GPU/memory interpretation and C# debugging |
| tomcat-assets | Asset Inspector, import settings and Sprite Atlas |
| tomcat-animation | Sprite clips and Animator controllers |
| tomcat-tilemap | Grid, Tile Palette and tile authoring |
| tomcat-scripting | C# dependencies, compilation and stopped-state reload |
| tomcat-build | Cook, Windows Player publishing and format compatibility |
| tomcat-save | Runtime save slots, backup recovery and game data versions |
| tomcat-modules | Native SDK, module ABI and DLL publishing |
| tomcat-testing | Deterministic Play regressions |
| tomcat-animation-3d | 骨骼动画与蒙太奇 |
| tomcat-timeline | 时间轴和过场 |
| tomcat-terrain | 地形与碰撞 |
| tomcat-open-world | 开放世界与植被 |
| tomcat-navigation | 导航和跨区路径 |
| tomcat-ai | 行为树与决策 |
| tomcat-input | 玩家输入与设备 |
| tomcat-physics3d | 3D 物理与射线 |
| tomcat-vfx | 粒子图与特效 |
| tomcat-shader-graph | 着色器节点图 |
| tomcat-rendering | 渲染后端与性能 |
| tomcat-audio | 声音图与事件 |
| tomcat-spline | 样条与跟随 |
| tomcat-data-assets | 数据资产 |
| tomcat-gameplay | 游戏玩法联调 |
| tomcat-web | 浏览器与 WebAssembly |

The workflow catalog adds native project, asset, script, build and specialist
operations. Module-provider components may have different write support; query
the connected Editor schema. See tomcat-testing for deterministic input scenarios.

The v1.0.0 engine accepts current formats only: Project v4, Scene v11, Prefab v1
and TCPAK v9; registered component schema versions must match their descriptors.
Project/scene migration tools and CLI `--migrate` were removed. Inspect current
`TomCat/src/TomCat/Core/Version.h` and `PROJECT_SYSTEM.md` in the engine checkout
for all format requirements; do not repair incompatible data by changing only
version fields. Native module ABI 2 also requires rebuilding older modules.

## Discover and inspect

- Call `editor_get_status` first. Confirm project, state and scene path. A project
  mismatch means the wrong instance is connected; choose its configured port.
- Query `component_get_schema` before component work. Use returned component and
  property IDs and `writable`/`addable`/`removable` flags. The running engine is the
  source of truth; unsupported capabilities must not be invented.
- Read `scene_get_tree` (paginated, at most 500 per page) and `entity_get` before
  changing existing content. All IDs and 64-bit integer values are decimal
  strings, including asset handles; never pass them through floating-point math.
- If using the client, `python scripts/tomcat.py list` returns tool schemas;
  `python scripts/tomcat.py editor_get_status` checks the connection. For a series
  of calls, use one Python process and one `Client` instance so retry state is kept:

```python
from tomcat_skills.client import Client
editor = Client()
status = editor.call("editor_get_status")
schema = editor.call("component_get_schema")
```

## Edit and verify

Authoring writes require Edit mode. `editor_stop` restores the authoring scene;
runtime changes are discarded. Each successful scene edit produces an undo entry
when the serialized scene changes. Multi-call tasks are not atomic batches.

Use `component_set` for Transform and physics fields as well as other writable
properties. Transform rotations use radians; `Translation`/`Rotation`/`Scale` are
world space, and their `Local*` counterparts are relative to the parent. Vectors
are numeric arrays with exactly the dimension reported by the schema.

For concurrent manual editing, pass `scene_version` from the inspected scene to
the write. `SCENE_CHANGED` means reread and reconsider the edit. `EDITOR_BUSY`
means an editor interaction or dialog is active; let that interaction finish.

After writes, read back the affected entities. A returned success is not evidence
that the intended visual or runtime behavior is correct. For physics authoring
and validation, read [physics2d.md](references/physics2d.md).

`scene_save` saves to an existing path; `scene_save_as` assigns a new Assets-relative
.tomcat path without a file dialog. `history_undo` also includes manual edits, so inspect state before
using it to recover from an AI mistake.

## Failures and retries

- `PLAY_FAILED`: inspect `console_get_entries`; do not assume the runtime started.
- `OUTCOME_UNKNOWN`: a write may have executed. In the same MCP/client session,
  retry with the returned `request_id` and identical tool arguments. No automatic
  write retry occurs. The server and client retain only the last 256 write IDs.
- `REQUEST_EXPIRED` or a lost client session: inspect actual scene state before
  deciding what remains to be done; do not submit a blind duplicate.
- `SESSION_MISMATCH`: the Editor restarted. Reconnect, re-inspect and make a new
  plan; cached calls belong to the old session.
- Read errors and actual property schemas before correcting rejected parameters.

The workflow service keeps protocol envelope version 1 and advertises its actual
tools through `automation_get_capabilities`. The client includes 85 tools; older
services can expose fewer. `project_create`/`project_open` rebind the same client
on success. Explicit `project: ""` connects to an Editor without an open project.
Creation/open paths are relative to the launch-time TOMCAT_AUTOMATION_WORKSPACE.
`script_compile` is asynchronous; poll current/building before Play or Build.
`runtime_start` enables isolated input and save paths; ordinary editor_play keeps
the normal interactive behavior. Build/capture/artifact writes are not scene undo.
