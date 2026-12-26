---
name: tomcat-gameplay
description: 把 TomCat 输入、角色、脚本和游戏场景串联成可回放、可打包的玩法测试。
---

# TomCat 游戏玩法联调

先用 `automation_get_capabilities` 核对本次连接支持的工具。

1. 先确定目标玩家、角色和可观测结果。用 `component_get_schema` 查字段，在编辑态用 `component_configure` 一次修改一个组件。创建脚本后 `script_compile`，等待 current 且未 building 再挂载。

2. 用 `runtime_start` 进入隔离测试，按帧注入输入。结合 `runtime_get_actions`、`runtime_assert` 和 `runtime_get_world` 区分输入未触发、逻辑未执行与场景未激活。

3. 停止运行后保存场景，将启动场景排到启用列表第一位。纯脚本引用的资产要检查 AlwaysPackage 设置和打包后的加载结果。`build_player` 后验证产物，项目示例可参考 `Samples/PathVillage`。
