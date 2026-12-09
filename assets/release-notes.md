Blender 没有「把某个值设为以后所有新数据的默认值」的通用机制。
这个扩展补上了它：**右键任意可写属性 → 保存为默认值**，之后新建的同类数据会自动套用。

Blender has no generic way to make a value the default for everything created later.
This add-on adds one: **right-click any writable property → Save as Default**, and new data-blocks pick it up automatically.

---

## 功能 / Features

- **支持 39 种数据类型**：材质、物体、灯光、相机、网格、集合、场景、世界、曲线、骨架……
  **39 data types**: materials, objects, lights, cameras, meshes, collections, scenes, worlds…
- **支持节点插槽**，例如 原理化 BSDF › 金属度。节点改名、切换界面语言后仍然有效
  **Node sockets** (e.g. Principled BSDF › Metallic), surviving node renames and UI language changes
- **偏好面板按类型分组**，可直接改值、启用/停用、删除
  Grouped panel with inline editing, per-entry enable/disable and delete
- **预设包**：把全部默认值导出成 JSON，导入时识别冲突并让你选择「覆盖 / 跳过冲突项 / 终止」
  **Preset packs**: export every default to JSON, import with conflict detection and a three-way choice
- **可选**：新建工程时自动套用到该工程里已有的数据
  Optional: apply defaults to the data already in a newly created file
- **打开已有的 .blend 永远不会被改动**
  Opening an existing .blend is never modified
- **界面中英双语**，跟随 Blender 语言设置
  Bilingual UI (Chinese / English), following Blender's language

## 安装 / Install

需要 **Blender 5.3 或更新版本**。
Requires **Blender 5.3 or newer**.

`编辑 ▸ 偏好设置 ▸ 获取扩展 ▸ 从磁盘安装…`，选择下载的 zip 后启用。
`Edit ▸ Preferences ▸ Get Extensions ▸ Install from Disk…`, pick the zip, then enable it.

## 已知限制 / Limitations

- 仅支持 Blender 5.3+（依赖 5.x 的属性上下文定位） / Blender 5.3+ only
- 数组属性最多 4 个分量 / Array properties up to 4 components
- 修改器、骨骼这类子结构属性可以保存，但只有目标数据存在同名结构时才会生效
  Modifier/bone sub-structure defaults only apply when the target has a matching structure

## 许可 / License

GPL-3.0-or-later
