# TomCat Engine Skills

TomCat 编辑器的独立 **Python 客户端、MCP 服务与模块化 Agent Skills**。
外部 Agent 负责理解任务和选择工具；本仓库通过编辑器的本地 HTTP 接口执行操作，
不内置大模型，也不提供独立 Agent 的规划或记忆系统。

```text
外部 Agent + 按任务选择的 Skills
    ├── MCP stdio → tomcat-mcp ──┐
    └── Python → Client ────────┴→ 编辑器本地 HTTP → 主线程 → 场景操作
```

## 模块化 Skills 与引擎兼容性

本包面向 TomCat 1.1，兼容 1.0，共 29 个可独立安装的模块。MCP 会查询当前编辑器，再列出两端共同支持的工具。

| Skill | 使用场景 | 执行方式 |
| --- | --- | --- |
| [tomcat-editor](skills/tomcat-editor/SKILL.md) | 场景检查、组件编辑、运行控制、撤销 | MCP / Python，需兼容的 Automation Editor |
| [tomcat-prefab](skills/tomcat-prefab/SKILL.md) | 关联模板、逐属性覆盖、嵌套、变体 | 原生自动化 / codec 文档 |
| [tomcat-runtime-ui](skills/tomcat-runtime-ui/SKILL.md) | 虚拟列表、IME、字素编辑、参数本地化 | 原生自动化 / C# |
| [tomcat-scene-streaming](skills/tomcat-scene-streaming/SKILL.md) | 分帧加载与激活、叠加、卸载、持久对象 | SceneManager 自动化 / C# |
| [tomcat-profiler](skills/tomcat-profiler/SKILL.md) | CPU/GPU、面板缓存、资源内存、外部断点 | 原生采样 / trace 分析 |
| [tomcat-assets](skills/tomcat-assets/SKILL.md) | 资源拖入、纹理/音频导入、Atlas | 原生自动化 / codec 文档 |
| [tomcat-animation](skills/tomcat-animation/SKILL.md) | Clip、Controller、参数与过渡 | 原生自动化 / codec 文档 |
| [tomcat-tilemap](skills/tomcat-tilemap/SKILL.md) | Grid、Palette、地图绘制 | 原生自动化 / codec 文档 |
| [tomcat-scripting](skills/tomcat-scripting/SKILL.md) | C# 依赖、编译诊断、停止后重载 | 异步编译 / 挂载接口 |
| [tomcat-build](skills/tomcat-build/SKILL.md) | Cook、Player 发布、构建配置与格式检查 | 构建接口 / CLI |
| [tomcat-save](skills/tomcat-save/SKILL.md) | 游戏存档、原子写入、备份恢复、业务版本 | 隔离存档接口 / C# |
| [tomcat-testing](skills/tomcat-testing/SKILL.md) | 固定帧输入、UI、断言、完整闭环 | 原生工具 / tomcat-test JSON 场景 |
| [tomcat-modules](skills/tomcat-modules/SKILL.md) | 原生 SDK、模块注册、ABI 与 DLL 发布 | C++ 开发 / CLI |
| [tomcat-animation-3d](skills/tomcat-animation-3d/SKILL.md) | 骨骼动画与蒙太奇 | 桌面自动化与引擎 API |
| [tomcat-timeline](skills/tomcat-timeline/SKILL.md) | 时间轴和过场 | 桌面自动化与引擎 API |
| [tomcat-terrain](skills/tomcat-terrain/SKILL.md) | 地形与碰撞 | 桌面自动化与引擎 API |
| [tomcat-open-world](skills/tomcat-open-world/SKILL.md) | 开放世界与植被 | 桌面自动化与引擎 API |
| [tomcat-navigation](skills/tomcat-navigation/SKILL.md) | 导航和跨区路径 | 桌面自动化与引擎 API |
| [tomcat-ai](skills/tomcat-ai/SKILL.md) | 行为树与决策 | 桌面自动化与引擎 API |
| [tomcat-input](skills/tomcat-input/SKILL.md) | 玩家输入与设备 | 桌面自动化与引擎 API |
| [tomcat-physics3d](skills/tomcat-physics3d/SKILL.md) | 3D 物理与射线 | 桌面自动化与引擎 API |
| [tomcat-vfx](skills/tomcat-vfx/SKILL.md) | 粒子图与特效 | 桌面自动化与引擎 API |
| [tomcat-shader-graph](skills/tomcat-shader-graph/SKILL.md) | 着色器节点图 | 桌面自动化与引擎 API |
| [tomcat-rendering](skills/tomcat-rendering/SKILL.md) | 渲染后端与性能 | 桌面自动化与引擎 API |
| [tomcat-audio](skills/tomcat-audio/SKILL.md) | 声音图与事件 | 桌面自动化与引擎 API |
| [tomcat-spline](skills/tomcat-spline/SKILL.md) | 样条与跟随 | 桌面自动化与引擎 API |
| [tomcat-data-assets](skills/tomcat-data-assets/SKILL.md) | 数据资产 | 桌面自动化与引擎 API |
| [tomcat-gameplay](skills/tomcat-gameplay/SKILL.md) | 游戏玩法联调 | 桌面自动化与引擎 API |
| [tomcat-web](skills/tomcat-web/SKILL.md) | 浏览器与 WebAssembly | Web 构建脚本与 Chromium |

