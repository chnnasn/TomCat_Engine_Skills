---
name: tomcat-scripting
description: 开发或排查 TomCat C# 项目脚本、托管依赖、编译诊断和停止后的程序集重载。用于脚本工程与依赖问题，原生 DLL 扩展使用模块工作流。
---

# TomCat C# Scripting

## 原生自动化

使用 `asset_write_text` 编写 .cs，`script_compile` 启动异步编译，轮询 `script_get_status` 的 current/building；失败读取 Console。编译成功后 `script_attach` 挂载并初始化元数据默认值。后续字段可通过 canonical archive 编辑，运行中用固定帧和属性断言验证行为。

原生自动化服务已随 PR #27 合并到 main `c6e415d3`（v0.6.0）；旧版 v0.6.0 发布包不一定包含服务，执行前查询 `automation_get_capabilities`。以下源码/界面术语用于理解引擎规则，不要求通过 Computer Use 执行。


## 依据与执行范围

基于 TomCat v0.6.0 / `c6e415d3`。先区分引擎源码根目录与游戏项目根目录；使用其他版本先核对 API。
引擎内按任务读取 `Managed/README.zh-CN.md`、`docs/CSHARP_DEPENDENCIES.md`、`docs/DEBUGGING_AND_PROFILING.md`；签名以 `Managed/TomCat.Managed/` 为准，编译行为以 `Editor/TomCatInut/src/Scripting/ScriptProjectCompiler.cpp` 为准。

## 脚本与依赖

- 游戏脚本放入 `Assets`，先读取同项目脚本、生命周期和当前组件代理签名再编写；不能把 Unity 的 MonoBehaviour、API 或序列化规则直接搬入。
- 依赖声明放在项目根目录 `TomCat.Dependencies.csproj`，与 `.tcproj` 同级；可从引擎 `Managed/Templates/TomCat.Dependencies.csproj` 复制。保留 `TargetFramework=net10.0`、`EnableDefaultCompileItems=false`，避免重复编译游戏脚本。
- 使用固定版本 `PackageReference`、`ProjectReference` 或本地托管 DLL 的 `Reference/HintPath`。路径相对依赖工程；公共源码放入独立依赖工程。不要维护 `Library/ScriptProject` 中的生成文件。
- 正式 Editor 优先使用内置且经清单校验的私有 .NET SDK；只有源码开发构建可回退到 PATH 中的 .NET 10 SDK。不要通过升级全局 SDK 来替换发行包工具链。
- 停止 Play 后编辑器自动还原、编译依赖，并把所需托管 DLL 嵌入 `Assembly-CSharp.dll`；Player 无需依赖作者机器的 NuGet 缓存或旁置 DLL。依赖不能假设 `Assembly.Location` 非空，可改用程序集资源。
- 原生库与包内容资产不在此依赖封装范围，检查 `TCSP0023` / `TCSP0024`。不承诺所有 NuGet 包兼容。显式包的 props/targets 可参与构建，隐式 Directory.Build.* 与集中版本 Directory.Packages.props 被关闭。

## 编译、重载与诊断

停止状态的文件变化触发延迟合并与后台编译。Play/暂停中不替换当前程序集，停止后才应用；编译失败保留最后成功产物，有未编译修改时不启动旧脚本 Play。
先检查 Console 的最新编译/重载成功消息和具体文件行列，不能要求旧错误记录自动消失。修正源码会重新编译，也可用 Assets → Compile C# Scripts 手动重试。
项目外部引用文件、Library/bin/obj/Build/Builds 等输出目录及隐藏目录不在常规监听范围；这些依赖变化后显式重编译，远程浮动包更新不会触发本地监听。

Editor 使用 Development：C# Release 配置、Optimize=false、portable PDB；CLI cook/build 默认 Production，Optimize=true，`--development` 切回开发配置。两种缓存隔离。
开发 DLL/PDB 位于 `Library/ScriptAssemblies/Build/<build-id>/`，正式产物位于 `Library/ScriptAssemblies/Production/Build/<build-id>/`；各自父级缓存根下的 `last-good.json` 标识成功版本。
Project 的 Open With... 或 Console 的 Open source 可跳转外部 IDE；VS Code 可用生成的 `Library/ScriptProject/TomCat.code-workspace`。断点附加流程按 `docs/DEBUGGING_AND_PROFILING.md` 执行，安装了 tomcat-profiler 时可加载其指导。

## 验证与边界

验证编译失败保留旧产物、修正后字段元数据更新、下一次 Play 使用新代码、停止时清理完成；涉及依赖时另验证 Cook 后的独立 Player 能实际调用依赖。
回归入口是 `Tests/ScriptCompilerRegression/src/ScriptCompilerRegression.cpp` 和 `Managed/TomCat.Managed.Regression/Program.cs`。编译通过不能证明断点命中、字段显示或游戏行为正确。
Web 的浏览器编译与安装使用独立宿主流程，重编译后需重建模块；按 `Web/README.md` 与 `Managed/TomCat.WebHost/` 核对，不套用桌面 SDK、文件监听或可卸载脚本域假设。
