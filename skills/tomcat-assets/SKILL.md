---
name: tomcat-assets
description: 处理 TomCat 资源导入、文件拖放、纹理压缩、音频格式和 Sprite Atlas 切片及稳定引用。用于 Project 资源工作流与导入问题。
---

# TomCat Assets 与 Sprite Atlas

## 原生自动化

使用 `asset_list`、`asset_import`、`asset_validate`、`asset_set_import_settings`、`asset_move`、`asset_delete` 和文本资产接口。二进制源可先用文件工具写入项目 Assets，再导入；不要手写或覆盖 .tcmeta 身份。`asset_create_directory` 的父目录须存在；删除会拒绝仍被引用的资源。

原生自动化服务已随 PR #27 合并到 main `c6e415d3`（v0.6.0）；旧版 v0.6.0 发布包不一定包含服务，执行前查询 `automation_get_capabilities`。以下源码/界面术语用于理解引擎规则，不要求通过 Computer Use 执行。


## 依据与执行方式

基于 TomCat v0.6.0 / `c6e415d3`。使用其他版本先核对实现；引擎根目录下的
`Editor/TomCatInut/src/panels/ContentBrowserAssetInspector.inl`、
`Editor/TomCatInut/src/panels/ContentBrowserPanel.cpp` 和 `docs/EDITOR_UX_REWORK.md` 是依据。
格式与压缩另读 `PROJECT_SYSTEM.md`、`docs/P1_PRODUCTION.md` 和 `TomCat/src/TomCat/Asset/TextureArtifact.cpp`。
有 UI 工具时从实际界面操作，否则给出步骤或基于源码处理明确的开发任务。不要把场景保存当成导入设置 Apply。

## Project 与导入

在 Project 搜索并选中资源，主 Inspector 显示资源信息；选中后面板不变先检查 Inspector 是否锁定。
编辑 Assets 下的资源；Packages 在 Inspector 中只读，需要修改时先确定用户要创建项目副本还是维护引擎包。
导入属性先修改草稿，再 Apply 发布，Revert 放弃草稿。遇到外部修改冲突先重新检查磁盘与草稿，不覆盖未知新内容。
图片可显示真实缩略图；音频/字体/Mesh/Material/Shader 信息不代表提供完整波形、字形、3D 或节点编辑器。

Windows 可把资源管理器文件/目录拖入 Project，复制到当前目录或落点文件夹；项目内拖动默认移动，Ctrl 拖动复制。
同名复制自动编号，副本不复制 `.tcmeta` UUID，已有引用仍指向原资源；移动后核对引用，复制后不要默认引用已切换。符号链接及重解析目录不参与导入。
列表与缩略图来自缓存，缩略图最高 512×512 不代表源图被缩小；操作后重新选择并核对导入结果。

## 纹理与音频产物

- 纹理增加二进制 PNM/PPM/PGM 输入。compression 可用 Auto、RGBA8、BC1、BC3、BC5、ASTC4x4、ETC2RGBA8；BC1 要求不透明，BC5 要求 Linear。法线图使用 Linear，图集布局须与颜色图一致。
- Auto 随 cook 平台选择：Windows x64 用 BC3，Android 用 ETC2RGBA8，iOS 用 ASTC4x4，其他用 RGBA8。压缩产物支持不代表已提供对应移动 Player；GPU 不支持时会逐 mip 解码到 RGBA8，应在目标设备检查内存与上传开销。
- ASTC 当前限 4×4 LDR，ETC2 当前为 RGBA8。验收真实 mip 与目标设备结果，不从格式名称推断 HDR、其他块尺寸或原生上传支持。
- WAV 与 OGG/Vorbis（`.ogg` / `.oga`）导入后统一为 PCM16 WAV 产物。支持单/双声道，编码源最多 256 MiB、解码 PCM 最多 512 MiB；Player 流式读取 PCM，不是包内实时 Vorbis 解压。
- `.tcmeta` 和导入产物容器当前均为 v2。旧 sidecar 不自动改写；可重建的旧缓存由正常导入流程生成，不通过重写 UUID 或只提高版本号修复。

## Sprite Atlas

在适用图片的 Project 右键使用 Sprite Atlas Tools...；菜单可用性取决于所选资源。
检查 Rect、Pivot、Pixels Per Unit、Border 和 Stable ID。修改切片名称应保留 Stable ID，保持引用 AssetHandle 稳定；不要按列表序号重新生成身份。
预览支持缩放和拖动切片，Shift 调整大小、Alt 调整枢轴。自动切片/打包前检查已有 Sprite 被动画、Tilemap 或实体引用的情况，再审阅结果并应用。
按实际界面字段选择透明区域或网格切片、打包及 TGA 导出，不猜测工具参数或未读过的元数据格式。

## 验证

重新选择资源并核对导入结果；在 SpriteRenderer 与相关动画/Tilemap 中验证边界、枢轴、尺寸和旧引用。
保存重载后检查子资源身份是否保持。如任务包含 Player 输出，再通过项目既有 Cook/构建流程验证载荷；仅预览成功不足以证明打包成功。
脚本生成资源时先读取当前 codec/importer，保留元数据身份，不直接复制猜测的 Unity 格式。
