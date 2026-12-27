# Automation protocol v1

The Editor owns the HTTP server and scene semantics. This repository owns the
Python client, MCP adapter and Agent Skill. They communicate over loopback; no
engine source import or shared filesystem layout is needed at runtime.

## Requests

- `GET /health` returns `editor_get_status`.
- `POST /call` accepts `tool`, `arguments` and the absolute bound `project` path.
- Writes also require `session_id`, `scene_version` and `request_id`.
- Each request uses `Authorization: Bearer <token>`.
- HTTP bodies are JSON. IDs and int64/uint64 values are decimal strings.
- The server accepts loopback connections only, rejects browser Origin headers
  and unsupported HTTP framing, caps headers at 8 KiB and bodies at 1 MiB, and
  serves one connection at a time.

The health payload contains the project, session ID, current scene path, scene
version, edit/play/pause state, dirty flag and `protocol_version`. The client
requires version 1, checks the configured project, and detects Editor restart.
The component schema is queried live; tool arguments are listed by
`tomcat-skills list` and MCP `tools/list`.

## Results

```json
{"ok": true, "data": {}}
```

```json
{"ok": false, "error": {"code": "EDIT_MODE_REQUIRED", "message": "Stop Play first."}}
```

MCP retains structured content and maps errors to `isError=true`. The client
attaches the request ID to write results and ambiguous transport errors.
Transport timeouts do not imply that an operation was rolled back.

## Editing and concurrency

Writes execute on the Editor main thread, including while minimized. Component
edits use the registered property validators. Authoring edits stage a Scene copy
and serialize history before publishing; each changed scene operation becomes one
undo entry. Multiple tool calls do not form an atomic transaction.

Authoring writes require Edit mode. Active undo transactions and pending
destructive/recovery dialogs block writes. Transform writes preserve
world/local hierarchy semantics; rotation units are radians.

The client obtains a fresh health result before a new request. To protect a plan
based on an earlier inspection, pass that inspection's `scene_version` explicitly.
`SCENE_CHANGED` requires rereading and reconsidering the operation.

`editor_step` completes one fixed 1/60 second step in Pause mode and renders to
the Game framebuffer. Stop restores the authoring scene. `scene_save_as` assigns
a new scene path. Undo can also undo manual edits. Asset/project settings and
build outputs are not scene undo operations; Prefab Apply shares the Inspector's
file-and-scene history handling.

## Workflow extension

`automation_get_capabilities` advertises supported tool names and workflow version.
The v1 envelope is unchanged. The 1.1 client supports 205 tools, including the 72 in the
original engine v1.0.0 tag. Query live capabilities before extended calls. The
updated service also returns product_version, engine_build, managed_api, tcpak
and features. The original tag exposes project_open_pending but lacks features.
Use the first enabled build scene for startup on 1.0. Earlier servers require
entry_scene. player_set_settings supports native_resolution on 1.0.

Project creation/open requires `TOMCAT_AUTOMATION_WORKSPACE` at Editor launch.
Their `path` is workspace-relative and cannot traverse outside it. A new Editor
may have no project: explicitly configure `project: ""` to bind to that state.
For async project_open wait for project_open_pending=false, check project_open_error and confirm the target in editor_get_status. A completed switch rebinds the client to its returned
absolute project path. Old writes remain tied to their original project/session.

Asset paths are relative to Assets. Existing source replacement requires exact
`expected_text`; the scene version is not a substitute for this file precondition.
`script_compile` is asynchronous. Poll `script_get_status` for current=true and
building=false, then attach scripts or start Play. `build_player` uses the normal
native pipeline synchronously; a build exceeding the transport deadline may
complete later, so recover with the original request ID rather than rebuild.

`runtime_start` starts paused before the first fixed step and isolates gameplay
input, clipboard and game-data paths. `runtime_step` validates its complete event
batch before advancing; frames are 1/60 second, 1..600 per call. Events apply in
order on the first frame, held states persist, edges/text/scroll do not repeat.
Pointer and UI center coordinates use top-left game framebuffer pixels.
The engine's script, physics and UI paths consume the same injected snapshot.
Fixed steps do not promise deterministic external IO, random seeds or wall clocks.

`runtime_assert` compares a registered property, with optional float/vector
tolerance. `runtime_capture` renders without advancing and returns a PPM path.
`save_*` tools are available only in the isolated runtime; `save_read` is a write
for retry/precondition purposes because it can heal the primary from a backup.
Scene streaming uses real async IO and native activation budgets; advance test
frames while polling state with a deadline rather than assuming a fixed count.

## Retry lifecycle

The Editor retains the last 256 distinct write bodies/results. An identical ID
and body returns the cached response; changed bodies are rejected. Expired IDs
remain tombstoned so eviction by another client cannot cause duplicate execution.
A session accepts at most 65,536 distinct write IDs, then requires an Editor
restart after saving.

The Python client retains the last 256 write bodies. It does not retry writes
automatically. After `OUTCOME_UNKNOWN`, retry in the same Client/MCP session with
the returned `request_id` and original tool arguments. The original session and
scene-version preconditions are preserved in the wire body.

`REQUEST_EXPIRED`, lost client state or `SESSION_MISMATCH` require actual scene
inspection. Do not recreate a possibly completed operation with a fresh ID.
Separate CLI processes do not share the retry cache.

Queued requests that have not started are cancelled on server timeout/shutdown.
An already-dispatched request can complete after the client times out.

## Native Automation Framework (Workflow v2)

The protocol envelope remains v1 while `automation_get_capabilities` now advertises
`workflow_version: 2`, 205 native tools, and capability flags (`automation.discovery`,
`automation.transactions`, `automation.batch`, `automation.jobs`, `automation.viewport`,
`automation.diagnostics`, `component.by_name`). HTTP request body limit is 4 MiB to
accommodate large atomic batches.

### Tool exposure modes (`--tool-mode` / `TOMCAT_MCP_TOOL_MODE`)

- `core`: Exposes the compact 9-tool dynamic discovery set (`engine_get_info`,
  `capability_list`, `tool_search`, `tool_get_schema`, `operation_execute`,
  `batch_execute`, `job_get_status`, `editor_get_status`, `automation_get_capabilities`).
  Use `tool_search(module=...)` to discover module interfaces and invoke them through
  `operation_execute` or `batch_execute`. Automatically falls back on legacy v1 Editors.
- `compat`: Exposes only the original 85 v1 tools for strict legacy client compatibility.
- `all` (default): Exposes all mutually supported tools from the synced catalog.

### Dual-repository synchronization

`src/tomcat_skills/catalog.json` is synchronized directly from
`TomCat_Engine/docs/AutomationTools.json` via:

```powershell
python scripts/sync_automation_tools.py --engine-root ../TomCat_Engine --export
python scripts/sync_automation_tools.py --engine-root ../TomCat_Engine --check
```

The `--check` mode verifies catalog parity, 85-tool backward compatibility, schema
envelope invariants, and Skill tool references.