原版 `v1.0.0` 标签的编辑器提供 72 个工具；v1 扩展版提供 85 个工具；**原生自动化框架（Workflow v2）**已升级至 **205 个原生工具**，覆盖动态发现、统一组件反射、事务与原子批处理、异步任务管理、视口视觉反馈、自动诊断及全部 15 个引擎子系统模块。安装 Python 包不会替换引擎，请使用 `automation_get_capabilities` 或 `capability_list` 检查实际支持范围。

MCP 服务支持三种工具暴露模式（通过 `--tool-mode` 或环境变量 `TOMCAT_MCP_TOOL_MODE` 指定）：
- `core`：分模块动态发现模式，仅暴露 9 个核心入口（`engine_get_info`、`capability_list`、`tool_search`、`tool_get_schema`、`operation_execute`、`batch_execute`、`job_get_status`、`editor_get_status`、`automation_get_capabilities`），大幅降低上下文占用；连接旧版编辑器时自动回退。
- `compat`：保留原有 85 个工具的兼容模式，不影响既有客户端。
- `all`（默认）：暴露两端共同支持的全部原生工具。

双仓库同步与兼容性校验：

```powershell
python scripts/sync_automation_tools.py --engine-root ../TomCat_Engine --export
python scripts/sync_automation_tools.py --engine-root ../TomCat_Engine --check
```

扩展接口包括组件批量编辑、资产格式与模板发现、草稿预检、渲染能力、导航查询、地形采样、样条编辑和采样、玩家动作与世界状态、3D 射线、粒子试放和样条跟随。托管资产结构预检不包含实际游戏脚本加载，Web、硬件和编辑器专用烘焙步骤见各模块。

结构化接口覆盖创建/打开项目、场景/组件/Prefab/Tilemap 创作、资源管理、异步 C# 编译、脚本挂载、固定帧输入测试、UI 查询、画面捕获、存档、性能采样、场景流式加载和 Player 构建。AI 通过 MCP/Python 与源码/构建工具即可完成流程，不需要 Computer Use。原生 DLL 编译、外部调试器与素材生成仍由各自工具负责。

Web Editor 的 `tomcat.web.v1` RPC 是独立协议，不能直接连接本 Python HTTP 客户端。Windows ICU/IME、Web 浏览器宿主与移动纹理产物的支持范围也不能互相替代，各 Skill 按实际平台说明限制。

