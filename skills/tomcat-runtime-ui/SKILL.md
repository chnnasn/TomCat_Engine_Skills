---
name: tomcat-runtime-ui
description: 制作或调试 TomCat Canvas UI、虚拟列表、单行输入框、层级主题和参数本地化。用于游戏运行时界面与 C# UI 逻辑，不用于修改编辑器自身界面。
---

# TomCat Runtime UI

## 原生自动化

优先通过 `ui_create_canvas`、`ui_create_widget`、`ui_configure_layout`、`ui_configure_theme`、`ui_inspect_layout` 与 `component_configure` 创作与检查 UI，复杂列表/事件配置使用 `scene_get_archive`/`scene_set_archive`。用 `runtime_start`、`runtime_get_ui`、`runtime_step` 和 `runtime_assert` 验证键鼠、滚轮、Unicode 文字；`runtime_capture` 与 `viewport_capture` 返回画面截图。布局中心与 pointer 都是左上角游戏像素坐标，避免使用桌面点击。

先查询 `automation_get_capabilities`，只使用已连接编辑器支持的工具。地图控件先核对 TomCat.MapAnchor 的校准点，再检查 TomCat.UIMapView。固定帧输入使用游戏画面像素坐标。


## 依据与执行方式

基于 TomCat v1.0.0。使用其他版本先核对实现；先按任务读取引擎根目录下的
`docs/RUNTIME_UI_PRODUCT.zh-CN.md`、`Managed/TomCat.Managed/RuntimeUI.cs` 和
`TomCat/src/TomCat/Scene/RuntimeUIComponentDescriptors.cpp`；以当前版本 C# 签名和属性描述为准。
虚拟列表、IME、塑形和参数本地化另读 `docs/P1_PRODUCTION.md`、`Managed/TomCat.Managed/ComponentProxy.Generated.cs` 及 `Managed/TomCat.Managed/UIScrollView.Virtualization.cs`；旧 UI 产品文档没有覆盖这些新增能力。

## 构建与排查

- 在 Canvas 下配置 RectTransform 和 UIEventSystem。Inspector 的 Add Component → UI 添加组件；新版创建预设包括 Slider、Input Field、Scroll View。
- UISlider 配置 Minimum、Maximum、Value、Step 和 WholeNumbers；拖动捕获期间即使鼠标越界也应限制数值。聚焦后用方向键验证步长。
- UIScrollView 的 RectTransform 是视口，ContentSize 使用 Canvas 参考像素，Offset 从左上角计。可配合 UILayoutGroup 和普通子实体组成列表；验证父级裁剪及嵌套滚动到边缘时的传递。
- UIInputField 是单行 Unicode 输入；UIText 配置字体。验证只读、密码、粘贴过滤、字符上限、选择和删除、失焦释放输入及编辑时游戏输入屏蔽。
- UITheme 作用于自身及子树，最近的启用主题优先。ImageColor/TextColor 与已有颜色相乘，FontScale 缩放字号，非零 Font 替换字体；避免叠乘造成意外变暗。
- UILocalization 提供 Locale、FallbackLocale、Table；Table 是 YAML/JSON 的“语言 → 键 → 文本”，最多 65536 UTF-8 字节，拒绝重复键。UILocalizedText 和 UIText 放在同一实体，以 Key 查找。回退顺序为当前语言、回退语言、UIText.Text。

C# 属性访问示例（canvas、volumeEntity 是已有实体）：

```csharp
canvas.GetComponent<UILocalization>().Locale = "zh-CN";
float volume = volumeEntity.GetComponent<UISlider>().Value;
```

## 虚拟列表与参数本地化

大量数据使用 `UIScrollView.Virtualized=true`，设置 `VirtualItemCount`、`VirtualItemHeight`、`VirtualOverscan`。
只创建覆盖视口及预取行的固定子实体池，用 `FirstVisibleIndex` 或 `TryGetItemIndex(poolSlot, out itemIndex)` 绑定对应数据；索引变化时刷新文字、图片与点击回调的数据，不为每项创建实体。
当前只支持固定行高纵向列表，不假设支持可变行高测量；验证列表首尾、快速滚动、数据数量变化和旧回调不会指向之前的数据。

`UILocalizedText.Parameters` 使用 YAML/JSON 映射，最多 64 个参数、64 KiB。`count` 选择 `key.zero/one/two/few/many/other`，缺分类尝试 `.other`、基础 key 与 FallbackLocale；`{name}` 做字符串插值，`{value:number}` 按实际采用的 locale 格式化数字。无效参数回退作者文本。
例如 Table 中配置 `en: {coins.one: "{count:number} coin", coins.other: "{count:number} coins"}`，将 Key 设为 `coins`、Parameters 设为 `{count: 2}`。验证当前语言与回退语言的缺键、复数和数字格式。

## 文字与输入法

Windows 使用系统 ICU 处理字素边界、双向顺序、复数和数字格式；输入框按字素簇移动、删除及限制长度。
HarfBuzz 处理 OpenType 塑形，字体必须覆盖对应文字；字素簇须由同一回退字体覆盖，连字内部光标按字素均分，尚未使用 GDEF caret 表。
Windows IMM 将预编辑与提交分开，绘制预编辑下划线并按 viewport/framebuffer 缩放定位候选窗，失焦清除组合状态。
不能把 Windows 行为推广到 Web：非 Windows 双向算法有简化回退，构建通过不证明完整 ICU/IME 支持。

## 验证与限制

在 Game 视图验证 Tab/Shift+Tab 导航、射线阻挡、不同 DPI、中文/emoji 与字体回退，保存重载检查配置，停止 Play 后不要把运行时修改当作已保存。
分别验证组合附标、阿拉伯/印度文字、混合方向光标及选择高亮；当前为水平灰度轮廓字形，无彩色 emoji、竖排或逐段语言/特性编辑。主题不是独立资产，滚动列表无触摸惯性。
回归依据：`Tests/PhysicsRegression/src/RuntimeUIRegression.cpp` 和 `Tests/PhysicsRegression/src/PhysicsRegression.cpp`。真实中文/日文输入法、多显示器 DPI 与触摸键盘需单独实机验证，自动组合状态测试不能替代交互验收。
