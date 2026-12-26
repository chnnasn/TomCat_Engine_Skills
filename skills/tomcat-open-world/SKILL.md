---
name: tomcat-open-world
description: 排查 TomCat 世界分区、HLOD、植被规则、场景实例和世界原点偏移。
---

# TomCat 开放世界与植被

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 核对 `TomCat.DistantProxy`、`TomCat.Foliage` 和 `TomCat.SceneInstanceAnchor`，从 `component_get_schema` 获取可写字段。区分 HLOD 代理、场景加载和同一场景多实例。

2. 用 `.tcpcg` 模板调整 Seed、Side、CellSize、Prototypes 和 MinNormalY。校验并保存规则后，在引擎植被工具中预览增删数量再烘焙。

3. 沿相同路线记录 `runtime_get_world` 的 instances、origin 和 time，配合 `runtime_scene_status` 和逐帧截图检查进出区块。原生接口支持 `world_partition_create`、`world_partition_get_info`、`world_partition_set_cell`、`foliage_paint`、`foliage_erase`、`foliage_get_info`、`pcg_bake` 以及支持异步任务的 `hlod_bake`（配合 `job_get_status` / `job_get_result`）。