v1.1.0 仅支持当前格式：Project v4、ProjectSettings v2、BuildSettings/PlayerSettings v1、Scene v11、Prefab v1、TCPAK v9、Save v1；注册组件版本必须与描述符一致。项目/场景迁移器及 CLI `--migrate` 已删除，不自动升级旧输入。原生模块 ABI 为 2，旧模块需按当前 SDK 重编译。版本真源为上游 [Version.h](https://github.com/chnnasn/TomCat_Engine/blob/v1.1.0/TomCat/src/TomCat/Core/Version.h)，详细格式规则见 [PROJECT_SYSTEM.md](https://github.com/chnnasn/TomCat_Engine/blob/v1.1.0/PROJECT_SYSTEM.md)。

每个 Skill 标明引擎源码相对路径、操作步骤、验证方式和功能限制。使用其他版本时重新核对对应实现；引擎源码根目录与游戏项目根目录应分别识别。缺少相应接口或工具链时，应说明未执行的部分。

## 仓库边界

| 本仓库 | TomCat_Engine 引擎仓库 |
| --- | --- |
| 可安装的 Python 包、MCP 工具定义 | HTTP 服务、参数与目标校验 |
| Skill 操作指南与启动脚本 | 场景和组件编辑、撤销、运行控制 |
| 客户端测试、跨仓库集成测试入口 | C++ 编译、引擎实现、示例游戏 |

日常使用只需要安装本包并连接支持自动化协议的 Editor，不需要引擎源码。
从源码编译 Editor、运行集成回归，或按新增 Skill 核对实现时，需要指定引擎仓库。

## 安装

Python 3.10+。当前编辑器运行于 Windows x64；客户端单元测试可独立运行。

```powershell
git clone https://github.com/chnnasn/TomCat_Engine_Skills.git
cd TomCat_Engine_Skills
python -m venv .venv
# 安装客户端、MCP 服务和随包分发的 Skill 文件
.venv/Scripts/python.exe -m pip install ".[mcp]"
```

仅使用 Python/CLI 客户端时，安装 `.` 即可，运行时无第三方依赖。
开发时使用 `pip install -e ".[mcp]"`。本包尚未声明已发布到 PyPI，
安装源以包含这些文件的本地工作区或 Git 版本为准。

## 通用连接配置

Skill 不绑定某台电脑、安装目录或项目。安装后，MCP 可以只配置命令：

```json
{
  "mcpServers": {
    "tomcat-editor": {
      "command": "tomcat-mcp"
    }
  }
}
```

前提是 **启动 Agent 的进程 PATH 能找到 tomcat-mcp**。本地虚拟环境安装可在激活 `.venv` 后从同一终端启动 Agent；桌面启动的 Agent 不一定继承这个环境。也可使用已加入 PATH 的 Python 工具环境安装本包。若宿主不支持 PATH 查找，则填写实际 `tomcat-mcp` 可执行文件路径，这属于宿主安装配置，Skill 不依赖它。Windows 虚拟环境中的命令位于 `.venv/Scripts/tomcat-mcp.exe`。

在当前用户主目录创建 `.tomcat/automation.json`（Windows 通常为 `%USERPROFILE%/.tomcat/automation.json`），集中保存连接参数：

```json
{
  "project": "/absolute/path/to/YourGame.tcproj",
  "port": 8091,
  "token": "REPLACE_WITH_THE_EDITOR_TOKEN"
}
```

这是本机配置示例，不是仓库固定路径：project 改为实际项目，token 使用与 Editor 一致的随机令牌（至少 16 字符，可用 `[guid]::NewGuid().ToString('N')` 生成）。文件含令牌，应只保存在本机，不提交到项目仓库。port 可省略，默认 8091。

字段优先级为 **显式 Client 参数 / CLI --project → 环境变量 → 连接文件 → 默认端口**。原有 `TOMCAT_PROJECT`、`TOMCAT_AUTOMATION_PORT`、`TOMCAT_AUTOMATION_TOKEN` 配置继续有效。文件里的相对 project 路径相对配置文件目录解析；显式参数/环境变量的相对路径相对进程工作目录解析。

多项目可分别保存连接文件，用 `tomcat-mcp --config <文件路径>`、`tomcat-skills --config <文件路径> editor_get_status` 或 `TOMCAT_AUTOMATION_CONFIG` 选择。显式指定的文件缺失会报错，不会退回其他项目。配置在进程启动时读取，切换项目/令牌后重启 MCP；不会扫描端口、猜测令牌或自动切到别的 Editor。

## 启动 Editor

需要带有 Automation API 的 TomCat Editor，协议版本为 **1**。本 Python 包读取连接文件；引擎仍通过环境变量启用 HTTP，尚不会自动读取这个文件。

以下 PowerShell 示例读取同一配置，避免两处手工填写。project 使用绝对路径，Editor 路径通过交互输入：

```powershell
$connection = Get-Content (Join-Path $HOME '.tomcat/automation.json') -Raw | ConvertFrom-Json
$env:TOMCAT_AUTOMATION_PORT = if ($null -eq $connection.port) { '8091' } else { [string]$connection.port }
$env:TOMCAT_AUTOMATION_TOKEN = $connection.token
$env:TOMCAT_PROJECT = $connection.project
$editorExecutable = Read-Host 'Editor executable path'
& $editorExecutable $env:TOMCAT_PROJECT
```

Editor 未设置端口时默认关闭自动化服务。端口占用或令牌不足 16 字符时启动服务失败。多个 Editor 使用不同端口；配置文件不会自动启动 Editor，也不能给缺少 Automation API 的引擎添加服务。

MCP 不需要指定仓库工作目录、PYTHONPATH 或引擎源码路径。连接后先调用 `editor_get_status`、`component_get_schema` 和 `scene_get_tree` 核对项目与能力；项目匹配和编辑器会话检查仍保留。

## 使用客户端和 Skill

客户端与 MCP 共用上述配置文件和环境变量。CLI 示例（命令已在 PATH 中）：

```powershell
tomcat-skills list
tomcat-skills editor_get_status
tomcat-skills scene_get_tree '{"limit":20}'
```

Python 多步操作使用同一个 Client，保留失败重试所需的请求记录：

```python
from tomcat_skills.client import Client

editor = Client()
status = editor.call("editor_get_status")
schema = editor.call("component_get_schema")
entities = editor.call("scene_get_tree", {"limit": 20})
```

从 `skills/` 选择需要的模块，将各个 `tomcat-*` 完整目录复制到 Agent 支持的技能目录，可一次安装全部 29 个；不要只复制 SKILL.md。
[tomcat-editor](skills/tomcat-editor/SKILL.md) 优先使用 MCP 工具；没有 MCP 时，其 `scripts/tomcat.py`
可通过**已安装本包的 Python**执行。无需旧版的 `TOMCAT_AUTOMATION_HOME`。

wheel 安装也会把 Skill 文件放入 Python 环境下的
`share/tomcat-engine-skills/skills/`，可从那里复制各个完整模块目录。
安装 Python 包本身不会修改 Agent 的全局配置。

## 能力与兼容范围

客户端与 MCP 已升级为 **TomCat Engine 原生自动化框架（Workflow v2）**，由引擎自动导出并同步 **205 个原生工具**（80 个只读 / 125 个写操作），完整保留原有 **85 个 v1 工具** 兼容模式。协议 envelope 保持 v1；实际可执行列表以 `automation_get_capabilities` 或 `capability_list` 为准。

核心架构与高级能力：
- **分模块动态发现**：通过 `tomcat-mcp --tool-mode core`（或 `TOMCAT_MCP_TOOL_MODE=core`）仅暴露 9 个核心工具，按需调用 `tool_search(module=...)`、`tool_get_schema` 与 `operation_execute` 降低上下文消耗；`--tool-mode compat` 保留 85 工具兼容模式；`--tool-mode all`（默认）暴露全部共同支持的工具。
- **统一组件反射**：`component_list`、`component_describe` 与按稳定名称配置（`component_configure` 支持直接传 `"component": "TomCat.Rigidbody3D"`、`add_if_missing: true`）。
- **显式事务与原子批处理**：`transaction_begin` / `transaction_commit` / `transaction_rollback` 与 `batch_execute`（单次支持最多 1000 步、支持 `$step_id.id` / `$prev.id` 引用链、出错整体回滚、成功合并为单条 Undo 记录）。
- **异步任务管理**：`job_list`、`job_get_status`、`job_get_progress`、`job_get_result`、`job_cancel`、`job_get_logs`，覆盖 HLOD 烘焙、导航网格烘焙、C# 编译、光照贴图与 Player 构建等耗时操作。
- **视口视觉反馈与编辑器控制**：`viewport_capture`（Scene/Game PNG/PPM）、`viewport_capture_depth`、`viewport_capture_normals`、`viewport_focus_entity`、`viewport_set_camera`、`viewport_pick_entity`、`viewport_get_visibility` 与选区/可见性/Gizmo/面板控制。
- **自动诊断校验**：`project_validate`、`scene_validate`、`asset_find_missing`、`asset_find_references`、`script_get_diagnostics`、`physics_validate`、`navigation_validate`、`rendering_validate`、`performance_analyze`。
- **15 个引擎子系统原生接口**：地形、开放世界（分区/植被/HLOD/PCG）、骨骼动画（Avatar/IK/Montage/Animator3D）、Timeline、导航、AI 行为树与黑板、输入动作、3D 物理、粒子/VFX、Shader Graph、音频与混音、渲染与灯光、UI 画布与控件、数据资产与编辑器控制。

64 位 ID 用十进制字符串传输。编辑操作由引擎校验、在场景副本中执行，再发布到主线程并接入撤销；停止运行会恢复编辑状态。未保存过的场景使用 `scene_save_as`，无需文件对话框。详细请求约定、错误与重试语义见 [协议说明](docs/protocol.md)。

## 测试

独立单元测试无需引擎源码或 Editor：

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py' -v
```

真实编辑器与 MCP 集成测试需指定已包含原生 Automation API 的引擎检出，目录无需相邻。
完整测试需要扩展后的编辑器源码、CMake 和 .NET 10。

```powershell
& scripts/Run-AutomationRegression.ps1 -EngineRoot E:/Github/TomCat_Engine
# 已有最新 Release Editor 时可添加 -SkipBuild。
```

脚本复制 PhysicsPlayground 到独立临时目录，启动自己的隐藏 Editor，
验证编辑、撤销、请求去重、物理步进及 MCP stdio，最后只关闭自己启动的进程。
日志和临时项目保留用于诊断，原示例不会被修改。

### 通过 MCP 完成打包回归

该测试从已打开的临时工程新建第二个工程。编辑、编译、输入、断言、打包和异步切换均通过 MCP stdio。最后在本地运行产物的 `--validate-package`。需要同版 Release Player 模板。

```powershell
$engine = "E:/Github/TomCat_Engine"
& "$engine/Scripts/Build-PlayerTemplate.ps1" -Build
& ./scripts/Run-AutomationRegression.ps1 -EngineRoot $engine -Scenario ./tests/workflow_live.py
```

### 原生自动化框架端到端回归（15 模块全流程）

直接启动已编译的 `TomCatInut.exe`，端到端验证动态发现、组件反射、事务回滚、76 步村庄原子批处理、地形/开放世界/异步 HLOD/渲染/物理/导航/AI/输入/Timeline/VFX/Shader Graph/音频/UI/数据资产、RGB+深度+法线视口截图及 8 项自动诊断：

```powershell
$env:PYTHONPATH = 'src'
python tests/test_live_framework.py E:/Github/TomCat_Engine/build/windows/bin/Release/TomCatInut/TomCatInut.exe
```

设置 `TOMCAT_ENGINE_ROOT` 为引擎源码根目录后，单元测试还会比对 `docs/AutomationTools.json` 与本仓库 `src/tomcat_skills/catalog.json` 中的全部工具、参数与读写标记；CI 也可直接运行 `python scripts/sync_automation_tools.py --engine-root $engine --check` 校验双仓库一致性及全部 Skill 工具引用。

## 目录

```text
src/tomcat_skills/       Python 包、CLI、MCP 服务与同步后的 catalog.json
skills/tomcat-*/         29 个可独立复制安装的 Agent Skills
tests/                   客户端、框架兼容与真实 Editor 端到端测试
scripts/                 跨仓库回归与双仓库 Schema 自动同步脚本
docs/                    协议与行为约定
pyproject.toml           包元数据、依赖和命令入口
```

## 自动化闭环与 JSON 测试

编辑器启动前设置 `TOMCAT_AUTOMATION_WORKSPACE` 作为项目创建/打开的相对路径根目录。
没有打开项目时，客户端配置显式使用 `"project": ""`；`project_create` 成功后同一 Client 自动绑定新项目。

推荐顺序：能力查询 → project_create → 组件/资产创作 → script_compile → 等待 current=true 且 building=false → script_attach → scene_save_as → build_set_scenes → runtime_start → runtime_step/runtime_assert → editor_stop → scene_save → build_player → 验证构建包。

`tomcat-test scenario.json --report result.json` 执行版本化场景，支持结果引用、只读条件轮询和预期错误断言，失败返回非零，不自动重试写操作。事件、坐标、隔离存档和可重复性边界见 [tomcat-testing](skills/tomcat-testing/SKILL.md)。

可直接用独立临时项目运行[内置输入示例](examples/input-smoke.json)，验证按键持续/释放、边沿清除、Unicode 文本和画面捕获：

```powershell
& scripts/Run-AutomationRegression.ps1 -EngineRoot E:/Github/TomCat_Engine -SkipBuild -Scenario examples/input-smoke.json
```

JSON 报告保存在输出的临时目录 `scenario-report.json`。`-Scenario` 支持 JSON 或 Python 测试脚本；省略时运行默认 MCP 联调。直接用 `tomcat-test` 连接现有 Editor 时，先准备已保存且列入 Build Settings 的场景，并确认处于 Edit 状态。

上游独立回归入口为 `Scripts/Run-AutomationRegression.ps1`，覆盖从空编辑器创建项目到验证 Player 包；本仓库 `scripts/Run-AutomationRegression.ps1` 另验证 Python/MCP 适配层。所有测试都使用独立临时项目。


### 逐项验证 205 个 MCP 工具

在 Windows 上准备同版本 Release 编辑器、Player 模板和 TestModule 测试 DLL。在本仓库安装带 MCP 依赖的 wheel 后运行以下命令。

```powershell
$env:TOMCAT_ENGINE_ROOT = (Resolve-Path ../TomCat_Engine).Path
cmake --build "$env:TOMCAT_ENGINE_ROOT/build/windows" --config Release --target TomCatInut TestModule
& "$env:TOMCAT_ENGINE_ROOT/Scripts/Build-PlayerTemplate.ps1" -Build -Configuration Release -Destination "$env:TOMCAT_ENGINE_ROOT/build/windows/bin/Release/TomCatInut/Packages/PlayerTemplates/win-x64"
./scripts/Run-AutomationRegression.ps1 -EngineRoot $env:TOMCAT_ENGINE_ROOT -SkipBuild -Scenario ./tests/coverage_live.py
```

测试通过已安装的 MCP stdio 服务在隔离项目中运行，每个工具至少成功调用一次才算覆盖。临时项目中的 `coverage.json` 列出成功和缺失的工具。测试包含静音音频预览、原生模块调用、运行时查询和 Player 包校验。覆盖数按工具名去重，不能推断所有参数组合或设备均已验证。
