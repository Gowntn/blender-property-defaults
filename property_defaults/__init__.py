# -*- coding: utf-8 -*-
"""
属性默认值 (Property Defaults) — Blender 5.3 插件

功能：
    在任意可写属性上右键 → 「保存为默认值」，之后新建的同类型数据
    （新材质、新灯光、新物体……）会自动套用这个值。
    偏好设置里按数据类型分组列出所有默认值，可改值、删除、手动套用到现有数据，
    重启后保留。

设计要点：
    * 定位属性用 Blender 5.x 的 context.property，它是三元组
      (数据块, 属性路径, 数组下标)，直接给出被右键的属性，无需剪贴板或 monkey patch。
    * 支持两类目标：
        1) 数据块的直接属性，如 Material.displacement_method；
        2) 节点插槽这类子结构，如 Principle BSDF 的金属度。后者额外记录
           节点类型 + 插槽标识，节点改名或换语言也能重新找到。
    * 已存在的数据默认不被改动，只对 handler 检测到的新建数据生效；
      打开文件时自动应用是可选项（默认关闭）。
    * 去重用 as_pointer()，改名不会被误判为新建。
    * 界面里的类型名/属性名/枚举名都实时走 pgettext，跟随界面语言。
"""

# 扩展格式下 Blender 会删掉模块里的 bl_info（改用 blender_manifest.toml），
# 所以这里不用 bl_info，版本/作者用模块常量，运行期引用才安全。
_ADDON_VERSION = (1, 7, 3)
_ADDON_AUTHOR = "Gowntn"
_ADDON_NAME = "Property Defaults"

import datetime
import json
import os
import re

import bpy
from bpy.app.handlers import persistent
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    StringProperty,
)
from bpy_extras.io_utils import ExportHelper, ImportHelper

# 单文件插件时 __package__ 为空，回退到模块名
ADDON_ID = __package__ or __name__


# --------------------------------------------------------------------------
# 双语：源码里写中文，英文界面下经这张表翻译
# --------------------------------------------------------------------------

def _is_zh():
    locale = (getattr(bpy.app.translations, "locale", "") or "").lower()
    return locale.startswith("zh")


_EN = {
    "    …… 还有 %d 条": "    … and %d more",
    "-1 表示整体或标量": "-1 means the whole vector or a scalar",
    "RNA 属性名或子结构路径": "RNA property name or sub-structure path",
    "[属性默认值] 初始化延后处理": "[Property Defaults] initialization deferred",
    "[属性默认值] 多次重试后仍无法初始化，插件不会自动生效":
        "[Property Defaults] could not initialize after several retries; "
        "the add-on will not take effect",
    "[属性默认值] 当前版本没有 UI_MT_button_context_menu，右键入口不可用":
        "[Property Defaults] no UI_MT_button_context_menu in this build; "
        "the right-click entry is unavailable",
    "「%s」属于节点/插槽/修改器这类子结构，没有对应的数据类型，不能作为跨对象的默认值":
        '"%s" belongs to a sub-structure (node/socket/modifier) and has no data type '
        "of its own, so it cannot be a cross-object default",
    "「%s」是只读属性，不能设默认值": '"%s" is read-only and cannot have a default',
    "「%s」是数据引用，不能设默认值": '"%s" is a data reference and cannot have a default',
    "「%s」有 %d 个分量，暂不支持": '"%s" has %d components; not supported yet',
    "「名称」是数据的身份标识，不能设成默认值，否则所有新建数据会被改成同一个名字":
        '"Name" is the identity of a data-block; using it as a default would rename '
        "every new data-block to the same value",
    "不支持的属性类型：%s": "Unsupported property type: %s",
    "什么都不导入": "Import nothing",
    "从 .json 文件读回默认值和开关状态": "Read defaults and the auto-apply toggle back from a .json file",
    "保存为默认值": "Save as Default",
    "保存时该属性的显示名": "Display name of the property when saved",
    "保存时该类型的显示名，如 材质": "Display name of the data type when saved, e.g. Material",
    "保留现有值，只导入不冲突的部分": "Keep your values, import only the non-conflicting entries",
    "保留现有条目，同一条目更新值，新的追加":
        "Keep existing entries, update matching ones, append new ones",
    "值": "Value",
    "值类型": "Value type",
    "停用": "Disabled",
    "先清空现有默认值，再全部导入": "Clear existing defaults first, then import everything",
    "全部应用到当前文件": "Apply All to Current File",
    "关": "Off",
    "写入失败：%s": "Write failed: %s",
    "删除": "Delete",
    "删除这个属性的默认值": "Delete this property's default",
    "另有新增 %d 条，完全一致 %d 条": "Plus %d new entries, %d identical",
    "只对「新建的工程」生效，打开已有的 .blend 一律不动。":
        "Only applies to new files; existing .blend files are never touched.",
    "只想影响以后新建的数据，就不要点这里。":
        "If you only want future data to change, do not click this.",
    "合并": "Merge",
    "启用": "Enabled",
    "在任意属性上右键 → 「保存为默认值」": 'Right-click any property → "Save as Default"',
    "处理方式": "Action",
    "备份与分享": "Backup & Share",
    "多分量整数值": "Multi-component integer value",
    "多分量浮点值": "Multi-component float value",
    "子结构路径": "Sub-structure path",
    "字符串": "String",
    "导入": "Import",
    "导入「%s」（%s，插件 %s）": 'Import "%s" (%s, add-on %s)',
    "导出": "Export",
    "导出成 .json，可在不同机器、不同语言界面之间通用。":
        "Exported as .json; works across machines and UI languages.",
    "将写入当前文件里所有「%s」，共 %d 个。":
        'This writes to every "%s" in the current file — %d in total.',
    "将把 %d 条默认值写入当前文件的现有数据：":
        "This writes %d defaults into the data already in this file:",
    "属性名": "Property name",
    "属性标识": "Property identifier",
    "属性默认值-预设-%s.json": "PropertyDefaults-preset-%s.json",
    "已保存：%s · %s = %s": "Saved: %s · %s = %s",
    "已套用 %d 处": "Applied %d places",
    "已套用到 %d 个现有数据": "Applied to %d existing data-blocks",
    "已导出 %d 条默认值到 %s": "Exported %d defaults to %s",
    "已替换：新增 %d 条": "Replaced: %d added",
    "已有的这些数据会被直接改写，且不能用 Ctrl+Z 撤销。":
        "Existing data will be overwritten and this cannot be undone with Ctrl+Z.",
    "已移除该默认值": "Default removed",
    "已终止，没有做任何改动": "Aborted, nothing changed",
    "布尔值": "Boolean",
    "应用": "Apply",
    "应用到现有数据": "Apply to Existing",
    "开": "On",
    "开关": "Toggle",
    "想立刻改动当前文件里已有的数据：": "To change the data already in this file:",
    "所有者 RNA 类型标识，如 Material": "Owning RNA type identifier, e.g. Material",
    "所有者路径": "Owner path",
    "所有默认值都被停用了": "All defaults are disabled",
    "找不到对应的数据类型": "No matching data type found",
    "把当前值记为默认值，之后新建的同类数据会自动套用":
        "Remember the current value as a default for new data of the same type",
    "把当前文件里所有同类数据都改成这个值。会改动已有数据且不可撤销，点开后会有确认说明":
        "Write this value into every matching data-block in the current file. "
        "Modifies existing data and cannot be undone; a confirmation dialog explains the scope",
    "把所有启用的默认值一次性写入当前文件里已有的同类数据。会改动已有数据且不可撤销，点开后会有确认说明":
        "Write every enabled default into the matching data-blocks already in this file. "
        "Modifies existing data and cannot be undone; a confirmation dialog explains the scope",
    "把所有默认值和开关状态导出成 .json 文件":
        "Export all defaults and the auto-apply toggle to a .json file",
    "插槽名": "Socket name",
    "插槽标识": "Socket identifier",
    "数据类型": "Data type",
    "数据类型名": "Data type name",
    "数组下标": "Array index",
    "数组长度": "Array length",
    "整数": "Integer",
    "整数值": "Integer value",
    "整数向量": "Integer vector",
    "文本": "Text",
    "新增 %d 条，更新 %d 条": "%d added, %d updated",
    "新建工程时自动应用": "Apply on new files",
    "新建工程（含启动时的默认场景）后，自动把已保存的默认值套用到该工程里已有的同类数据上。打开已有工程不受影响":
        "After creating a new file (including the startup scene), apply saved defaults "
        "to the data it already contains. Opening an existing file is unaffected",
    "新建的同类数据会自动套用；现有数据默认不动。":
        "New data of the same type picks these up automatically; existing data is left alone.",
    "新建的工程被改过之后会变成未保存状态，退出时会提示保存。":
        "The new file becomes unsaved and Blender will ask to save on quit.",
    "方式": "Mode",
    "无法把这个属性存成默认值": "Could not save this property as a default",
    "无法解析这个属性：它可能不是可赋值的属性，或者被驱动器 / 修改器接管了":
        "Could not resolve this property: it may not be assignable, "
        "or a driver/modifier may control it",
    "显示全部": "Show all",
    "显示全部信息（共 %d 条）": "Show all details (%d)",
    "替换": "Replace",
    "替换模式会先清空现有的 %d 条默认值。": "Replace mode clears the %d existing defaults first.",
    "有 %d 条已有不同的值或启停状态：":
        "%d entries already exist with a different value or on/off state:",
    "未命名": "Untitled",
    "未知作者": "Unknown author",
    "枚举值": "Enum value",
    "没有可应用的项目": "Nothing to apply",
    "没有待导入的数据": "Nothing to import",
    "浮点": "Float",
    "浮点值": "Float value",
    "浮点向量": "Float vector",
    "然后写入预设包里的 %d 条。": "Then it writes the %d entries from the pack.",
    "用预设包里的值替换现有值": "Use the pack's value instead",
    "确认导入": "Confirm Import",
    "确认替换": "Confirm Replace",
    "移除该默认值": "Remove Default",
    "终止": "Abort",
    "节点名": "Node name",
    "节点类型": "Node type",
    "覆盖": "Overwrite",
    "设定值": "Set Value",
    "读取失败：%s": "Read failed: %s",
    "读取属性失败：%s": "Could not read the property: %s",
    "跳过冲突项": "Skip conflicts",
    "还没有保存任何默认值": "No defaults saved yet",
    "还没有保存任何默认值。": "No defaults saved yet.",
    "这不是「属性默认值」导出的预设包":
        "This is not a preset pack exported by Property Defaults",
    "这个属性是只读的，不能设默认值": "This property is read-only and cannot have a default",
    "这个属性有 %d 个分量，暂不支持": "This property has %d components; not supported yet",
    "这个属性没有保存过默认值": "This property has no saved default",
    "这个操作不能用 Ctrl+Z 撤销。": "This cannot be undone with Ctrl+Z.",
    "这个预设包来自更新的版本（格式 %d），请先升级插件":
        "This pack comes from a newer version (format %d); please update the add-on",
    "选择值": "Choose Value",
    "选项": "Enum",
    "预设包里没有可用的条目（%d 条无法识别）": "No usable entries in this pack (%d unrecognized)",
    "预设包里没有默认值列表": "The pack has no defaults list",
    "（停用）": " (disabled)",
    "（启用）": " (enabled)",
    "，跳过 %d 条冲突项": ", skipped %d conflicting entries",
    "无法打开确认对话框，已取消导入": "Could not open the confirmation dialog; import cancelled",
}


