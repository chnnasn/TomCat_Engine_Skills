---
name: tomcat-scene-streaming
description: 实现或排查 TomCat C# 异步场景加载、激活屏障、Additive 叠加、显式卸载及持久对象。用于过场加载、地图分区和跨场景管理器。
---

# TomCat Scene Streaming

## 原生自动化

使用 `build_set_scenes` 注册场景，再通过 `runtime_scene_load`、`runtime_scene_status`、`runtime_scene_activation`、`runtime_scene_unload`、`runtime_scene_cancel` 控制实际 SceneManager。确定性测试调用 `runtime_step` 推进激活，轮询需设超时；异步 IO 完成时间不保证固定帧数。

原生自动化服务已随 PR #27 合并到 main `c6e415d3`（v0.6.0）；旧版 v0.6.0 发布包不一定包含服务，执行前查询 `automation_get_capabilities`。以下源码/界面术语用于理解引擎规则，不要求通过 Computer Use 执行。


## 依据与入口

基于 TomCat v0.6.0 / `c6e415d3`。使用其他版本先核对实现；路径相对引擎根目录：
`Managed/TomCat.Managed/SceneManager.cs` 是签名依据，`docs/SCENE_STREAMING.zh-CN.md` 说明生命周期和失败恢复。
分帧加载以 `docs/P1_PRODUCTION.md` 和 `TomCat/src/TomCat/Scene/SceneManager.cpp` 为准，旧说明未覆盖新增阶段。
这是项目 C# 开发与运行验证 Skill。MCP V1 无加载/卸载场景工具；不要把 scene_save 或 entity_create 当成加载接口。
新版 Editor 的 Runtime Scenes 面板可用于 Play 中观察和手动控制；没有 UI 工具时提供操作步骤，不声称已点击。

## 实现规则

- 目标场景必须在 Build Settings 已启用列表中；整数 buildIndex 是过滤禁用项后的索引，不能照抄资源列表序号。
- `SceneManager.LoadSceneAsync(target, SceneLoadMode.Additive)` 返回 bool，true 只代表接受请求。它不是 Task 或 Unity AsyncOperation；通过 LoadState、LoadProgress、LastError 轮询，不能 await 返回值或忙等待阻塞主线程。
- Loading 控制器先把 AllowSceneActivation 设为 false，再提交加载。异步读取/解析后进入 Decoding（0.8），组件恢复及层级验证在主线程分帧推进；Ready（0.9）受激活屏障控制。需要切换时设回 true，等待 Completed 和 LoadedScenes 确认。
- 单场景异步替换还会进入 Activating（0.95），分阶段启动物理、音频、动画/UI 与脚本生命周期，期间新场景游戏更新暂停。进度是阶段值，不是剩余时间估计。处理 Failed/Cancelled，并在退出流程恢复开关；该开关也影响同步请求。
- 同时只允许一个未结束异步加载。提交激活前可用 CancelPendingLoad；进入 Activating 后不能取消回旧场景，若要中断需停止运行。激活前原场景继续运行；启动失败尝试恢复旧场景，仍需检查 LastError 与实际状态。
- Additive 不自动改变 ActiveScene。场景提交后按需要调用 SetActiveScene(target)，决定新建根对象默认归属。
- UnloadScene(target) 同样是帧末请求，不允许卸载最后一个场景。LoadedScenes 是已提交资产快照。
- DontDestroyOnLoad(root) 只允许根实体，保留当前子树及脚本状态。SetPersistent(root, false) 将子树归属当前活动场景；不要通过复制来模拟持久对象。

## 生命周期和验证

叠加场景共用 ECS、物理、音频、输入与脚本会话；用 Camera.Primary 明确主相机。相同资产不能重复叠加。
合入会重映射实体/脚本附件标识，不硬编码源场景 UUID。卸载后的旧引用先检查 IsAlive；跨场景子对象脱离被卸载父级时保留世界变换。
验证接受/拒绝请求、Ready 屏障、取消、失败 LastError、重复叠加拒绝、卸载范围、持久对象 OnCreate 不重复执行及 Play 停止。
后台处理读取、摘要验证与 YAML 解析；主线程增量解码完成前不发布部分实体。资源/GPU/脚本工作仍可能导致卡顿；Additive 和持久实体合并仍有原子事务。
原生 C++ `SetActivationBudget({64, 2.0})` 设置工作单元/毫秒软预算，`GetActivationStatistics()` 提供统计；当前 C# SceneManager 未暴露这两个方法，不编造托管调用。
软预算只在工作单元边界让出，单个组件、物理构建、用户回调或驱动上传可能超时，不能承诺每帧低于 2 ms。卸载不强制清空共享资产缓存。
回归参考：`Tests/PhysicsRegression/src/SceneManagerRegression.h`。
