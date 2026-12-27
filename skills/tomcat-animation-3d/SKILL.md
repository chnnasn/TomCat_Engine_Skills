---
name: tomcat-animation-3d
description: 配置 TomCat 3D 角色动画、骨骼重定向、Montage 和移动姿态匹配。二维精灵使用 tomcat-animation。
---

# TomCat 骨骼动画与蒙太奇

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 先用 `asset_import` 注册模型，再用 `asset_validate` 完成导入，从返回的 sub_assets 中选择 Skeleton 和 SkeletalClip。`.tcmontage` 的 Segment 要引用剪辑子句柄，不能用模型句柄替代。时间轴每秒 60000 ticks，片段裁剪后再计算 section 起点。

2. 用 `asset_check_text` 校验已有剪辑生成的文档。通过 `component_configure` 设置 `TomCat.Animator3D` 的 `Playing`、`Loop`、`Speed`，先回读 AvatarMapping 再调整重定向。

3. 固定帧推进并读 Transform 验证根运动。原生 3D 骨骼动画接口提供 `avatar_guess`、`avatar_validate`、`avatar_set_ik_goal`、`montage_create`、`montage_edit`、`animator_3d_configure` 与 `animator_3d_control`。`.tcmotiondb` 需非空 Poses，实际匹配按 `Managed/TomCat.Managed/GameplaySimulation.cs` 验收。
