---
name: tomcat-rendering
description: 诊断 TomCat Vulkan、OpenGL、MSAA、PBR 材质和 GPU 性能差异。
---

# TomCat 渲染后端与性能

先用 `automation_get_capabilities` 核对本次连接支持的工具。

1. 记录 `graphics_get_capabilities` 返回的 backend、device、max_samples、compute 和 gpu_timestamps。区分设备上限与当前渲染设置。

2. 同场景、同相机、同分辨率预热。使用 `profiler_set_recording`、`profiler_get_frames` 和 `profiler_export` 采集，再停止记录。无 GPU 时间戳时不将空数据当作零耗时。

3. 优先使用原生渲染接口：`rendering_get_settings`、`rendering_configure_environment`、`rendering_create_light`、`rendering_create_reflection_probe`、`rendering_bake_lightmap`、`rendering_validate` 与 `performance_analyze`，并结合 `viewport_capture`、`viewport_capture_depth`、`viewport_capture_normals` 对比灯光与构图。烘焙后用 `job_get_progress` 轮询，再用 `job_get_result` 核对图集页数和应用实例数。烘焙完成前修改场景可能使结果失效。
