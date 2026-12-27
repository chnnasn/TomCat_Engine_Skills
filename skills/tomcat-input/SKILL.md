---
name: tomcat-input
description: 配置 TomCat Input Actions、玩家槽位、手柄分配和断线重连，检查运行时动作值。
---

# TomCat 玩家输入与设备

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 从 `.tcinput` 模板或已有文件读出 map、action、binding 的稳定 ID。修改时保留这些 ID，避免重建绑定后旧覆盖失效。

2. 在 `TomCat.PlayerInput` 设置 Actions 资产句柄、DefaultMap 和 PlayerSlot。PlayerSlot 用整数 0 到 15，Actions 和 DefaultMap 用十进制字符串。脚本中为每位玩家保留一个 `new PlayerActions(owner)`，每帧先 `Update()` 再 `Get(moveActionId)`，销毁时 Dispose。单独配置组件不会创建动作实例。

3. 优先使用原生输入接口 `input_asset_get`、`input_action_upsert`、`input_binding_upsert` 维护 `.tcinput`。使用 `input_player_assign` 在场景中绑定玩家槽位，默认选择含目标设备绑定的第一个动作映射。保存场景，再用 `runtime_start`、`runtime_step` 与 `runtime_get_actions` 验证运行时动作值。