def _t(text):
    """英文界面下把中文文案换成英文；中文界面原样返回。"""
    if _is_zh():
        return text
    return _EN.get(text, text)


def _import_mode_items(self, context):
    """导入方式：放在回调里，切换语言后标签能立刻跟着变。"""
    return [
        ("MERGE", _t("合并"), _t("保留现有条目，同一条目更新值，新的追加")),
        ("REPLACE", _t("替换"), _t("先清空现有默认值，再全部导入")),
    ]


def _confirm_mode_items(self, context):
    """冲突处理方式，同样做成动态的。"""
    return [
        ("OVERWRITE", _t("覆盖"), _t("用预设包里的值替换现有值")),
        ("SKIP", _t("跳过冲突项"), _t("保留现有值，只导入不冲突的部分")),
        ("ABORT", _t("终止"), _t("什么都不导入")),
    ]

_KIND_ITEMS = [
    ("BOOLEAN", _t("开关"), _t("布尔值")),
    ("INT", _t("整数"), _t("整数值")),
    ("FLOAT", _t("浮点"), _t("浮点值")),
    ("ENUM", _t("选项"), _t("枚举值")),
    ("STRING", _t("文本"), _t("字符串")),
    ("VECTOR_FLOAT", _t("浮点向量"), _t("多分量浮点值")),
    ("VECTOR_INT", _t("整数向量"), _t("多分量整数值")),
]

# 运行时缓存：RNA 类型标识 -> bpy.data 集合名（Material -> materials）
_TYPE_MAP = {}
# 每种集合上次快照：集合名 -> {指针: 名字}
_WATCHED = {}
# 加载文件 / 注册完成前不扫描，避免把整个文件当成"新建"
_READY = False
# 防止 handler 递归进入
_APPLYING = False

_SOCKET_RE = re.compile(r"\.(?:inputs|outputs)\[\d+\]$")

# 身份类属性不能设默认值：否则所有新建数据会撞成同一个名字
_BLOCKED_PROPS = {"name"}

# 导出文件格式标识与版本
# 1：只有 defaults；2：增加 pack 元数据块
_FILE_FORMAT = "property_defaults"
_FILE_FORMAT_VERSION = 2
_FILE_FORMAT_VERSION_MIN = 1


# 导入过程中暂存的数据（解析完还没写进偏好，等用户确认）
_PENDING_IMPORT = None



def _blocked_reason(prop_id, attr=None):
    """这个属性是不是身份类属性（名字等），是就返回提示语。"""
    key = attr if attr else prop_id
    if key in _BLOCKED_PROPS:
        return (_t("「名称」是数据的身份标识，不能设成默认值，"
                "否则所有新建数据会被改成同一个名字"))
    return None


# --------------------------------------------------------------------------
# 基础工具
# --------------------------------------------------------------------------

def _prefs():
    """取插件偏好设置；未启用时返回 None。"""
    addon = bpy.context.preferences.addons.get(ADDON_ID)
    return addon.preferences if addon else None


def _tr(text):
    """把 RNA 里的英文原始名翻成当前界面语言。

    RNA 的 .name / 枚举项名字在 Python 里拿到的是未翻译的英文，
    界面显示时再由 C 层翻译，所以这里要手动走一次 pgettext。
    """
    if not text:
        return text
    try:
        return bpy.app.translations.pgettext_iface(text) or text
    except (AttributeError, TypeError, RuntimeError):
        return text


def _data_ready():
    """bpy.data 是否处于可正常访问的状态。

    安装插件 / 加载文件期间，Blender 会把 bpy.data 临时换成一个受限对象
    （_RestrictData），此时连 .bl_rna 都取不到，必须等回到正常上下文再初始化。
    """
    try:
        bpy.data.bl_rna
    except AttributeError:
        return False
    return True


def _build_type_map():
    """把 bpy.data 的集合反查成 {RNA 类型标识: 集合名}。

    只收录真正的顶层数据类型，节点/插槽/修改器这类子结构不在其中，
    这正是我们想要的支持边界。
    """
    mapping = {}
    for prop in bpy.data.bl_rna.properties:
        if prop.type != 'COLLECTION':
            continue
        try:
            fixed = prop.fixed_type
        except AttributeError:
            continue
        if fixed is not None:
            mapping[fixed.identifier] = prop.identifier
    return mapping


def _type_map():
    global _TYPE_MAP
    if not _TYPE_MAP and _data_ready():
        _TYPE_MAP = _build_type_map()
    return _TYPE_MAP


def _ensure_ready():
    """在安全的上下文里完成一次性初始化；失败返回 False，之后可重试。"""
    global _READY, _TYPE_MAP
    if _READY:
        return True
    if not _data_ready():
        return False
    try:
        _TYPE_MAP = _build_type_map()
        _init_snapshot()
    except AttributeError:
        return False
    _READY = True
    return True


_init_attempts = 0


def _ensure_ready_timer():
    """定时器里重试初始化：安装插件时的那一瞬间 bpy.data 是受限的。"""
    global _init_attempts
    if _ensure_ready():
        _init_attempts = 0
        _maybe_apply_on_load()
        return None
    _init_attempts += 1
    if _init_attempts > 200:
        print(_t("[属性默认值] 多次重试后仍无法初始化，插件不会自动生效"))
        return None
    return 0.1


def _schedule_init():
    if not bpy.app.timers.is_registered(_ensure_ready_timer):
        bpy.app.timers.register(_ensure_ready_timer, first_interval=0.0)


def _array_len(rna_prop):
    """数组长度；非数组属性（尤其枚举）根本没有这个成员，取不到就按 0 算。"""
    try:
        return int(rna_prop.array_length)
    except (AttributeError, TypeError, ValueError):
        return 0


def _collection_of(id_type):
    """RNA 类型标识 -> bpy.data 集合名，支持派生类型。

    例如 5.x 的 PointLight / SunLight 都归在 bpy.data.lights 里，
    但它们自己的标识不是 "Light"，要顺着 bl_rna.base 往上找。
    """
    mapping = _type_map()
    if id_type in mapping:
        return mapping[id_type]
    owner = getattr(bpy.types, id_type, None)
    base = getattr(owner.bl_rna, "base", None) if owner is not None else None
    guard = 0
    while base is not None and guard < 12:
        if base.identifier in mapping:
            return mapping[base.identifier]
        base = getattr(base, "base", None)
        guard += 1
    return None


def _type_compatible(actual_type, default_type):
    """actual_type 是 default_type 本身或它的派生类型时视为匹配。"""
    if actual_type == default_type:
        return True
    owner = getattr(bpy.types, actual_type, None)
    base = getattr(owner.bl_rna, "base", None) if owner is not None else None
    guard = 0
    while base is not None and guard < 12:
        if base.identifier == default_type:
            return True
        base = getattr(base, "base", None)
        guard += 1
    return False


def _rna_prop_of(id_type, prop_id):
    """按类型标识 + 属性名取 RNA 属性定义，取不到返回 None。"""
    owner = getattr(bpy.types, id_type, None)
    if owner is None:
        return None
    return owner.bl_rna.properties.get(prop_id)


