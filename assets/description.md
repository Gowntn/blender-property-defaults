Blender has no generic way to say "every new material should use Displacement and Bump".
This add-on adds one: right-click any writable property, save its current value as a default,
and every new data-block of that type picks it up automatically.

Blender 没有「把某个值设为以后所有新数据的默认值」的通用机制。这个扩展补上了它：
在任意可写属性上右键，把当前值存为默认值，之后新建的同类数据会自动套用。

## Install / 安装

**Blender 5.3 or newer** — `Preferences ▸ Get Extensions` → search **Property Defaults** → **Install**.
The settings panel is at `Preferences ▸ Add-ons ▸ Property Defaults`.

**需要 Blender 5.3 或更新版本** — `偏好设置 ▸ 获取扩展` → 搜索 **Property Defaults** → **安装**。
设置面板在 `偏好设置 ▸ 插件 ▸ 属性默认值`。

## Quick start / 快速上手

- Right-click any property → **Save as Default** — 在任意属性上右键 → **保存为默认值**
- Create a new material, light or object; it already uses that value — 新建材质、灯光或物体，它已经用上了这个值
- Everything is managed in the preferences panel — 所有条目都在偏好面板里统一管理

## Features / 功能

- **39 data-block types**: materials, objects, lights, cameras, meshes, scenes, worlds… —
  支持 **39 种数据块类型**：材质、物体、灯光、相机、网格、集合、场景、世界……
- **Node sockets**, e.g. Principled BSDF › Metallic; survives node renames and UI language changes —
  支持**节点插槽**（如 原理化 BSDF › 金属度），节点改名、切换界面语言后仍然有效
- **Grouped panel** with inline value editing, per-entry enable/disable and delete —
  偏好面板按类型分组，可直接改值、启用/停用、删除
- **Preset packs**: export all defaults to JSON, import with a conflict prompt (overwrite / skip / abort) —
  **预设包**：导出为 JSON，导入时识别冲突并让你选择「覆盖 / 跳过冲突项 / 终止」
- **Optional auto-apply** to the data already present in a newly created file —
  可选：新建文件时自动套用到该文件里已有的数据
- **Existing files are never touched**: opening an existing .blend changes nothing —
  **打开已有的 .blend 永远不会被改动**
- **Bilingual UI** (English / Chinese), follows Blender's language —
  **界面中英双语**，跟随 Blender 语言设置

## Requirements / 要求

- Blender 5.3 or newer — Blender 5.3 或更新版本
- No extra dependencies and no network access; settings live in your Blender preferences —
  无额外依赖、不联网，设置保存在 Blender 偏好里

## Limitations / 已知限制

- Blender 5.3+ only, as it relies on the property context added in 5.x —
  仅支持 Blender 5.3+（依赖 5.x 的属性上下文）
- Array properties are supported up to 4 components — 数组属性最多 4 个分量
- Sub-structure defaults (modifier / bone settings) only apply when the target already has a matching structure —
  修改器、骨骼这类子结构默认值，只有目标已存在同名结构时才会生效

## Links / 链接

- Source code and issue tracker — 源码与问题反馈：
  https://github.com/Gowntn/blender-property-defaults
