---
name: tomcat-web
description: 在 TomCat 源码环境构建浏览器目标并验证 Web 编辑器生命周期和音频。
---

# TomCat 浏览器与 WebAssembly

1. 浏览器使用独立的 `tomcat.web.v1` RPC（现已扩展支持 `automation.discover`、`scene.validate` 与按稳定名称配置的 `component.configure`）。桌面 MCP 的本地 HTTP 服务不直接控制 Web 编辑器。先核对 `Web/README.zh-CN.md`、.NET 10 SDK、wasm-tools 和 CMake。

2. 按 `.github/workflows/web-managed.yml` 执行 `Scripts/Build-WebManaged.ps1`。出现 wasm-ld 缺失符号时核对 `Web/CMakeLists.txt` 的 TC_WEB_EDITOR_SOURCES 和托管链接归档。

3. 准备 `Web/tests` 锁定依赖和 Chromium 后，运行 `Scripts/Run-WebBrowserSmoke.ps1` 与 `node Web/tests/web-audio.cjs`。分别报告发布、浏览器生命周期和音频结果。