def _ctx_triple(context):
    """从右键上下文取出 (数据块, 属性路径, 数组下标)。

    Blender 5.x 的 context.property 就是这三元组；旧版本或非属性按钮返回 None。
    """
    value = getattr(context, "property", None)
    if isinstance(value, (tuple, list)) and len(value) == 3:
        struct, prop_id, index = value
        if struct is not None and isinstance(prop_id, str) and prop_id:
            try:
                return struct, prop_id, int(index)
            except (TypeError, ValueError):
                return struct, prop_id, -1
    return None


def _find_item(prefs, id_type, prop_id, prop_index, node_key=None):
    for item in prefs.defaults:
        if item.id_type != id_type or item.prop_index != prop_index:
            continue
        if item.is_path:
            if node_key:
                if (item.node_bl_idname, item.socket_identifier) == node_key:
                    return item
            elif item.prop_id == prop_id:
                return item
        elif item.prop_id == prop_id:
            return item
    return None


def _enum_pairs(item):
    """枚举的 (标识, 显示名) 列表。

    优先用当前版本 RNA 里的实时定义，这样界面语言切换、新版本增删选项都能跟上；
    之后才退回保存时缓存的那一份（属性在当前版本已不存在时用得上）。
    """
    rna_prop = _rna_prop_of(item.id_type, item.prop_id)
    if rna_prop is not None and rna_prop.type == 'ENUM':
        try:
            pairs = [(i.identifier, _tr(i.name)) for i in rna_prop.enum_items]
            if pairs:
                return pairs
        except (AttributeError, TypeError):
            pass
    ids = [i for i in item.enum_ids.split("|") if i]
    names = item.enum_names.split("|")
    return [(ident, _tr(names[i]) if i < len(names) else ident)
            for i, ident in enumerate(ids)]


def _enum_name(item, identifier):
    for ident, name in _enum_pairs(item):
        if ident == identifier:
            return name
    return identifier


def _owner_display_name(item):
    """数据类型的显示名，跟随界面语言。"""
    owner = getattr(bpy.types, item.id_type, None)
    if owner is not None:
        return _tr(owner.bl_rna.name)
    return _tr(item.owner_name or item.id_type)


def _prop_display_name(item):
    """属性的显示名，跟随界面语言。

    节点插槽这类路径属性用「节点名 ▸ 插槽名」表示。
    """
    if item.is_path:
        head = _tr(item.node_label) if item.node_label else item.path_owner
        tail = _tr(item.socket_label or item.path_attr)
        name = "%s ▸ %s" % (head, tail) if head else tail
        if item.prop_index >= 0:
            name += "[%d]" % item.prop_index
        return name
    rna_prop = _rna_prop_of(item.id_type, item.prop_id)
    if rna_prop is not None:
        return _tr(rna_prop.name)
    return _tr(item.prop_name or item.prop_id)


def _item_is_valid(item):
    """这条默认值在当前版本里还能不能对上号。"""
    if item.is_path:
        return bool(item.path_owner and item.path_attr)
    return _rna_prop_of(item.id_type, item.prop_id) is not None


def _grouped_items(prefs):
    """按数据类型分组，组内按属性名排序，返回 [(组名, [(下标, 条目)...])]。"""
    buckets = {}
    for index, item in enumerate(prefs.defaults):
        buckets.setdefault(_owner_display_name(item), []).append((index, item))
    for entries in buckets.values():
        entries.sort(key=lambda pair: _prop_display_name(pair[1]))
    return sorted(buckets.items(), key=lambda pair: pair[0])


def _value_display(item):
    """把保存的值变成界面上显示的一行文字。"""
    if item.kind == 'ENUM':
        return _enum_name(item, item.value_str)
    if item.kind == 'BOOLEAN':
        return _t("开") if item.value_bool else _t("关")
    if item.kind == 'INT':
        return str(item.value_int)
    if item.kind == 'FLOAT':
        return ("%.4g" % item.value_float)
    if item.kind == 'STRING':
        return item.value_str
    if item.kind in {'VECTOR_FLOAT', 'VECTOR_INT'}:
        count = item.array_length or 4
        return "(" + ", ".join("%.4g" % v for v in item.value_vec[:count]) + ")"
    return item.value_str


def _item_value(item, length):
    """把偏好项里存的值还原成可以直接赋给属性的 Python 值。"""
    if item.kind in {'VECTOR_FLOAT', 'VECTOR_INT'}:
        count = item.array_length or length or 4
        values = list(item.value_vec[:count])
        if item.kind == 'VECTOR_INT':
            values = [int(v) for v in values]
        return values
    if item.kind == 'BOOLEAN':
        return item.value_bool
    if item.kind == 'INT':
        return item.value_int
    if item.kind in {'STRING', 'ENUM'}:
        return item.value_str
    return item.value_float


# --------------------------------------------------------------------------
# 导出 / 导入
# --------------------------------------------------------------------------

_KIND_VALUES = {identifier for identifier, _name, _desc in _KIND_ITEMS}


def _addon_version_string():
    return ".".join(str(part) for part in _ADDON_VERSION)


def _default_pack_filename():
    """打包时的默认文件名：插件名-预设-日期。

    跟随界面语言给中文或英文名；用户仍然可以在文件浏览器里改。
    """
    today = datetime.date.today().isoformat()
    locale = (getattr(bpy.app.translations, "locale", "") or "").lower()
    if locale.startswith("zh"):
        return _t("属性默认值-预设-%s.json") % today
    return "%s-Preset-%s.json" % (_ADDON_NAME, today)


def _item_to_dict(item):
    """把一条默认值变成可写入 JSON 的普通字典。"""
    return {
        "id_type": item.id_type,
        "owner_name": item.owner_name,
        "prop_id": item.prop_id,
        "prop_name": item.prop_name,
        "prop_index": item.prop_index,
        "array_length": item.array_length,
        "kind": item.kind,
        "enabled": bool(item.enabled),
        "value": _item_value(item, item.array_length),
        "enum_ids": item.enum_ids,
        "enum_names": item.enum_names,
        "is_path": bool(item.is_path),
        "path_owner": item.path_owner,
        "path_attr": item.path_attr,
        "node_bl_idname": item.node_bl_idname,
        "socket_identifier": item.socket_identifier,
        "node_label": item.node_label,
        "socket_label": item.socket_label,
    }


def _normalize_entry(data):
    """校验并归一化一条导入数据；不合法返回 None。

    先在内存里把整个包过一遍，确认没问题再写进偏好，
    这样导入失败时不会留下半套设置。
    """
    if not isinstance(data, dict):
        return None

    kind = data.get("kind")
    if kind not in _KIND_VALUES:
        return None

    id_type = str(data.get("id_type") or "").strip()
    prop_id = str(data.get("prop_id") or "").strip()
    if not id_type or not prop_id:
        return None

    try:
        prop_index = int(data.get("prop_index", -1))
    except (TypeError, ValueError):
        prop_index = -1

    try:
        array_length = int(data.get("array_length", 0) or 0)
    except (TypeError, ValueError):
        array_length = 0

    value = data.get("value")
    try:
        if kind == 'BOOLEAN':
            value = bool(value)
        elif kind == 'INT':
            value = int(value)
        elif kind == 'FLOAT':
            value = float(value)
        elif kind in {'STRING', 'ENUM'}:
            value = "" if value is None else str(value)
        else:
            numbers = list(value or [])[:4]
            value = ([int(v) for v in numbers] if kind == 'VECTOR_INT'
                     else [float(v) for v in numbers])
    except (TypeError, ValueError):
        return None

    return {
        "id_type": id_type,
        "owner_name": str(data.get("owner_name") or ""),
        "prop_id": prop_id,
        "prop_name": str(data.get("prop_name") or ""),
        "prop_index": prop_index,
        "array_length": array_length,
        "kind": kind,
        "enabled": bool(data.get("enabled", True)),
        "value": value,
        "enum_ids": str(data.get("enum_ids") or ""),
        "enum_names": str(data.get("enum_names") or ""),
        "is_path": bool(data.get("is_path")),
        "path_owner": str(data.get("path_owner") or ""),
        "path_attr": str(data.get("path_attr") or ""),
        "node_bl_idname": str(data.get("node_bl_idname") or ""),
        "socket_identifier": str(data.get("socket_identifier") or ""),
        "node_label": str(data.get("node_label") or ""),
        "socket_label": str(data.get("socket_label") or ""),
    }


def _dict_to_item(prefs, data):
    """把一条已归一化的字典写进偏好的默认值列表。

    返回 ("added" | "updated", item)。
    """
    is_path = data["is_path"]
    node_bl_idname = data["node_bl_idname"]
    socket_identifier = data["socket_identifier"]
    node_key = ((node_bl_idname, socket_identifier)
                if is_path and node_bl_idname and socket_identifier else None)

    existing = _find_item(prefs, data["id_type"], data["prop_id"],
                          data["prop_index"], node_key)
    item = existing if existing is not None else prefs.defaults.add()
    action = "updated" if existing is not None else "added"

    kind = data["kind"]
    item.id_type = data["id_type"]
    item.owner_name = data["owner_name"]
    item.prop_id = data["prop_id"]
    item.prop_name = data["prop_name"]
    item.prop_index = data["prop_index"]
    item.array_length = data["array_length"]
    item.kind = kind
    item.enabled = data["enabled"]
    item.enum_ids = data["enum_ids"]
    item.enum_names = data["enum_names"]
    item.is_path = is_path
    item.path_owner = data["path_owner"]
    item.path_attr = data["path_attr"]
    item.node_bl_idname = node_bl_idname
    item.socket_identifier = socket_identifier
    item.node_label = data["node_label"]
    item.socket_label = data["socket_label"]

    value = data["value"]
    if kind == 'BOOLEAN':
        item.value_bool = value
    elif kind == 'INT':
        item.value_int = value
    elif kind == 'FLOAT':
        item.value_float = value
    elif kind in {'STRING', 'ENUM'}:
        item.value_str = value
    else:
        item.value_vec = (list(value) + [0.0, 0.0, 0.0, 0.0])[:4]

    return action, item


