---
name: tomcat-modules
description: 开发或排查 TomCat 原生 C++ 模块的 SDK 注册、清单、依赖和 Player 打包。用于原生 DLL 扩展及 ABI 兼容，不用于普通 C# NuGet 依赖。
---

# TomCat 原生模块

## 原生自动化

使用源码/CLI 编译原生 DLL 并按清单放入 Modules；`project_open` 走正常模块加载，`module_list` 检查加载结果和命令，`module_invoke` 执行已发布命令。服务不提供任意 shell 执行或热卸载；编译、依赖和 ABI 仍按当前工具链验证。

原生自动化服务已随 PR #27 合并到 main `c6e415d3`（v0.6.0）；旧版 v0.6.0 发布包不一定包含服务，执行前查询 `automation_get_capabilities`。以下源码/界面术语用于理解引擎规则，不要求通过 Computer Use 执行。


## 依据与执行范围

基于 TomCat v0.6.0 / `c6e415d3`。先识别引擎源码、SDK、宿主构建和目标游戏项目。
按任务读取引擎 `TomCat/src/TomCat/Module/ModuleSdk.h`、`ModuleSystem.cpp`（同目录）、`TomCat/src/TomCat/Core/Version.h`、`docs/MODULE_PUBLISHING.md` 和 `PROJECT_SYSTEM.md`；可参考 `Tests/TestModule/src/TestModule.cpp`。

## ABI 与注册

当前模块 ABI 为 2，清单 ModuleVersion 仍为 1。组件迁移回调已删除并改变描述符布局，旧 DLL 必须使用当前 SDK 重编译；结构名 ModuleHostApiV1/ModuleContextV1 不表示 ABI 仍为 1。
模块需使用相同引擎头文件、MSVC 工具链及 entt/yaml-cpp 版本。读取实际 `Version::EngineBuildID`，本基线为 `TomCat-0.6.0`；旧文档中的 0.4/0.5 示例值不能沿用。
DLL 导出 `TomCatModuleMain`，使用 SDK 的签名与调用约定。注册前检查 host/context 的 Version 与 Size；访问追加字段先确认 Size。
在主线程入口注册组件、导入器或编辑器命令；组件 TypeId/StableName 必须唯一，ProviderId 使用 context 提供的模块身份。宿主拥有传入数据，不释放宿主字符串，不把宿主指针保留到回调之外。
按 `context->Host` 区分 Editor/Tool/Player。Player 仅支持组件注册，导入器与编辑器命令返回 ModuleStatusUnavailable，应跳过这些注册，不让编辑器专用能力阻止游戏启动。

## 清单与发布

项目内放置 `Modules/<name>/module.tomcat` 和提前编译的 DLL。最小示例（名称和 Library 按实际模块替换）：

```yaml
ModuleVersion: 1
Name: Weather
DisplayName: Weather Module
Version: 1.0.0
EngineBuildID: TomCat-0.6.0
Library: lib/Weather.dll
Enabled: true
Runtime: true
Dependencies: []
RuntimeFiles: []
```

Library 相对清单目录且不得越界；未知清单字段被拒绝。Dependencies 填模块 Name，RuntimeFiles 填相对清单目录、与主 DLL 同目录的附属 DLL 路径，例如 `lib/WeatherMath.dll`。构建不会替作者编译模块源码或自动收集任意旁置 DLL。
非空 EngineBuildID 必须与宿主完全匹配；省略版本不能绕过 ABI 要求，Cook 会将未固定清单固定到当前构建。
仅 Enabled 且 Runtime 的模块进入 TCPAK v8；编辑器/工具专用模块用 Runtime=false。缺失、禁用、自引用或循环依赖导致严格发布失败。
编辑器会诊断并跳过失败模块；CLI cook/build 对启用模块初始化失败直接终止。缺失提供者的组件可能保留为 opaque 数据，不把它当作已成功恢复的可用组件。
Player 校验包后解包至独立临时目录，按依赖加载模块，再解码场景；场景和脚本销毁后卸载 DLL。发布物不依赖作者工程目录，运行中替换已加载 DLL 不在支持范围。

## 验证与限制

先核对版本不匹配拒绝、重复注册回滚、依赖错误与 Host 分支；再在隔离副本中验证 CLI build、无作者目录依赖的 Player 启动、组件恢复、附属 DLL 和损坏包拒绝。
回归参考 `Tests/ModuleSdkRegression/src/ModuleSdkRegression.cpp`、`Scripts/Run-ModulePublishSmoke.ps1`。仅 DLL 编译成功不等于完成模块发布。
当前验证平台为 Windows x64 Release，Web 不支持原生 DLL 模块；此工作流不提供模块仓库、签名分发或原生热替换。
