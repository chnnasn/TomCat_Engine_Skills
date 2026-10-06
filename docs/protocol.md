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
The envelope remains version 1. Current client catalog: 72 tools. The native
service merged into main at c6e415d3 (PR #27, v0.6.0). Build that revision or a
compatible newer Editor; older v0.6.0 release binaries may lack the service.

Project creation/open requires `TOMCAT_AUTOMATION_WORKSPACE` at Editor launch.
Their `path` is workspace-relative and cannot traverse outside it. A new Editor
may have no project: explicitly configure `project: ""` to bind to that state.
A successful `project_create`/`project_open` rebinds the same client to its returned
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