# --------------------------------------------------------------------------
# 冲突检测（导入时判断哪些条目会被覆盖）
# --------------------------------------------------------------------------

def _entry_key(data):
    """导入条目的稳定标识，用来判断是否与现有条目是同一条。"""
    node_key = ""
    if data.get("is_path"):
        node_key = "%s|%s" % (data.get("node_bl_idname", ""),
                              data.get("socket_identifier", ""))
    try:
        index = int(data.get("prop_index", -1))
    except (TypeError, ValueError):
        index = -1
    return (data.get("id_type", ""), data.get("prop_id", ""), index, node_key)


def _entry_node_key(data):
    if not data.get("is_path"):
        return None
    bl_idname = data.get("node_bl_idname") or ""
    socket_id = data.get("socket_identifier") or ""
    return (bl_idname, socket_id) if bl_idname and socket_id else None


def _close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def _value_differs(item, entry):
    """现有条目的值和导入值是否不同。"""
    if item.kind != entry["kind"]:
        return True
    value = entry["value"]
    kind = item.kind
    if kind == 'BOOLEAN':
        return bool(item.value_bool) != bool(value)
    if kind == 'INT':
        return int(item.value_int) != int(value)
    if kind == 'FLOAT':
        return not _close(float(item.value_float), float(value))
    if kind in {'STRING', 'ENUM'}:
        return str(item.value_str) != str(value)

    their = list(value or [])
    count = entry.get("array_length") or item.array_length or 4
    if len(their) != count:
        return True
    mine = list(item.value_vec[:count])
    return any(not _close(float(a), float(b)) for a, b in zip(mine, their))


def _entry_display(item, entry):
    """导入值怎么显示；枚举借用现有条目的中文名。"""
    kind = entry["kind"]
    value = entry["value"]
    if kind == 'ENUM':
        return _enum_name(item, str(value))
    if kind == 'BOOLEAN':
        return _t("开") if value else _t("关")
    if kind == 'INT':
        return str(int(value))
    if kind == 'FLOAT':
        return "%.4g" % float(value)
    if kind == 'STRING':
        return str(value)
    count = entry.get("array_length") or 4
    return "(" + ", ".join("%.4g" % float(v) for v in list(value)[:count]) + ")"


def _conflict_record(item, entry):
    """同一条目但值或启停状态不同时，返回一条冲突描述；否则 None。"""
    value_diff = _value_differs(item, entry)
    state_diff = bool(item.enabled) != bool(entry["enabled"])
    if not (value_diff or state_diff):
        return None

    if value_diff:
        old_text = _value_display(item)
        new_text = _entry_display(item, entry)
        if state_diff:
            old_text += _t("（启用）") if item.enabled else _t("（停用）")
            new_text += _t("（启用）") if entry["enabled"] else _t("（停用）")
    else:
        old_text = _t("启用") if item.enabled else _t("停用")
        new_text = _t("启用") if entry["enabled"] else _t("停用")

    return {
        "key": _entry_key(entry),
        "label": "%s · %s" % (_owner_display_name(item), _prop_display_name(item)),
        "old": old_text,
        "new": new_text,
    }


def _scan_conflicts(prefs, normalized):
    """对照现有条目，算出 (冲突列表, 新增数, 完全一致数)。"""
    conflicts = []
    new = same = 0
    for entry in normalized:
        existing = _find_item(prefs, entry["id_type"], entry["prop_id"],
                              entry["prop_index"], _entry_node_key(entry))
        if existing is None:
            new += 1
            continue
        record = _conflict_record(existing, entry)
        if record is None:
            same += 1
        else:
            conflicts.append(record)
    return conflicts, new, same


def _apply_pending(mode):
    """把暂存的导入真正写进偏好。mode: OVERWRITE / SKIP / ABORT。"""
    global _PENDING_IMPORT
    pending = _PENDING_IMPORT
    _PENDING_IMPORT = None
    prefs = _prefs()
    if pending is None or prefs is None:
        return None

    if mode == "ABORT":
        return {"aborted": True, "added": 0, "updated": 0, "skipped": 0}

    if pending.get("replace"):
        prefs.defaults.clear()

    skip_keys = set()
    if mode == "SKIP":
        skip_keys = {record["key"] for record in pending["conflicts"]}

    added = updated = skipped = 0
    for entry in pending["entries"]:
        if _entry_key(entry) in skip_keys:
            skipped += 1
            continue
        action, _item = _dict_to_item(prefs, entry)
        if action == "added":
            added += 1
        else:
            updated += 1

    settings = pending.get("settings")
    if isinstance(settings, dict) and "auto_apply_on_load" in settings:
        prefs.auto_apply_on_load = bool(settings["auto_apply_on_load"])

    _mark_prefs_dirty()
    return {"aborted": False, "added": added, "updated": updated,
            "skipped": skipped, "pack": pending.get("pack") or {}}


# --------------------------------------------------------------------------
# 取 / 存 / 应用
# --------------------------------------------------------------------------

def _capture_value(struct, rna_prop, index):
    """读出属性的当前值。数组返回 list，数组元素返回标量。"""
    current = getattr(struct, rna_prop.identifier)
    if _array_len(rna_prop) == 0:
        return current
    if index >= 0:
        return current[index]
    return list(current)


def _store_value(item, rna_prop, value):
    """把值写进偏好项，并记下正确的类型分支。"""
    kind = rna_prop.type
    length = _array_len(rna_prop)
    item.array_length = length

    if length == 0 or item.prop_index >= 0:
        if kind == 'BOOLEAN':
            item.kind, item.value_bool = 'BOOLEAN', bool(value)
        elif kind == 'INT':
            item.kind, item.value_int = 'INT', int(value)
        elif kind == 'FLOAT':
            item.kind, item.value_float = 'FLOAT', float(value)
        elif kind == 'STRING':
            item.kind, item.value_str = 'STRING', str(value)
        elif kind == 'ENUM':
            item.kind = 'ENUM'
            item.value_str = str(value)
            item.enum_ids = "|".join(i.identifier for i in rna_prop.enum_items)
            item.enum_names = "|".join(i.name for i in rna_prop.enum_items)
        else:
            return False
    else:
        item.kind = 'VECTOR_INT' if kind == 'INT' else 'VECTOR_FLOAT'
        padded = [float(v) for v in value] + [0.0, 0.0, 0.0, 0.0]
        item.value_vec = padded[:4]
    return True


def _path_bases(struct):
    """解析节点路径时可以从哪几个对象出发。

    nodes[...] 是 node_tree 上的集合，从材质本身直接解析会失败，
    所以要么从数据块本身、要么从它的 node_tree 出发。
    """
    bases = [struct]
    tree = getattr(struct, "node_tree", None)
    if tree is not None and tree != struct:
        bases.append(tree)
    return bases


def _node_trees(struct):
    trees = []
    tree = getattr(struct, "node_tree", None)
    if tree is not None:
        trees.append(tree)
    elif struct.bl_rna.identifier.endswith("NodeTree"):
        trees.append(struct)
    return trees


def _split_path(path):
    """把 owner 路径和末尾属性名拆开。"""
    owner_path, _, attr = path.rpartition(".")
    if not owner_path or not attr:
        return None, None
    return owner_path, attr


def _owner_of_node_tree(tree):
    """反查节点树的宿主数据块。

    tree.id_data 对材质里的内嵌节点树返回的是节点树自己，拿不到宿主，
    所以只能反过来在候选集合里找「谁挂着这棵树」。
    """
    pointer = tree.as_pointer()
    for coll_name in ("materials", "worlds", "lights", "line_styles",
                      "scenes", "textures", "node_groups"):
        collection = getattr(bpy.data, coll_name, None)
        if collection is None:
            continue
        for owner in collection:
            node_tree = getattr(owner, "node_tree", None)
            if node_tree is not None and node_tree.as_pointer() == pointer:
                return owner
    return tree


def _lookup_key(struct, prop_id):
    """把右键上下文换算成 (数据类型, 节点标识)，用于查找已有记录。

    节点插槽这类路径属性，context 给的可能是一棵节点树，
    但记录要归属到宿主（材质），否则查重和套用都会错位。
    """
    if struct.bl_rna.properties.get(prop_id) is not None:
        return struct.bl_rna.identifier, None
    target = _resolve_path_target(struct, prop_id)
    if target is None:
        return struct.bl_rna.identifier, None
    container, base, owner, attr = target
    owner_path, _ = _split_path(prop_id)
    bl_idname, socket_id, _node_label, _socket_label = _node_key(base, owner, owner_path)
    node_key = (bl_idname, socket_id) if bl_idname and socket_id else None
    return container.bl_rna.identifier, node_key


