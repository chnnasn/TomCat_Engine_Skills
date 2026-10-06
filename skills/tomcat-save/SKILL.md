---
name: tomcat-save
description: 实现或排查 TomCat 游戏存档槽、读写状态、备份恢复和业务数据版本。用于运行时进度与设置持久化，不用于保存编辑器场景。
---

# TomCat 游戏存档

## 原生自动化

`runtime_start` 将游戏数据隔离到 Library/Automation/<session>。`save_write`、`save_read`、`save_list`、`save_delete` 走原生存档容器；读取返回 hex 字节，可能恢复备份。普通 editor_play 仍使用真实游戏数据路径，测试应选择隔离入口。

原生自动化服务已随 PR #27 合并到 main `c6e415d3`（v0.6.0）；旧版 v0.6.0 发布包不一定包含服务，执行前查询 `automation_get_capabilities`。以下源码/界面术语用于理解引擎规则，不要求通过 Computer Use 执行。


## 依据与执行范围

基于 TomCat v0.6.0 / `c6e415d3`。先识别游戏项目；使用其他版本先核对引擎内 `Managed/TomCat.Managed/SaveData.cs`、`TomCat/src/TomCat/Save/SaveDataStore.cpp` 和 `PROJECT_SYSTEM.md`。
通过游戏 C# 与运行验证实施。MCP V1 的 scene_save 保存创作场景，不是游戏存档接口；没有 Play/Player 环境时只交付实现与待验证项。

## 数据与调用

- 在主线程脚本生命周期回调内调用 `SaveData`；运行环境必须已发布游戏数据目录，Edit 模式或任意后台线程不是有效调用上下文。
- 槽名限 1–64 个 ASCII 字母、数字、下划线或连字符，不能使用路径。单个载荷最多 16 MiB。
- 简单键值数据用 `SaveDocument`，支持 bool、64 位整数、有限 double 与 string；设定 `Version`，通过 `SaveData.Write(slot, document)` 保存。
- 自定义载荷用 `WriteBytes(slot, dataVersion, payload)` 与 `ReadBytes(slot)`。容器 SaveFormatVersion 当前为 1，业务 DataVersion 由游戏解释；引擎不会自动迁移业务字段。
- `ReadDocument(slot)` 对缺失槽返回 null，主备都损坏时抛异常。若需要区分恢复状态，先用 `ReadBytes` 检查 `Ok`、`RecoveredFromBackup`、`Missing`、`Corrupted`，再按载荷版本解码；不要把损坏、未知版本或解码失败都当作新游戏并覆盖。

例如在已运行的脚本回调中写入文档：

```csharp
var progress = new SaveDocument { Version = 1 };
progress.Set("bestScore", 120L);
SaveData.Write("progress", progress);
```

业务升级先读取版本，在内存中转换并校验字段，再写入新版本；遇到高于当前代码理解范围的版本保留存档并报告不兼容。需要回滚时保留独立副本，不把引擎的单代备份当作永久迁移历史。

## 原子写入与恢复

默认 Windows 存放于 `%LOCALAPPDATA%/TomCat/Games/<Company>/<Product>/Saves/`，以运行时实际游戏数据目录为准。修改公司/产品标识会影响定位，不能据此判断旧存档消失。
引擎同目录临时写入并原子替换，将先前校验通过的主文件轮换为 `<slot>.tcsav.bak`。主文件缺失或损坏会尝试备份，成功则修复主文件并返回 `RecoveredFromBackup`；读取因此可能修改磁盘，诊断用户损坏文件前先保留主备副本。
`ListSlots()` 包含损坏条目；`Exists` 不证明内容有效。`Delete(slot)` 同时删除主文件与备份，只在用户要求清除的目标槽上使用。
SHA-256 用于检测损坏，不提供加密或防作弊认证。玩家存档及备份不提交到源码仓库。

## 验证

使用独立测试槽或隔离的数据目录验证首次缺失、写后读取、重启恢复、旧业务版本、未来版本、主文件损坏恢复和主备同时损坏。损坏测试仅操作测试副本，不覆盖玩家进度。
参考 `Tests/SaveDataRegression/src/SaveDataRegression.cpp`、`Managed/TomCat.Managed.Regression/Program.cs` 及 `Samples/CoinRunner/Assets/Scripts/GameManager.cs`。
Windows 磁盘回归不能证明浏览器 MEMFS 跨刷新持久化；Web 项目还需核对宿主保存机制。
