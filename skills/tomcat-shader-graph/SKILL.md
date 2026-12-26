---
name: tomcat-shader-graph
description: 创建 TomCat Shader Graph，检查节点连接、材质编译和双后端输出。
---

# TomCat 着色器节点图

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 用 `.tcshadergraph` 的默认 PBR 图保留输出节点，按 `TomCat/src/TomCat/Renderer/ShaderGraph.h` 核对节点端口、类型与纹理采样上限。

2. 先 `asset_check_text` 检查图编译，再保存。`.tcshadergraph` 在资产注册表属于 Other。需要独立材质时使用引擎 `ShaderGraphCompiler::ExportMaterialAssets` 导出 `.glsl` 与 `.tcmat`。

3. 优先使用原生 Shader Graph 接口：`shader_graph_create`、`shader_graph_get`、`shader_graph_edit`、`shader_graph_compile` 与 `shader_graph_export_material`，配合 `graphics_get_capabilities` 与 `viewport_capture` 验收双端渲染效果。