def _resolve_path_target(struct, path):
    """把一个子结构路径解析成 (容器数据块, 解析基, 所有者, 属性名)。

    容器数据块是这条默认值将来要附着到哪类数据上：例如材质上的节点插槽，
    容器就是那个材质，而不是节点树。
    """
    owner_path, attr = _split_path(path)
    if owner_path is None:
        return None

    ident = struct.bl_rna.identifier
    candidates = []
    if ident.endswith("NodeTree"):
        # 拿到的是节点树（例如材质上的那棵）时，默认值应归属到它的宿主 ID
        owner_id = _owner_of_node_tree(struct)
        if owner_id is not None and owner_id != struct:
            candidates.append((owner_id, struct))
    candidates.append((struct, struct))
    tree = getattr(struct, "node_tree", None)
    if tree is not None:
        # 材质 / 世界 / 灯光上的节点树，默认值归属到它们本身
        candidates.append((struct, tree))

    for container, base in candidates:
        try:
            owner = base.path_resolve(owner_path)
        except (ValueError, TypeError, AttributeError):
            continue
        prop = owner.bl_rna.properties.get(attr)
        if prop is None or prop.is_readonly:
            continue
        return container, base, owner, attr
    return None


def _node_key(base, owner, owner_path):
    """节点插槽的稳定标识：(节点类型, 插槽标识, 节点名, 插槽名)。"""
    if not owner.bl_rna.identifier.startswith("NodeSocket"):
        return "", "", "", owner.bl_rna.name
    node_path = _SOCKET_RE.sub("", owner_path)
    bl_idname = ""
    label = ""
    try:
        node = base.path_resolve(node_path)
        bl_idname = node.bl_idname
        label = node.name
    except (ValueError, TypeError, AttributeError):
        pass
    return bl_idname, getattr(owner, "identifier", "") or "", label, owner.name


def _capture_path_item(item, struct, path, index):
    """把一条子结构路径（节点插槽等）记成默认值，返回 (是否成功, 失败原因)。"""
    target = _resolve_path_target(struct, path)
    if target is None:
        return False, (_t("无法解析这个属性：它可能不是可赋值的属性，"
                       "或者被驱动器 / 修改器接管了"))
    container, base, owner, attr = target

    blocked = _blocked_reason(None, attr)
    if blocked:
        return False, blocked

    rna_prop = owner.bl_rna.properties.get(attr)
    if rna_prop is None or rna_prop.is_readonly:
        return False, _t("这个属性是只读的，不能设默认值")
    length = _array_len(rna_prop)
    if length > 4:
        return False, _t("这个属性有 %d 个分量，暂不支持") % length

    current = getattr(owner, attr)
    if length == 0:
        value = current
    elif index >= 0:
        value = current[index]
    else:
        value = list(current)

    owner_path, _ = _split_path(path)
    bl_idname, socket_id, node_label, socket_label = _node_key(base, owner, owner_path)

    item.is_path = True
    item.prop_index = index
    item.path_owner = owner_path
    item.path_attr = attr
    item.prop_id = path
    item.node_bl_idname = bl_idname
    item.socket_identifier = socket_id
    item.node_label = node_label
    item.socket_label = socket_label
    item.id_type = container.bl_rna.identifier
    item.owner_name = container.bl_rna.name
    item.prop_name = rna_prop.name
    if not _store_value(item, rna_prop, value):
        return False, _t("不支持的属性类型：%s") % rna_prop.type
    return True, None


