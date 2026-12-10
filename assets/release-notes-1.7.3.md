### Fixed

- **Changes made in the panel are now saved.** Deleting a default, editing its value, toggling an
  entry on or off, flipping the “apply on new files” switch, or importing a preset pack could all
  be silently lost — the default you deleted came back after restarting Blender.
- Cause: Blender does not flag add-on preferences as modified, and it only writes the preference
  file on exit when that flag is set. The add-on now marks the preferences as modified after
  every change.

Updating is recommended for everyone on 1.7.2 or older.

---

### 修复

- **在面板里做的改动现在会真正保存了。** 之前删除默认值、修改值、启用/停用条目、
  切换「新建文件时自动应用」开关、导入预设包，这些改动重启 Blender 后都可能丢失——
  删掉的默认值会重新出现。
- 原因：Blender 不会把插件偏好标记为"已修改"，而它只在标记为已修改时才在退出时写盘。
  现在插件在每次改动后主动标记。

使用 1.7.2 或更早版本的用户建议更新。
