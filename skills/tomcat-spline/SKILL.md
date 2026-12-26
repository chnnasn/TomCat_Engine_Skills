---
name: tomcat-spline
description: 编辑 TomCat 样条路径、采样弧长和测试角色沿线移动。
---

# TomCat 样条与跟随

先用 `automation_get_capabilities` 核对本次连接支持的工具。

1. 先添加 `TomCat.SplinePath`。`spline_set_points` 会替换全部局部坐标并重设 Roll，三次曲线会自动重算切线。需要闭环时先设 Closed=true，开放路径只用 Loop 会跳回起点。操作保留标记，定制切线需先备份。传入 2 到 1024 个点。

2. 用 `spline_sample` 传 distance=0 取得总长度，再按世界距离采样中点和终点。改线后重新检查事件距离及标记位置。

3. 给跟随实体配置 `TomCat.SplineFollower` 的 SplineEntity、Speed 和 Loop。希望从启动时移动则保存 AutoMove=true。Play 中向 `runtime_set_spline_following` 传跟随者 ID 和 enabled=true 会按当前位置重算起距，推进帧后读 Transform。编辑态可用 `history_undo` 撤回整条点集修改。
