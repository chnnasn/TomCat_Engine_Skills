---
name: tomcat-testing
description: Run TomCat gameplay and UI automation with native keyboard, pointer, scroll and text snapshots, fixed frames, assertions and artifacts. Use for repeatable project regressions or the create-author-compile-test-build workflow without Computer Use.
---

# Native automation testing

Requires an Editor implementing `automation_get_capabilities` and the workflow
tools. Check the live tool list. After async project_open, poll editor_get_status
until project_open_pending is false and inspect project_open_error. On 1.0 the
first enabled scene starts the Player. Confirm it with build_get_settings.
Use the installed MCP tools, `tomcat-skills`, or one Python `Client` instance.

## Complete workflow

1. Read status and capabilities. For an Editor launched without a project,
   explicitly configure `project: ""`; creation/open also requires the launch
   environment `TOMCAT_AUTOMATION_WORKSPACE`. Their paths are relative to that
   workspace. Successful calls rebind the same client to the returned project.
2. Create/open a project; inspect component schemas; author entities/components.
   Use `scene_get_archive`/`scene_set_archive` for validated complex structures.
   `asset_write_text` creates scripts and text assets; replacing existing content
   requires exact `expected_text`. Binary sources can be staged with file tools
   under Assets and registered with `asset_import`/`asset_validate`.
3. `script_compile`, then poll `script_get_status` until `current=true` and
   `building=false`. Inspect console diagnostics on failure. Attach compiled
   scripts with `script_attach`. Save using `scene_save_as` and register the scene
   in `build_set_scenes` before Play.
4. `runtime_start` begins paused, at frame zero, with a fixed viewport. Use
   `runtime_step` for 1..600 fixed 1/60-second frames. Events apply only to the
   first frame; held keys persist until release. Invalid event batches do not
   advance or partially modify the input snapshot.
5. Assert observable properties with `runtime_assert`, inspect UI layout/text
   with `runtime_get_ui`, and capture an image with `runtime_capture` (local PPM).
   UI `center` and pointer events both use a top-left game-pixel origin. Rendering
   capture does not advance simulation. Fixed time does not seed game randomness.
6. Stop, verify authoring state, save, then `build_player`. Validate the returned
   Player package using its executable's `--validate-package` command.

## Input events

`key`/`button`: `code` plus `action` (`press`, `release`, `repeat`). `pointer` and
`scroll`: `x`,`y`. `text`: committed Unicode `text`, not synthetic key codes.
`focus`: boolean `focused`; focus loss releases held keys/buttons.
Use a press frame and a release frame for UI clicks. Physical input and the OS
clipboard are isolated while the deterministic session is active. IME platform
composition and hardware gamepads are not replayed by these events.

Test save APIs require `runtime_start`; game saves resolve beneath
`Library/Automation/<session>` instead of the user's normal saves. Ordinary
`editor_play` retains the game's configured data paths.

## Reusable JSON scenarios

Run `tomcat-test scenario.json --report results.json`. The document is
`{"version":1,"steps":[...]}`. Each step specifies `tool` and optional `arguments`.
`save_as` stores response data; `{"$ref":"actor.id"}` references a prior result.
`expect_error` asserts a specific rejection. Read-only calls may specify
`wait_until:{"path":"current","equals":true}` and `timeout_seconds`.
The runner stops at the first failure, returns nonzero and never retries writes.
For `OUTCOME_UNKNOWN`, retain the request ID and use the same live client to
recover the original response; do not rerun the complete scenario blindly.

The upstream `Scripts/Run-AutomationRegression.ps1` builds/stages prerequisites,
launches an isolated Editor, runs the full native workflow and preserves logs.
