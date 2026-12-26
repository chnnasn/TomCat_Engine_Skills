---
name: tomcat-data-assets
description: 创建或修改 TomCat .tcdata ScriptableObject，处理数据草稿和外部改动冲突。
---

# TomCat 数据资产

先用 `automation_get_capabilities` 核对本次连接支持的工具。

1. 用 `.tcdata` 模板起步并核对目标 C# 类型和字段。修改已有文档时用 `asset_read_text` 保留原文、$type 和未知字段，不把大整数转为浮点。

2. `asset_check_text` 校验草稿，`asset_write_text` 以原始内容传 expected_text。若返回 ASSET_CHANGED，重新读取并合并差异，禁止直接覆盖最新内容。

3. 优先使用原生数据资产接口：`data_asset_list_types`、`data_asset_create`、`data_asset_get`、`data_asset_set_fields`、`data_asset_get_references` 与 `asset_find_references`，读取保存结果并核对 `$type` 和引用句柄，再用项目脚本验证加载。
