---
name: tomcat-terrain
description: 检查 TomCat TCS2 地形采样、区块边界、地形 LOD 和物理碰撞。
---

# TomCat 地形与碰撞

先用 `automation_get_capabilities` 核对本次连接支持的工具。

1. 从 `TomCat.Terrain` 的 Data 解析地形网格，核对同目录 `.tcterrain2/manifest.tcs2`。`terrain_sample` 读取磁盘版本，先确认用户是否保存了编辑中的笔刷。

2. 用局部 x、z 在相邻块边界两侧采样，比较 height、spacing 和 tiles。稀疏地形的缺块不能按零高度处理。

3. 将采样点变换到世界坐标后用 `runtime_raycast_3d` 向下验证，排除其他网格遮挡。优先使用原生地形接口：`terrain_create`、`terrain_get_info`、`terrain_sculpt`（raise/lower/smooth/set_height/flatten）、`terrain_paint_layer`、`terrain_set_holes`、`terrain_grade_road`、`terrain_manage_chunks` 与 `terrain_configure_layers`，无需依赖手工编辑器笔刷。
