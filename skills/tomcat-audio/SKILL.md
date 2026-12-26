---
name: tomcat-audio
description: 制作 TomCat 声音图和音频事件库，诊断播放、路由与资源引用。
---

# TomCat 声音图与事件

先用 `automation_get_capabilities` 核对本次连接支持的工具。 资产路径相对 Assets，改写前用 `asset_read_text` 获取原文作为 `expected_text`。

1. 先导入真实音频，用 `.tcsound` 和 audio_handle 请求 `asset_get_schema`。模板用同一个音频填充脚步示例，按实际素材替换 ClipHandle。

2. 检查 EventEntry 到 Output 的可达性，Clip 到 Output 使用 ClipRef。`.tcaudiobank` 的 Events 需要唯一 Key 和非零 GraphAssetHandle，GraphAssetHandle 在库内写精确 JSON 整数，在 MCP 顶层参数中用十进制字符串。核对事件键与图的 EventName，并在 `Managed/TomCat.Managed/GameplayAssets.cs` 检查 Play 返回的 voice 是否非零。仅由脚本引用的音频库需保留原导入设置并增加 AlwaysPackage=true。

3. 优先使用原生音频接口：`audio_get_status`、`audio_set_mixer`、`audio_sound_graph_create`、`audio_sound_graph_edit`、`audio_preview_play` 与 `audio_preview_stop`，配合 `asset_check_text` 验证声音图与混音状态。静音音频可以测试导入和连线，不能据此判断扬声器可听或空间化正确。
