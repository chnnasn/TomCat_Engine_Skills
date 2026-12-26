---
name: tomcat-ai
description: 编写或诊断 TomCat 守卫 AI、行为树、条件任务和感知逻辑。
---

# TomCat 行为树与决策

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 从 `.tcbt` 示例建立 Version 1 的 Root。Selector 和 Sequence 需要非空 Children，Task 和 Condition 仅作叶节点。每个节点都需非空 Key。

2. 保持深度不超过 32，节点不超过 2048。用 `asset_check_text` 预检后将 Key 映射至项目的实际 C# 回调。按 `Managed/TomCat.Managed/BehaviorTree.cs` 检查加载和 Runner 行为。

3. 优先使用原生 AI 接口 `ai_bt_create`、`ai_bt_edit_node`、`ai_bt_inspect`、`ai_blackboard_configure` 与 `ai_debug_inspect` 创建和调试行为树与黑板，再结合固定帧 `runtime_step` 与 `console_get_entries` 验证决策行为。