def _apply_item(item, struct):
    """把一条默认值应用到某个数据块上；失败返回 False，不抛异常。"""
    if item.is_path:
        return _apply_path_item(item, struct)

    rna_prop = struct.bl_rna.properties.get(item.prop_id)
    if rna_prop is None or rna_prop.is_readonly:
        return False
    length = _array_len(rna_prop)
    try:
        if item.kind in {'VECTOR_FLOAT', 'VECTOR_INT'}:
            setattr(struct, item.prop_id, _item_value(item, length))
        elif length > 0 and item.prop_index >= 0:
            container = list(getattr(struct, item.prop_id))
            container[item.prop_index] = _item_value(item, length)
            setattr(struct, item.prop_id, container)
        elif item.kind in {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'}:
            setattr(struct, item.prop_id, _item_value(item, length))
        else:
            return False
        return True
    except (TypeError, ValueError, AttributeError, RuntimeError):
        return False


def _apply_path_item(item, struct):
    """应用子结构路径的默认值：先走原路径，失败再按节点结构找。"""
    value = _item_value(item, item.array_length)
    for base in _path_bases(struct):
        try:
            owner = base.path_resolve(item.path_owner)
        except (ValueError, TypeError, AttributeError):
            continue
        try:
            setattr(owner, item.path_attr, value)
            return True
        except (TypeError, ValueError, AttributeError):
            continue
    return _apply_by_node_key(item, struct, value)


def _apply_by_node_key(item, struct, value):
    """节点改名 / 换语言后，按「节点类型 + 插槽标识」重新定位。"""
    if not item.node_bl_idname or not item.socket_identifier:
        return False
    for tree in _node_trees(struct):
        for node in tree.nodes:
            if node.bl_idname != item.node_bl_idname:
                continue
            for socket in node.inputs:
                if getattr(socket, "identifier", "") != item.socket_identifier:
                    continue
                try:
                    setattr(socket, item.path_attr, value)
                    return True
                except (TypeError, ValueError, AttributeError):
                    return False
    return False


def _apply_to_struct(struct):
    """把这个数据块身上所有匹配的默认值都套一遍，返回成功条数。"""
    prefs = _prefs()
    if prefs is None or not len(prefs.defaults):
        return 0
    ident = struct.bl_rna.identifier
    applied = 0
    for item in prefs.defaults:
        if not item.enabled or not _type_compatible(ident, item.id_type):
            continue
        if _apply_item(item, struct):
            applied += 1
    return applied


def _apply_to_existing(item):
    """把一条默认值写进当前文件里所有同类数据，返回处理数量。"""
    coll_name = _collection_of(item.id_type)
    collection = getattr(bpy.data, coll_name, None) if coll_name else None
    if collection is None:
        return 0
    count = 0
    for data_block in list(collection):
        if not _type_compatible(data_block.bl_rna.identifier, item.id_type):
            continue
        if _apply_item(item, data_block):
            count += 1
    return count


def _apply_all_to_existing():
    """把所有启用的默认值套用到当前文件里已存在的数据上。"""
    prefs = _prefs()
    if prefs is None or not _data_ready():
        return 0
    total = 0
    for item in prefs.defaults:
        if item.enabled:
            total += _apply_to_existing(item)
    return total


def _count_targets(item):
    """当前文件里有多少个同类数据会被这条默认值影响。"""
    coll_name = _collection_of(item.id_type)
    collection = getattr(bpy.data, coll_name, None) if coll_name else None
    if collection is None:
        return 0
    return sum(1 for data_block in collection
               if _type_compatible(data_block.bl_rna.identifier, item.id_type))


def _maybe_apply_on_load():
    """打开 / 新建文件后，如果开了自动应用，就把默认值刷到已有数据上。

    只对新工程（未保存、filepath 为空）生效；打开任何已有工程一律不动。
    """
    prefs = _prefs()
    if prefs is None or not prefs.auto_apply_on_load:
        return 0
    if bpy.data.filepath:
        return 0
    return _apply_all_to_existing()


# --------------------------------------------------------------------------
# 数据模型
# --------------------------------------------------------------------------

def _mark_prefs_dirty():
    """把偏好标记为已修改。

    Blender 只在 preferences.is_dirty 为真时才把偏好写盘，而**修改插件偏好
    不会自动置脏**（改普通偏好才会）。不手动标一下，退出 Blender 时这些改动
    会全部丢失——删掉的默认值会"复活"。
    """
    try:
        bpy.context.preferences.is_dirty = True
    except (AttributeError, TypeError, RuntimeError):
        pass


def _on_setting_changed(self, context):
    """插件偏好里任何一项被改动时调用。"""
    _mark_prefs_dirty()


class DSHPD_DefaultItem(bpy.types.PropertyGroup):
    """一条默认值记录。"""

    id_type: StringProperty(name=_t("数据类型"), description=_t("所有者 RNA 类型标识，如 Material"))
    owner_name: StringProperty(name=_t("数据类型名"), description=_t("保存时该类型的显示名，如 材质"))
    prop_id: StringProperty(name=_t("属性标识"), description=_t("RNA 属性名或子结构路径"))
    prop_name: StringProperty(name=_t("属性名"), description=_t("保存时该属性的显示名"))
    prop_index: IntProperty(name=_t("数组下标"), default=-1, description=_t("-1 表示整体或标量"))
    array_length: IntProperty(name=_t("数组长度"), default=0)
    kind: EnumProperty(name=_t("值类型"), items=_KIND_ITEMS, default='FLOAT')
    enabled: BoolProperty(name=_t("启用"), default=True, update=_on_setting_changed)
    value_bool: BoolProperty(name=_t("值"), update=_on_setting_changed)
    value_int: IntProperty(name=_t("值"), update=_on_setting_changed)
    value_float: FloatProperty(name=_t("值"), precision=6, update=_on_setting_changed)
    value_str: StringProperty(name=_t("值"), update=_on_setting_changed)
    value_vec: FloatVectorProperty(name=_t("值"), size=4, precision=6,
                                   update=_on_setting_changed)
    enum_ids: StringProperty()
    enum_names: StringProperty()

    # 子结构（节点插槽）专用
    is_path: BoolProperty(name=_t("子结构路径"), default=False)
    path_owner: StringProperty(name=_t("所有者路径"))
    path_attr: StringProperty(name=_t("属性名"))
    node_bl_idname: StringProperty(name=_t("节点类型"))
    socket_identifier: StringProperty(name=_t("插槽标识"))
    node_label: StringProperty(name=_t("节点名"))
    socket_label: StringProperty(name=_t("插槽名"))


# --------------------------------------------------------------------------
# 面板绘制
# --------------------------------------------------------------------------

def _draw_value_widget(row, item, index):
    """在行内画出这条默认值的编辑控件。"""
    kind = item.kind
    if kind == 'BOOLEAN':
        row.prop(item, "value_bool", text="")
    elif kind == 'INT':
        row.prop(item, "value_int", text="")
    elif kind == 'FLOAT':
        row.prop(item, "value_float", text="")
    elif kind == 'STRING':
        row.prop(item, "value_str", text="")
    elif kind == 'ENUM':
        op = row.operator("dshpd.edit_enum", text=_enum_name(item, item.value_str))
        op.index = index
    else:
        count = min(item.array_length or 4, 4)
        sub = row.row(align=True)
        for i in range(count):
            sub.prop(item, "value_vec", text="", index=i)


def _draw_default_row(layout, item, index):
    """一条默认值：启用开关 + 属性名 + 值控件 + 应用 + 删除。"""
    row = layout.row(align=True)
    row.prop(item, "enabled", text="")

    label_row = row.row(align=True)
    label_row.alert = not _item_is_valid(item)
    label_row.label(text=_prop_display_name(item))

    _draw_value_widget(row, item, index)

    op = row.operator("dshpd.apply_to_existing", text=_t("应用"))
    op.index = index
    op = row.operator("dshpd.delete_item", text="", icon="X")
    op.index = index


def _draw_backup_buttons(layout):
    """面板底部的打包 / 读取入口。"""
    backup = layout.box()
    backup.label(text=_t("备份与分享"), icon="INFO")
    row = backup.row(align=True)
    row.operator("dshpd.export_settings", text=_t("导出"), icon="EXPORT")
    row.operator("dshpd.import_settings", text=_t("导入"), icon="IMPORT")
    backup.label(text=_t("导出成 .json，可在不同机器、不同语言界面之间通用。"))


def _draw_panel(layout, prefs):
    """偏好面板的全部内容（抽成独立函数，便于在无界面环境里冒烟测试）。"""
    intro = layout.column(align=True)
    intro.label(text=_t("在任意属性上右键 → 「保存为默认值」"), icon="MOUSE_LMB")
    intro.label(text=_t("新建的同类数据会自动套用；现有数据默认不动。"), icon="INFO")

    option = layout.box()
    option.prop(prefs, "auto_apply_on_load")
    option.label(text=_t("只对「新建的工程」生效，打开已有的 .blend 一律不动。"),
                 icon="INFO")
    option.label(text=_t("新建的工程被改过之后会变成未保存状态，退出时会提示保存。"),
                 icon="ERROR")

    if not len(prefs.defaults):
        layout.label(text=_t("还没有保存任何默认值。"), icon="BLANK1")
        _draw_backup_buttons(layout)
        return

    for group_name, entries in _grouped_items(prefs):
        group_box = layout.box()
        header = group_box.row()
        header.label(text="%s（%d）" % (group_name, len(entries)), icon="DOT")
        for index, item in entries:
            _draw_default_row(group_box, item, index)

    bottom = layout.box()
    bottom.label(text=_t("想立刻改动当前文件里已有的数据："), icon="ERROR")
    bottom.operator("dshpd.apply_all_to_existing", icon="FILE_REFRESH")

    _draw_backup_buttons(layout)


# --------------------------------------------------------------------------
# 操作符
# --------------------------------------------------------------------------

class DSHPD_OT_save_from_button(bpy.types.Operator):
    """把被右键的这个属性，当前的值保存为默认值"""

    bl_idname = "dshpd.save_from_button"
    bl_label = _t("保存为默认值")
    bl_description = _t("把当前值记为默认值，之后新建的同类数据会自动套用")
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return _ctx_triple(context) is not None

    def execute(self, context):
        triple = _ctx_triple(context)
        prefs = _prefs()
        if triple is None or prefs is None:
            return {"CANCELLED"}

        struct, prop_id, index = triple
        id_type, node_key = _lookup_key(struct, prop_id)
        item = _find_item(prefs, id_type, prop_id, index, node_key)

        rna_prop = struct.bl_rna.properties.get(prop_id)
        if rna_prop is not None:
            # 情况一：数据块的直接属性
            if not self._save_direct(prefs, struct, rna_prop, prop_id, index, item):
                return {"CANCELLED"}
            saved = _find_item(prefs, id_type, prop_id, index)
        else:
            # 情况二：节点插槽这类子结构路径
            saved = item if item is not None else prefs.defaults.add()
            ok, reason = _capture_path_item(saved, struct, prop_id, index)
            if not ok:
                if item is None:
                    prefs.defaults.remove(len(prefs.defaults) - 1)
                self.report({"WARNING"}, reason or _t("无法把这个属性存成默认值"))
                return {"CANCELLED"}

        coll_name = _collection_of(saved.id_type)
        if coll_name is not None and coll_name not in _WATCHED:
            _WATCHED[coll_name] = {
                obj.as_pointer(): obj.name for obj in getattr(bpy.data, coll_name)
            }

        # 立刻应用到刚右键的这一个，给出即时反馈
        _apply_item(saved, struct)
        _mark_prefs_dirty()

        message = _t("已保存：%s · %s = %s") % (_owner_display_name(saved),
                                            _prop_display_name(saved),
                                            _value_display(saved))
        self.report({"INFO"}, message)
        return {"FINISHED"}

    def _save_direct(self, prefs, struct, rna_prop, prop_id, index, item):
        ident = struct.bl_rna.identifier
        if _collection_of(ident) is None:
            self.report({"WARNING"},
                        _t("「%s」属于节点/插槽/修改器这类子结构，没有对应的数据类型，"
                        "不能作为跨对象的默认值") % struct.bl_rna.name)
            return False
        if rna_prop.is_readonly:
            self.report({"WARNING"}, _t("「%s」是只读属性，不能设默认值") % rna_prop.name)
            return False
        blocked = _blocked_reason(prop_id)
        if blocked:
            self.report({"WARNING"}, blocked)
            return False
        if rna_prop.type in {'POINTER', 'COLLECTION'}:
            self.report({"WARNING"}, _t("「%s」是数据引用，不能设默认值") % rna_prop.name)
            return False
        array_length = _array_len(rna_prop)
        if array_length > 4:
            self.report({"WARNING"}, _t("「%s」有 %d 个分量，暂不支持")
                        % (rna_prop.name, array_length))
            return False

        try:
            captured = _capture_value(struct, rna_prop, index)
        except Exception as exc:  # noqa: BLE001
            self.report({"WARNING"}, _t("读取属性失败：%s") % exc)
            return False

        target = item if item is not None else prefs.defaults.add()
        target.is_path = False
        target.id_type = ident
        target.owner_name = struct.bl_rna.name
        target.prop_id = prop_id
        target.prop_name = rna_prop.name
        target.prop_index = index
        target.enabled = True
        if not _store_value(target, rna_prop, captured):
            self.report({"WARNING"}, _t("不支持的属性类型：%s") % rna_prop.type)
            return False
        return True


class DSHPD_OT_remove_from_button(bpy.types.Operator):
    """删除被右键属性的默认值"""

    bl_idname = "dshpd.remove_from_button"
    bl_label = _t("移除该默认值")
    bl_description = _t("删除这个属性的默认值")
    bl_options = {"INTERNAL"}

    def execute(self, context):
        triple = _ctx_triple(context)
        prefs = _prefs()
        if triple is None or prefs is None:
            return {"CANCELLED"}
        struct, prop_id, index = triple
        id_type, node_key = _lookup_key(struct, prop_id)
        item = _find_item(prefs, id_type, prop_id, index, node_key)
        if item is None:
            self.report({"WARNING"}, _t("这个属性没有保存过默认值"))
            return {"CANCELLED"}
        for i, candidate in enumerate(prefs.defaults):
            if candidate == item:
                prefs.defaults.remove(i)
                break
        _mark_prefs_dirty()
        self.report({"INFO"}, _t("已移除该默认值"))
        return {"FINISHED"}


class DSHPD_OT_delete_item(bpy.types.Operator):
    """删除列表里的一条默认值"""

    bl_idname = "dshpd.delete_item"
    bl_label = _t("删除")
    bl_options = {"INTERNAL"}

    index: IntProperty()

    def execute(self, context):
        prefs = _prefs()
        if prefs is None or not (0 <= self.index < len(prefs.defaults)):
            return {"CANCELLED"}
        prefs.defaults.remove(self.index)
        _mark_prefs_dirty()
        return {"FINISHED"}


class DSHPD_OT_apply_to_existing(bpy.types.Operator):
    """把这条默认值套用到当前文件里所有同类数据"""

    bl_idname = "dshpd.apply_to_existing"
    bl_label = _t("应用到现有数据")
    bl_description = (_t("把当前文件里所有同类数据都改成这个值。"
                      "会改动已有数据且不可撤销，点开后会有确认说明"))
    bl_options = {"INTERNAL"}

    index: IntProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=440)

    def draw(self, context):
        layout = self.layout
        prefs = _prefs()
        if prefs is None or not (0 <= self.index < len(prefs.defaults)):
            layout.label(text=_t("没有可应用的项目"))
            return
        item = prefs.defaults[self.index]
        count = _count_targets(item)
        layout.label(text=_t("将写入当前文件里所有「%s」，共 %d 个。")
                     % (_owner_display_name(item), count), icon="ERROR")
        layout.label(text="%s  →  %s" % (_prop_display_name(item),
                                         _value_display(item)))
        layout.label(text=_t("已有的这些数据会被直接改写，且不能用 Ctrl+Z 撤销。"))
        layout.label(text=_t("只想影响以后新建的数据，就不要点这里。"), icon="INFO")

    def execute(self, context):
        prefs = _prefs()
        if prefs is None or not (0 <= self.index < len(prefs.defaults)):
            return {"CANCELLED"}
        item = prefs.defaults[self.index]
        if _collection_of(item.id_type) is None:
            self.report({"WARNING"}, _t("找不到对应的数据类型"))
            return {"CANCELLED"}
        count = _apply_to_existing(item)
        self.report({"INFO"}, _t("已套用到 %d 个现有数据") % count)
        return {"FINISHED"}


