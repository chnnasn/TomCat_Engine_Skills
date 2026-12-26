---
name: tomcat-physics3d
description: 构建或检查 TomCat Jolt 刚体、碰撞体、物理资产及运行时射线命中。
---

# TomCat 3D 物理与射线

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 从 `TomCat.Rigidbody3D` 和 `TomCat.BoxCollider3D` 查询属性。检查 Size、Offset、IsTrigger 及碰撞层掩码，避免沿用 2D 组件字段。

2. `.tccollider` 与 `.tcphysics` 可以取得模板，后者要匹配骨架签名、骨骼路径和质量。用真实的模型、骨架句柄替换占位值。

3. 优先使用 `physics3d_configure_body`、`physics3d_configure_joint`、`physics3d_get_settings`、`physics3d_set_settings` 与 `physics_validate` 配置与校验 3D 物理；Play 模式下使用 `physics3d_raycast`、`physics3d_overlap`、`physics3d_sweep`（兼容 `runtime_raycast_3d`）及 `physics3d_debug_info` 调试碰撞与查询。
