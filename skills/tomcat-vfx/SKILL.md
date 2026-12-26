---
name: tomcat-vfx
description: 创建、编译和在 TomCat Play 中试放 GPU 粒子图，排查不可见效果。
---

# TomCat 粒子图与特效

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 从 `asset_get_schema` 请求 `.tcvfx`。图的 Entry 要指向现有节点，保持 Id 唯一并检查 Links 的分支和循环。

2. 先 `asset_check_text` 解析并编译，再用 `asset_write_text` 导入并记录返回的 handle。`runtime_spawn_vfx` 接收 handle、世界空间 position 和可选十进制字符串 seed。

3. 优先使用原生特效接口 `vfx_graph_get`、`vfx_graph_edit`、`vfx_graph_compile`、`particle_system_configure` 与 `runtime_spawn_vfx`，固定 seed 后连续 `runtime_step` 与 `viewport_capture`/`runtime_capture` 验证粒子渲染效果。