class DSHPD_OT_apply_all_to_existing(bpy.types.Operator):
    """把所有启用的默认值，一次性套用到当前文件里已有的数据"""

    bl_idname = "dshpd.apply_all_to_existing"
    bl_label = _t("全部应用到当前文件")
    bl_description = (_t("把所有启用的默认值一次性写入当前文件里已有的同类数据。"
                      "会改动已有数据且不可撤销，点开后会有确认说明"))
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=470)

    def draw(self, context):
        layout = self.layout
        prefs = _prefs()
        if prefs is None or not len(prefs.defaults):
            layout.label(text=_t("还没有保存任何默认值"), icon="BLANK1")
            return
        enabled = [item for item in prefs.defaults if item.enabled]
        if not enabled:
            layout.label(text=_t("所有默认值都被停用了"), icon="BLANK1")
            return
        layout.label(text=_t("将把 %d 条默认值写入当前文件的现有数据：")
                     % len(enabled), icon="ERROR")
        for item in enabled[:8]:
            layout.label(text="    %s · %s  →  %s"
                         % (_owner_display_name(item),
                            _prop_display_name(item),
                            _value_display(item)))
        if len(enabled) > 8:
            layout.label(text=_t("    …… 还有 %d 条") % (len(enabled) - 8))
        layout.label(text=_t("已有的这些数据会被直接改写，且不能用 Ctrl+Z 撤销。"))
        layout.label(text=_t("只想影响以后新建的数据，就不要点这里。"), icon="INFO")

    def execute(self, context):
        prefs = _prefs()
        if prefs is None:
            return {"CANCELLED"}
        total = _apply_all_to_existing()
        self.report({"INFO"}, _t("已套用 %d 处") % total)
        return {"FINISHED"}


class DSHPD_OT_edit_enum(bpy.types.Operator):
    """弹出枚举值菜单，供列表里某一行选择"""

    bl_idname = "dshpd.edit_enum"
    bl_label = _t("选择值")
    bl_options = {"INTERNAL"}

    index: IntProperty()

    def invoke(self, context, event):
        prefs = _prefs()
        if prefs is None or not (0 <= self.index < len(prefs.defaults)):
            return {"CANCELLED"}
        item = prefs.defaults[self.index]
        entries = _enum_pairs(item)
        index = self.index
        title = _prop_display_name(item)

        def draw(menu_self, _context):
            for identifier, label in entries:
                op = menu_self.layout.operator("dshpd.set_enum_value", text=label)
                op.identifier = identifier
                op.index = index

        context.window_manager.popup_menu(draw, title=title)
        return {"FINISHED"}


class DSHPD_OT_set_enum_value(bpy.types.Operator):
    """从下拉里选定一个枚举值"""

    bl_idname = "dshpd.set_enum_value"
    bl_label = _t("设定值")
    bl_options = {"INTERNAL"}

    identifier: StringProperty()
    index: IntProperty(default=-1)

    def execute(self, context):
        prefs = _prefs()
        if prefs is None or not (0 <= self.index < len(prefs.defaults)):
            return {"CANCELLED"}
        prefs.defaults[self.index].value_str = self.identifier
        return {"FINISHED"}


# --------------------------------------------------------------------------
# 导出 / 导入操作符
# --------------------------------------------------------------------------

class DSHPD_OT_export_settings(bpy.types.Operator, ExportHelper):
    """把所有默认值导出成 JSON 文件，方便备份或带到另一台机器"""

    bl_idname = "dshpd.export_settings"
    bl_label = _t("导出")
    bl_description = _t("把所有默认值和开关状态导出成 .json 文件")
    bl_options = {"INTERNAL"}

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def invoke(self, context, event):
        # 默认文件名：插件名-预设-日期（用户仍可在文件浏览器里改）
        if not self.filepath:
            self.filepath = _default_pack_filename()
        return ExportHelper.invoke(self, context, event)

    def execute(self, context):
        prefs = _prefs()
        if prefs is None:
            return {"CANCELLED"}

        pack_name = os.path.splitext(os.path.basename(self.filepath))[0]
        payload = {
            "format": _FILE_FORMAT,
            "format_version": _FILE_FORMAT_VERSION,
            "pack": {
                "name": pack_name,
                "author": _ADDON_AUTHOR,
                "addon_version": _addon_version_string(),
                "blender_version": bpy.app.version_string,
                "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
                "count": len(prefs.defaults),
            },
            "settings": {
                "auto_apply_on_load": bool(prefs.auto_apply_on_load),
            },
            "defaults": [_item_to_dict(item) for item in prefs.defaults],
        }

        try:
            with open(self.filepath, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
        except (OSError, TypeError, ValueError) as exc:
            self.report({"ERROR"}, _t("写入失败：%s") % exc)
            return {"CANCELLED"}

        self.report({"INFO"}, _t("已导出 %d 条默认值到 %s")
                    % (len(prefs.defaults), self.filepath))
        return {"FINISHED"}


class DSHPD_OT_import_settings(bpy.types.Operator, ImportHelper):
    """从 JSON 文件读回默认值"""

    bl_idname = "dshpd.import_settings"
    bl_label = _t("导入")
    bl_description = _t("从 .json 文件读回默认值和开关状态")
    bl_options = {"INTERNAL"}

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    mode: EnumProperty(
        name=_t("方式"),
        items=_import_mode_items,
        default=0,  # 动态枚举的 default 必须是索引：0 = MERGE
    )

    def execute(self, context):
        global _PENDING_IMPORT

        prefs = _prefs()
        if prefs is None:
            return {"CANCELLED"}

        try:
            with open(self.filepath, "r", encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, _t("读取失败：%s") % exc)
            return {"CANCELLED"}

        if not isinstance(payload, dict) or payload.get("format") != _FILE_FORMAT:
            self.report({"ERROR"}, _t("这不是「属性默认值」导出的预设包"))
            return {"CANCELLED"}

        try:
            file_version = int(payload.get("format_version",
                                           _FILE_FORMAT_VERSION_MIN))
        except (TypeError, ValueError):
            file_version = _FILE_FORMAT_VERSION_MIN
        if file_version > _FILE_FORMAT_VERSION:
            self.report({"ERROR"},
                        _t("这个预设包来自更新的版本（格式 %d），请先升级插件")
                        % file_version)
            return {"CANCELLED"}

        entries = payload.get("defaults")
        if not isinstance(entries, list):
            self.report({"ERROR"}, _t("预设包里没有默认值列表"))
            return {"CANCELLED"}

        # 先全部校验，再写入：中途失败也不会留下半套设置
        normalized = []
        skipped = 0
        for data in entries:
            entry = _normalize_entry(data)
            if entry is None:
                skipped += 1
            else:
                normalized.append(entry)

        if not normalized:
            self.report({"ERROR"},
                        _t("预设包里没有可用的条目（%d 条无法识别）") % skipped)
            return {"CANCELLED"}

        pending = {
            "entries": normalized,
            "pack": payload.get("pack") or {},
            "settings": payload.get("settings") or {},
            "skipped": skipped,
            "replace": self.mode == "REPLACE",
            "conflicts": [],
            "new": 0,
            "same": 0,
        }

        if self.mode == "REPLACE":
            _PENDING_IMPORT = pending
            try:
                bpy.ops.dshpd.import_confirm_replace("INVOKE_DEFAULT")
            except RuntimeError:
                _PENDING_IMPORT = None
                self.report({"ERROR"}, _t("无法打开确认对话框，已取消导入"))
                return {"CANCELLED"}
            return {"FINISHED"}

        # 合并模式：先算清楚哪些会覆盖、哪些是新增、哪些完全一致
        pending["conflicts"], pending["new"], pending["same"] = _scan_conflicts(
            prefs, normalized)

        if not pending["conflicts"]:
            _PENDING_IMPORT = pending
            result = _apply_pending("OVERWRITE")
            if result is None:
                self.report({"ERROR"}, _t("无法写入偏好设置"))
                return {"CANCELLED"}
            self.report({"INFO"}, _t("新增 %d 条，更新 %d 条")
                        % (result["added"], result["updated"]))
            return {"FINISHED"}

        _PENDING_IMPORT = pending
        try:
            bpy.ops.dshpd.import_confirm("INVOKE_DEFAULT")
        except RuntimeError:
            _PENDING_IMPORT = None
            self.report({"ERROR"}, _t("无法打开确认对话框，已取消导入"))
            return {"CANCELLED"}
        return {"FINISHED"}


class DSHPD_OT_import_confirm(bpy.types.Operator):
    """导入前确认：有冲突时让用户选择怎么处理"""

    bl_idname = "dshpd.import_confirm"
    bl_label = _t("确认导入")
    bl_options = {"INTERNAL"}

    mode: EnumProperty(
        name=_t("处理方式"),
        items=_confirm_mode_items,
        default=0,  # 动态枚举的 default 必须是索引：0 = OVERWRITE
    )
    show_all: BoolProperty(name=_t("显示全部"), default=False)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=620)

    def draw(self, context):
        layout = self.layout
        pending = _PENDING_IMPORT
        if pending is None:
            layout.label(text=_t("没有待导入的数据"), icon="ERROR")
            return

        pack = pending["pack"]
        if pack:
            layout.label(text=_t("导入「%s」（%s，插件 %s）") % (
                pack.get("name") or _t("未命名"),
                pack.get("author") or _t("未知作者"),
                pack.get("addon_version") or "?"))

        conflicts = pending["conflicts"]
        layout.label(text=_t("有 %d 条已有不同的值或启停状态：") % len(conflicts),
                     icon="ERROR")
        limit = len(conflicts) if self.show_all else min(10, len(conflicts))
        box = layout.box()
        for record in conflicts[:limit]:
            row = box.row()
            row.label(text=record["label"])
            row.label(text="%s  →  %s" % (record["old"], record["new"]))
        if len(conflicts) > 10:
            layout.prop(self, "show_all", toggle=True,
                        text=_t("显示全部信息（共 %d 条）") % len(conflicts))

        layout.label(text=_t("另有新增 %d 条，完全一致 %d 条")
                     % (pending["new"], pending["same"]))
        layout.prop(self, "mode", expand=True)

    def execute(self, context):
        result = _apply_pending(self.mode)
        if result is None:
            return {"CANCELLED"}
        if result["aborted"]:
            self.report({"INFO"}, _t("已终止，没有做任何改动"))
            return {"FINISHED"}
        message = _t("新增 %d 条，更新 %d 条") % (result["added"], result["updated"])
        if result["skipped"]:
            message += _t("，跳过 %d 条冲突项") % result["skipped"]
        self.report({"INFO"}, message)
        return {"FINISHED"}

    def cancel(self, context):
        global _PENDING_IMPORT
        _PENDING_IMPORT = None


