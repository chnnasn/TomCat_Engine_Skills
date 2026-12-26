---
name: tomcat-timeline
description: 制作 TomCat Timeline、虚拟相机切换、角色和音频轨道，排查预览与 Play 差异。
---

# TomCat 时间轴和过场

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 用 `asset_get_schema` 获取 `.tctimeline` 示例，区分 DurationTicks 与 DisplayRate。先建立 Slots，再写 Tracks，轨道引用对应的槽。

2. 对草稿用 `asset_check_text`，保存后把句柄写入 `TomCat.TimelineDirector` 的 `Timeline`。从实体回读 `Bindings` 的序列化文本，按现有格式绑定场景实体。

3. 检查 `PlayOnStart`、`Loop` 和 `Priority`。优先使用原生接口 `timeline_create`、`timeline_add_track`、`timeline_add_clip`、`timeline_bind_entity` 与 `timeline_control`，并在相机切换前后使用 `runtime_step`、`runtime_capture` 或 `viewport_capture` 验证画面。
