---
name: tomcat-navigation
description: 查询 TomCat Recast 路径、检查不可达原因，配置区域门户和导航代理。
---

# TomCat 导航和跨区路径

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. `navigation_find_path` 接收世界空间 start 和 end 三维数组，临时烘焙当前场景的有效非触发 BoxCollider3D，排除动态刚体。先在已知静态地面测试。

2. 只在 status 为 complete 时按 corners 到达终点。部分路径检查障碍物和起终点高度，烘焙失败检查地面尺寸和栅格上限。

3. 使用 `navigation_bake`（支持自定义代理参数和 `async` 异步任务）、`navigation_get_info`、`navigation_validate` 与 `navigation_configure_agent` 管理导航网格和 `.tcnav` 门户，再配合 `navigation_find_path` 验证可达性。
