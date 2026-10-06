---
name: tomcat-profiler
description: 使用 TomCat Profiler 分析 CPU/GPU 帧耗时、Draws、资源内存及加载循环，或指导外部 C# 断点调试。用于性能诊断和证据解释。
---

# TomCat Profiler 与调试

## 原生自动化

使用 `profiler_set_recording`、`profiler_get_frames`、`profiler_export` 采样与导出；自动化录制不依赖 Profiler 面板是否打开。`runtime_capture` 获取原生游戏画面。外部 C# 断点仍使用调试器；Console 日志不能代替采样数据。

原生自动化服务已随 PR #27 合并到 main `c6e415d3`（v0.6.0）；旧版 v0.6.0 发布包不一定包含服务，执行前查询 `automation_get_capabilities`。以下源码/界面术语用于理解引擎规则，不要求通过 Computer Use 执行。


## 依据和执行范围

基于 TomCat v0.6.0 / `c6e415d3`，先读引擎根目录 `docs/DEBUGGING_AND_PROFILING.md` 的相关章节；使用其他版本先核对实现。
若当前只有文件访问能力，可分析用户提供的 trace 或修改源码埋点，明确尚未采样的部分。

## 性能流程

打开 Window → Panels → Profiler 或 Window → Layouts → Debugging，录制后复现问题，再停止并选帧。
从 CPU Usage、GPU Usage、Rendering、Memory 选择与问题相关的指标；用 Hierarchy/Timeline 搜索 CPU scope。
更多菜单 Export CPU trace... 输出 Chrome Trace JSON。比较前后结果时保持项目、运行模式、视口、VSync 和复现步骤一致。

- CPU frame 包含 Present/VSync 等待与分析器开销；先检查等待时间。嵌套 scope 是 inclusive 耗时，不可直接相加当作整帧时间。
- GPU 是异步整帧查询，不是逐 draw 分析；pending/skipped/unavailable 不是零开销，即使曲线绘为零。CPU 减 GPU 不能推出驱动耗时。
- Draws 排除 ImGui，包含所有场景视口；submitted elements 不是去重顶点数。
- 历史最多 240 帧，每帧最多 512 个 CPU scope；检查丢弃事件。跨帧结束的后台 scope 可能被丢弃，不能当作系统级完整线程跟踪。
- 关闭面板停止采样但保留数据；Clear 清空。Dist 默认关闭 TC_PROFILE 宏，日常用 Debug/Release 分析。

## 面板与视口

用 `Panel Project`、`Panel Hierarchy`、`Panel Inspector`、`Panel Console`、`Panel Profiler` 区分面板开销。
Profiler 仍逐帧采样，图表快照以 10 Hz 刷新；不要把界面刷新率当成采样率。
静态编辑场景会复用 framebuffer，隐藏 Scene/Game 可跳过渲染；运行模式脚本和物理仍逐帧更新，隐藏 Game 不等于暂停游戏。
分别录制静止、相机移动、Inspector 修改、撤销/重做、资源拖入和大量资源滚动；静止样本不能代表持续重绘或重负载性能。
Project 目录快照、缩略图、层级行与 Console 筛选使用缓存。Windows 缩略图后台解码，Web 单线程构建只是按帧延后，不能假设同样的线程行为。
大场景测试另读 `docs/PRODUCTION_ACCEPTANCE.md`；合成 soak 的帧耗时和资源回收结果不能替代目标游戏的 C#、物理、上传及 OS Present 测量，也不能将文档里的失败验收写成通过。

## 内存与 C#

待加载完成设置 Memory baseline。重复“加载 → 游玩 → 卸载”，回到相同场景和窗口布局比较多轮资源数量、估算字节与 pending worker。
资源 payload 估算不是显存驻留；进程内存包含编辑器和 CLR。一次增长不能证明泄漏，结合缓存和字体 atlas 复用解释。

需要断点时，先等 Console 报告编译与程序集重载成功；旧错误日志不会自动清空。元数据验证已初始化 .NET，无需先 Play。
附加支持 .NET 10 的外部 IDE 到 TomCatInut.exe，核对 Profiler 的 PID，再进入 Play 捕获 OnCreate。
使用同一次构建的 DLL/PDB，检查项目 `Library/ScriptAssemblies/Build/<build-id>/` 和 `Library/ScriptAssemblies/last-good.json`。
Editor 项目脚本使用 Release 配置但显式关闭 C# 优化；Player 默认正式构建启用优化，Development Build 关闭优化，两者均保留 portable PDB。
正式构建缓存位于 `Library/ScriptAssemblies/Production/` 下，不混用其 last-good 或符号。PDB 把项目根映射成 `.`，缺源码时映射回项目路径。
VS Code 可打开生成的 `Library/ScriptProject/TomCat.code-workspace`，安装 C# 扩展后选择 Attach to TomCat Editor；不要把生成工程当作用户源码维护。
Profiler 的 C# Debugger 页面不提供内置单步调试。停止 Play、等待脚本编译后再重启，不承诺运行中脚本热替换。
报告中区分观测、推断和未验证项；断点暂停期间的帧率不用于性能结论。
