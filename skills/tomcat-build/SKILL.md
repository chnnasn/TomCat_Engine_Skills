---
name: tomcat-build
description: 执行或诊断 TomCat 资源 Cook、Windows 独立 Player 构建、开发与正式配置及格式兼容问题。用于游戏打包交付，不包含网站部署。
---

# TomCat Cook 与 Player 构建

## 原生自动化

使用 `project_create`/`project_open`、`scene_save_as`、`build_set_scenes`、`player_set_settings` 和 `build_player` 完成构建闭环；Player Template 必须匹配引擎。返回 output_directory 后执行产物的 `--validate-package`。长构建响应超时保留 request_id，通过同一 Client 恢复，禁止新请求盲重建。

先查询 `automation_get_capabilities`，只使用已连接编辑器支持的工具。启动场景取 scenes 中首个启用项，1.0 忽略旧 entry_scene。保存后读 build_get_settings 的 entry_scene 核对。原生分辨率通过 player_set_settings.native_resolution 控制。


## 依据与入口

基于 TomCat v1.0.0。路径相对引擎根目录：`Tools/TomCatCLI/src/TomCatCLI.cpp`、`Tools/TomCatCLI/README.zh-CN.md`、`PROJECT_SYSTEM.md`、`docs/PRODUCTION_ACCEPTANCE.md`。

## 构建流程

1. 保存场景与资源导入草稿，核对 `ProjectSettings/BuildSettings.json` 中启用的入口及其他场景。CLI 从磁盘读取，运行时加载也受启用列表限制。
2. CLI 获取项目写锁，先保存并关闭占用该项目的 Editor/CLI；不能删除锁来抢占活跃会话。区分参数、锁、脚本编译、Cook 和 Player 构建错误。
3. 选定发行入口。单文件发行包用 `TomCat.exe --cli cook/build`；直接 CLI 用 `TomCatCLI.exe cook/build`。`build` 的模板可来自明确的 `--template` 或发行运行时提供的模板；裸源码 CLI 应显式提供已构建的同版本模板，不依赖开发目录回退。
4. 默认 Production 启用 C# 优化；需要开发版时显式追加 `--development`。Editor 的 Development Build 仅为会话设置，不假定已经写入项目配置。两种构建均有 portable PDB，归档同一次 DLL/PDB 与 BuildID；PDB 不自动进入 Player 包。
5. 检查退出码和产物，再运行独立 Player 验证入口、场景切换、脚本与资源。仅成功生成 `.tcpak` 不代表游戏可运行。

下面是参数形状；替换为实际绝对路径后执行：

```powershell
& $cliPath cook --project $projectPath --output $packagePath
& $cliPath build --project $projectPath --template $templatePath
```

`--output` 仅用于 cook，默认 `<项目>/Build/Game.tcpak`。build 发布到 `<项目>/Build/<productName>/`，不能用 `--output` 改目录。
源码模板生成入口为 `Scripts/Build-PlayerTemplate.ps1`，先读该脚本的参数与工具链要求。Cook 递归收集启用场景、Prefab 和强类型资源依赖，不把全部 Assets 或 C# 源码复制进包。

## 格式与兼容性

以 `TomCat/src/TomCat/Core/Version.h` 为版本真源。本基线只读写 Project v4、ProjectSettings v2、BuildSettings/PlayerSettings v1、Scene v11、Prefab v1、TCPAK v9、Save v1；必需项目设置缺失也会失败，组件 SchemaVersion 必须匹配当前描述符。
旧版和未来格式均拒绝，项目/场景迁移器、迁移弹窗及 CLI `--migrate` 已删除。保留原输入，在项目副本上使用与原数据兼容的引擎处理；不要通过只改版本号绕过校验。
Managed API v7，Player 模板 v2，原生模块 ABI v2。发布模板、托管库和模块要匹配实际引擎构建；旧文档示例中的 EngineBuildID 不能直接照抄。

## 验证与边界

先用目标 Player 的 `--validate-package <path>` 检查包，再实际启动并验证行为。失败时保留日志及已有产物；需要损坏包、隐藏作者目录等隔离测试时使用副本。
源码回归参考 `Scripts/Run-Regressions.ps1`、`Scripts/Run-CoinRunnerSmoke.ps1`，原生模块发布参考 `Scripts/Run-ModulePublishSmoke.ps1`。区分实际执行结果与上游历史验收记录。
该流程覆盖 Windows 独立 Player。Android/iOS 纹理压缩策略不等于对应 Player 已交付；Web 构建另查 `Scripts/Build-WebManaged.ps1` 和 `Web/README.md`，不能直接把桌面 DLL/模板当作浏览器产物。
