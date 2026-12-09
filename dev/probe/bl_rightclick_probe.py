# -*- coding: utf-8 -*-
"""
右键默认值 探针 v0.1  (Blender 5.3)

目的：只验证一件事 ——
    往按钮的右键菜单（UI_MT_button_context_menu）里追加一个自定义项后，
    这个项被点击时，还能不能拿到「被右键的那个属性」的 RNA 路径。

不实现任何真实功能，只收集诊断信息，并写入文本文件。

用法：
    Edit > Preferences > Add-ons > 右上角下拉 > Install from Disk... 选中本文件
    勾选启用后，在任意属性上右键，菜单里会多出一项「【探针】存为默认值」
    点它，然后把结果文件（路径见控制台提示）发回来。
"""

bl_info = {
    "name": "Right-Click Default Probe (右键默认值探针)",
    "author": "DSH",
    "version": (0, 1, 0),
    "blender": (5, 3, 0),
    "location": "任意属性按钮的右键菜单",
    "description": "探针：验证往按钮右键菜单注入自定义项时能否拿到被右键属性的数据路径",
    "category": "Development",
}

import os
import re
import tempfile
import traceback

import bpy

# 优先写进工作区，方便直接用外部工具读取；失败则退回系统临时目录
_WORKSPACE_DIR = r"D:\AIGC测试文件夹\deepseek-harness工作区"
_REPORT_NAME = "blender_probe_result.txt"

# bpy.data 的集合名 -> RNA 类型名，用于把绝对路径反推成 (类型, 属性名) 模板
_COLLECTION_TO_TYPE = {
    "materials": "Material",
    "objects": "Object",
    "scenes": "Scene",
    "meshes": "Mesh",
    "worlds": "World",
    "lights": "Light",
    "cameras": "Camera",
    "collections": "Collection",
    "node_groups": "NodeTree",
    "textures": "Texture",
    "images": "Image",
    "curves": "Curve",
    "armatures": "Armature",
}

_DATA_PATH_RE = re.compile(
    r'^bpy\.data\.([A-Za-z_]\w*)\[("[^"]*"|\'[^\']*\')\]\.([A-Za-z_][\w\.\[\]"]*)$'
)


def _report_paths():
    return (
        os.path.join(_WORKSPACE_DIR, _REPORT_NAME),
        os.path.join(tempfile.gettempdir(), _REPORT_NAME),
    )


def _write_report(text):
    """把诊断文本写到第一个能写的路径，返回实际写入的路径。"""
    for path in _report_paths():
        try:
            parent = os.path.dirname(path)
            if parent and not os.path.isdir(parent):
                continue
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            print("[RIGHTCLICK_PROBE] 报告已写入: %s" % path)
            return path
        except Exception:
            traceback.print_exc()
    print("[RIGHTCLICK_PROBE] 无法写文件，报告内容如下:\n%s" % text)
    return None


def _parse_data_path(path):
    """把 bpy.data.materials["X"].displacement_method 解析成 (类型名, 属性路径)。"""
    match = _DATA_PATH_RE.match(path or "")
    if not match:
        return None, None
    collection, _idname, prop_path = match.groups()
    return _COLLECTION_TO_TYPE.get(collection), prop_path