class DSHPD_OT_import_confirm_replace(bpy.types.Operator):
    """替换模式会清空现有默认值，先确认一次"""

    bl_idname = "dshpd.import_confirm_replace"
    bl_label = _t("确认替换")
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=480)

    def draw(self, context):
        layout = self.layout
        pending = _PENDING_IMPORT
        prefs = _prefs()
        if pending is None or prefs is None:
            layout.label(text=_t("没有待导入的数据"), icon="ERROR")
            return
        layout.label(text=_t("替换模式会先清空现有的 %d 条默认值。")
                     % len(prefs.defaults), icon="ERROR")
        layout.label(text=_t("然后写入预设包里的 %d 条。") % len(pending["entries"]))
        layout.label(text=_t("这个操作不能用 Ctrl+Z 撤销。"))

    def execute(self, context):
        result = _apply_pending("OVERWRITE")
        if result is None:
            return {"CANCELLED"}
        self.report({"INFO"}, _t("已替换：新增 %d 条") % result["added"])
        return {"FINISHED"}

    def cancel(self, context):
        global _PENDING_IMPORT
        _PENDING_IMPORT = None


# --------------------------------------------------------------------------
# 偏好设置
# --------------------------------------------------------------------------

class DSHPD_AddonPreferences(bpy.types.AddonPreferences):
    bl_idname = ADDON_ID

    defaults: CollectionProperty(type=DSHPD_DefaultItem)
    auto_apply_on_load: BoolProperty(
        name=_t("新建工程时自动应用"),
        default=False,
        update=_on_setting_changed,
        description=(_t("新建工程（含启动时的默认场景）后，自动把已保存的默认值"
                     "套用到该工程里已有的同类数据上。打开已有工程不受影响")),
    )

    def draw(self, context):
        _draw_panel(self.layout, self)


# --------------------------------------------------------------------------
# 右键菜单
# --------------------------------------------------------------------------

def _draw_button_context_menu(self, context):
    triple = _ctx_triple(context)
    if triple is None:
        return
    prefs = _prefs()
    if prefs is None:
        return
    struct, prop_id, index = triple
    layout = self.layout
    layout.separator()
    layout.operator("dshpd.save_from_button", text=_t("保存为默认值"), icon="PRESET")
    id_type, node_key = _lookup_key(struct, prop_id)
    if _find_item(prefs, id_type, prop_id, index, node_key) is not None:
        layout.operator("dshpd.remove_from_button", text=_t("移除该默认值"), icon="X")


# --------------------------------------------------------------------------
# Handler：新建数据块自动套用默认值
# --------------------------------------------------------------------------

def _snapshot(coll_name):
    collection = getattr(bpy.data, coll_name, None)
    if collection is None:
        return None
    return {obj.as_pointer(): obj.name for obj in collection}


def _watched_collections(prefs):
    """只看有默认值涉及的那几个集合，没涉及就完全不扫。"""
    names = set()
    for item in prefs.defaults:
        if not item.enabled:
            continue
        coll_name = _collection_of(item.id_type)
        if coll_name:
            names.add(coll_name)
    return names


def _init_snapshot():
    """把当前文件里已有的数据全部登记为"已存在"，之后不再动它们。"""
    global _WATCHED
    _WATCHED = {}
    if not _data_ready():
        return False
    prefs = _prefs()
    if prefs is None:
        return True
    for coll_name in _watched_collections(prefs):
        snapshot = _snapshot(coll_name)
        if snapshot is not None:
            _WATCHED[coll_name] = snapshot
    return True


@persistent
def _on_depsgraph_update(scene=None, depsgraph=None):
    global _APPLYING
    if _APPLYING:
        return
    if not _READY and not _ensure_ready():
        return
    prefs = _prefs()
    if prefs is None or not len(prefs.defaults):
        return

    for coll_name in _watched_collections(prefs):
        collection = getattr(bpy.data, coll_name, None)
        if collection is None:
            continue
        current = len(collection)
        previous = _WATCHED.get(coll_name)
        if previous is None:
            # 第一次见到这个集合：只登记，不当成新建
            _WATCHED[coll_name] = {obj.as_pointer(): obj.name for obj in collection}
            continue
        if len(previous) == current:
            # 绝大多数帧都会走到这里，只做一次 len 比较，开销可忽略
            continue

        # 数量变了才做全量比对
        fresh = {obj.as_pointer(): obj for obj in collection}
        known = set(previous)
        newcomers = [obj for pointer, obj in fresh.items() if pointer not in known]
        _WATCHED[coll_name] = {p: obj.name for p, obj in fresh.items()}

        if not newcomers:
            continue
        _APPLYING = True
        try:
            for data_block in newcomers:
                _apply_to_struct(data_block)
        finally:
            _APPLYING = False


@persistent
def _on_load_post(*args):
    """打开文件后重建快照；开了自动应用就把默认值刷到已有数据上。"""
    global _READY, _TYPE_MAP
    _READY = False
    _TYPE_MAP = {}
    if not _ensure_ready():
        _schedule_init()
        return
    _maybe_apply_on_load()


# --------------------------------------------------------------------------
# 注册
# --------------------------------------------------------------------------

_classes = (
    DSHPD_DefaultItem,
    DSHPD_AddonPreferences,
    DSHPD_OT_save_from_button,
    DSHPD_OT_remove_from_button,
    DSHPD_OT_delete_item,
    DSHPD_OT_apply_to_existing,
    DSHPD_OT_apply_all_to_existing,
    DSHPD_OT_edit_enum,
    DSHPD_OT_set_enum_value,
    DSHPD_OT_export_settings,
    DSHPD_OT_import_settings,
    DSHPD_OT_import_confirm,
    DSHPD_OT_import_confirm_replace,
)


def register():
    global _READY, _TYPE_MAP
    for cls in _classes:
        bpy.utils.register_class(cls)

    _menu = getattr(bpy.types, "UI_MT_button_context_menu", None)
    if _menu is None:
        print(_t("[属性默认值] 当前版本没有 UI_MT_button_context_menu，右键入口不可用"))
    else:
        _menu.append(_draw_button_context_menu)

    bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph_update)
    bpy.app.handlers.load_post.append(_on_load_post)

    # 安装插件的那一瞬间 bpy.data 仍是受限的，初始化要等回到正常上下文
    try:
        ready = _ensure_ready()
    except Exception:  # 初始化问题绝不能阻断插件启用
        print(_t("[属性默认值] 初始化延后处理"))
        ready = False
    if ready:
        _maybe_apply_on_load()
    else:
        _schedule_init()


def unregister():
    global _READY
    _READY = False

    try:
        bpy.app.timers.unregister(_ensure_ready_timer)
    except (ValueError, RuntimeError):
        pass

    for handler, handler_list in (
        (_on_depsgraph_update, bpy.app.handlers.depsgraph_update_post),
        (_on_load_post, bpy.app.handlers.load_post),
    ):
        try:
            handler_list.remove(handler)
        except ValueError:
            pass

    try:
        bpy.types.UI_MT_button_context_menu.remove(_draw_button_context_menu)
    except (AttributeError, ValueError):
        pass

    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