class PROBE_OT_right_click_default(bpy.types.Operator):
    """探针：点一下就把诊断信息写成文件"""

    bl_idname = "probe.right_click_default"
    bl_label = "【探针】存为默认值"
    bl_description = "探针项：点击后收集诊断信息并写入文件，不修改任何数据"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        lines = ["=== RIGHT CLICK PROBE RESULT ===",
                 "blender = %s" % bpy.app.version_string,
                 "python  = %s" % __import__("sys").version.split()[0],
                 ""]

        # --- [1] 菜单项被调用时，context 里有没有能定位「被右键按钮」的成员
        ctx_names = [n for n in dir(context) if not n.startswith("_")]
        hits = [n for n in ctx_names
                if "button" in n.lower() or "hover" in n.lower() or "prop" in n.lower()]
        lines.append("[1] context 中与 button/hover/prop 相关的成员: %r" % (hits,))
        lines.append("[1b] context 成员总数: %d" % len(ctx_names))
        lines.append("[1c] context 全部成员: %r" % (ctx_names,))
        lines.append("")

        # --- [1d] Blender 5.x 多出来的 context.property：
        #     如果它就是「鼠标下按钮对应的属性」，那这是最干净的定位方式。
        holder = getattr(context, "property", None)
        lines.append("[1d] context.property = %r (%s)"
                     % (holder, type(holder).__name__))
        if holder is not None:
            lines.append("     dir = %r"
                         % [n for n in dir(holder) if not n.startswith("_")])
            for name in ("identifier", "name", "description", "type", "subtype",
                         "array_length", "is_readonly", "is_required"):
                if hasattr(holder, name):
                    try:
                        lines.append("     %s = %r" % (name, getattr(holder, name)))
                    except Exception as exc:
                        lines.append("     %s -> ERROR %s" % (name, exc))
            try:
                lines.append("     bl_rna.identifier = %r"
                             % holder.bl_rna.identifier)
            except Exception:
                pass
            for call in ("path_from_id", "as_pointer"):
                if hasattr(holder, call):
                    try:
                        lines.append("     %s() = %r"
                                     % (call, getattr(holder, call)()))
                    except Exception as exc:
                        lines.append("     %s() -> ERROR %s: %s"
                                     % (call, type(exc).__name__, exc))
        lines.append("")

        # --- [2] 关键：按钮上下文是否仍然有效
        #     内置「复制数据路径」本质就是一个依赖按钮上下文的 operator。
        #     它的 poll 通过，说明我们的自定义菜单项继承了相同的 context。
        lines.append("[2] bpy.ops.ui.copy_data_path_button 调用结果:")
        for full_path in (True, False):
            try:
                ret = bpy.ops.ui.copy_data_path_button(full_path=full_path)
                lines.append("    full_path=%-5s -> %r" % (full_path, ret))
            except Exception as exc:
                lines.append("    full_path=%-5s -> ERROR %s: %s"
                             % (full_path, type(exc).__name__, exc))
        # poll 单独测：能通过说明「按钮上下文」确实还在
        for op_name in ("copy_data_path_button", "reset_default_button"):
            try:
                lines.append("    %s.poll() = %r"
                             % (op_name, getattr(bpy.ops.ui, op_name).poll()))
            except Exception as exc:
                lines.append("    %s.poll() -> ERROR %s: %s"
                             % (op_name, type(exc).__name__, exc))
        lines.append("")

        # --- [3] 读剪贴板：路径是否被送到了剪贴板
        clip = None
        try:
            clip = context.window_manager.clipboard
        except Exception as exc:
            lines.append("[3] 读剪贴板失败 %s: %s" % (type(exc).__name__, exc))
        lines.append("[3] window_manager.clipboard = %r" % (clip,))
        lines.append("")

        # --- [4] 用路径反查值，验证 eval 读写闭环
        if isinstance(clip, str) and clip.startswith("bpy."):
            try:
                value = eval(clip, {"bpy": bpy})  # noqa: S307 - 探针用途，仅读
                lines.append("[4] eval 读取成功: %s" % clip)
                lines.append("    当前值 = %r (%s)" % (value, type(value).__name__))
            except Exception as exc:
                lines.append("[4] eval 读取失败 %s: %s" % (type(exc).__name__, exc))
                value = None

            id_type, prop_path = _parse_data_path(clip)
            lines.append("[4b] 反推模板: id_type=%r, prop=%r" % (id_type, prop_path))

            # 反查该属性的 RNA 信息：是否可写、是否枚举、枚举项有哪些
            if id_type and hasattr(bpy.types, id_type):
                rna_prop = bpy.types.__getattribute__(id_type).bl_rna.properties.get(prop_path)
                if rna_prop is None:
                    lines.append("[4c] RNA 属性未找到（可能在子结构里，暂不支持）")
                else:
                    lines.append("[4c] rna type=%s, readonly=%s"
                                 % (rna_prop.type, rna_prop.is_readonly))
                    if rna_prop.type == "ENUM":
                        lines.append("     枚举项 = %r"
                                     % [(i.identifier, i.name) for i in rna_prop.enum_items])
        else:
            lines.append("[4] 剪贴板里没有可用的 bpy.data 路径，无法验证 eval 闭环")
        lines.append("")

        lines.append("=== END ===")
        text = "\n".join(lines)

        written = _write_report(text)
        # 同时塞进一个文本数据块，方便在 Blender 内部直接看
        try:
            block = bpy.data.texts.get("rightclick_probe_result")
            if block is None:
                block = bpy.data.texts.new("rightclick_probe_result")
            block.clear()
            block.write(text)
        except Exception:
            traceback.print_exc()

        self.report({"INFO"}, "探针结果已写入: %s" % (written or "控制台"))
        return {"FINISHED"}


def _draw_button_context_probe(self, context):
    """追加到按钮右键菜单末尾。"""
    layout = self.layout
    layout.separator()
    layout.operator("probe.right_click_default", icon="PRESET")


_classes = (PROBE_OT_right_click_default,)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)

    menu = getattr(bpy.types, "UI_MT_button_context_menu", None)
    if menu is None:
        print("[RIGHTCLICK_PROBE] 未找到 UI_MT_button_context_menu，注入不可用")
        return
    menu.append(_draw_button_context_probe)
    print("[RIGHTCLICK_PROBE] 已注入按钮右键菜单")


def unregister():
    menu = getattr(bpy.types, "UI_MT_button_context_menu", None)
    if menu is not None:
        try:
            menu.remove(_draw_button_context_probe)
        except Exception:
            traceback.print_exc()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
