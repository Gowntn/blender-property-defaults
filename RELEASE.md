# 上架与发布清单

三个渠道要的东西不一样，逐条列清楚。**"已完成"**的是这次已经替你生成好的。

---

## 三个渠道的差异

| | GitHub | Blender Extensions Platform | Superhive（原 Blender Market） |
|---|---|---|---|
| 收费 | 免费 | 只能免费 | 可免费可收费 |
| 产物 | 源码 + Release 里的 zip | **必须是扩展格式 zip** | 同上，zip 即可 |
| 审核 | 无 | 有（官方审核，含自动校验） | 有（人工审核，图片不合格是头号拒稿原因） |
| 许可要求 | 建议 GPL | **强制 OSI 许可 + GPL 兼容** | 允许卖 GPL 软件，但买家要能拿到源码 |
| 主要成本 | 文档 | 文案 + 审核等待 | 图片素材（5 张起）+ 文案 |

---

## 一、GitHub

### 已完成

- `README.md`（英文，含支持范围表）、`README.zh-CN.md`（中文）
- `LICENSE`（GPL-3.0-or-later 全文，取自 Blender 官方 spdx 目录）
- `CHANGELOG.md`、`.gitignore`、`build.cmd`
- 扩展源码已按规范放在 `property_defaults/`，可直接构建

### 你需要做

1. 建仓库，建议名 `blender-property-defaults`
2. 推代码：

```bash
cd "属性默认值插件"
git init
git add .
git commit -m "feat: property defaults 1.7.0"
git branch -M main
git remote add origin https://github.com/<你的用户名>/blender-property-defaults.git
git push -u origin main
```

3. 打 tag 并把 zip 作为 Release 附件：

```bash
git tag -a v1.7.0 -m "1.7.0"
git push origin v1.7.0
```

然后 Releases → Draft a new release → 选中 tag → 上传 `dist/property_defaults-1.7.0.zip`。

4. 仓库设置里补：
   - About 描述：`Right-click any property to save it as a default for new data. Blender 5.3+`
   - Topics：`blender` `blender-addon` `blender-extension` `workflow` `productivity`
   - 勾选 Releases 页显示

> README 里的 `../../releases` 链接是相对路径，仓库建好后会自动指向你的 Release 页。

---

## 二、Blender Extensions Platform

网址：https://extensions.blender.org

### 已完成

- `property_defaults/blender_manifest.toml`，并通过官方工具校验：

```
Success parsing TOML in dist/property_defaults-1.7.0.zip
```

- 许可写成 `SPDX:GPL-3.0-or-later`，满足平台的 OSI + GPL 兼容要求
- 标签用了平台白名单里的 `Material` / `User Interface` / `Pipeline`
  （`Workflow` 不在白名单，已被校验器拒掉，别再加）
- 没有申请任何 `[permissions]`（插件不联网、不读写外部文件），审核会快一些

### 你需要做

1. 用 Blender ID 登录（和 Blender 论坛同账号）
2. 上传 `dist/property_defaults-1.7.0.zip`
3. 填表，可直接用下面这段：

**Tagline**（≤64 字符，已用完）
```
Right-click any property to set a default for new data
```

**Description**
```
Blender has no generic way to say "every new material should use Displacement and Bump".
This add-on adds one: right-click any writable property and save its current value as a default.
New data-blocks then pick it up automatically.

• Works on 39 data types: materials, objects, lights, cameras, meshes, scenes, worlds…
• Also handles node sockets (Principled BSDF ▸ Metallic), surviving node renames.
• Grouped preferences panel with inline value editing, per-entry enable/disable and delete.
• Optional: apply defaults to the data already in a newly created project.
• Opening an existing .blend is never modified.

Requires Blender 5.3 or newer.
```

4. 提交后等审核。之后发新版走同页面 **Upload New Version**，版本号必须比上一版大。

---

## 三、Superhive（原 Blender Market）

网址：https://superhivemarket.com

### 已完成

- 可直接上传的 `dist/property_defaults-1.7.0.zip`
- 英文文案（上面那段 Description 可直接用）

### 你需要做

1. 注册创作者账号（收款信息要提前填）
2. **准备图片——这是最容易被拒的一环**，按官方要求：
   - Featured Image：**2:1 比例**，最小 **1200 × 600**，JPG，**< 5 MB**，尽量不要加太多文字叠层
   - 除封面外再放 **4～6 张** gallery 图，合计**至少 5 张**，全部 ≥1200px 宽、2:1
     （1920×1080 是 16:9，会被拒）
3. 填产品页：名称、价格、描述、文档、支持邮箱
4. 提交审核

参考：[How to Upload Your Products](https://support.superhivemarket.com/article/41-how-to-upload-products)、
[General Product Guidelines](https://support.superhivemarket.com/article/253-general-product-guidelines-for-uploading-products)、
[Why Products Get Rejected](https://support.superhivemarket.com/article/186-why-products-get-rejected)

### 截图拍什么（5 张，全部 1200×600）

| # | 内容 | 要点 |
|---|---|---|
| 1 | 右键菜单特写 | 材质「置换方法」上右键，菜单底部「保存为默认值」高亮 |
| 2 | 偏好面板总览 | 分组列表 + 两个「应用」按钮，中文界面更有辨识度 |
| 3 | 前后对比 | 左：新建材质的置换方式是「仅凹凸」；右：装插件后是「置换与凹凸」 |
| 4 | 节点插槽 | 原理化 BSDF 金属度右键保存，面板里显示 `原理化 BSDF ▸ 金属度` |
| 5 | 开关与确认框 | 「新建工程时自动应用」开启状态 + 应用确认框（说明影响范围） |

> 截图建议用 Blender 自带截图（`Window ▸ Save Screenshot`），不要用手机拍屏。

---

## 上架前自检

- [ ] `build.cmd` 跑通，输出 `Success parsing TOML`
- [ ] 全新配置下装 zip 能启用（`Edit ▸ Preferences ▸ Get Extensions ▸ Install from Disk`）
- [ ] 旧的单文件版插件已停用（否则右键菜单出现两份）
- [ ] 右键任意属性 → 保存 → 新建数据 → 值生效
- [ ] 打开一个已有工程，确认没有被自动改动
- [ ] 中文 / 英文界面各看一次面板（类型名、属性名要跟着变）
- [ ] 卸载插件后，右键菜单项消失、不再报错

---

## 版本号怎么升

改三处，保持一致：

1. `property_defaults/blender_manifest.toml` → `version`（决定插件列表和平台的版本）
2. `property_defaults/__init__.py` → `_ADDON_VERSION`（写进预设包的 `addon_version`）
3. `CHANGELOG.md` 增加一节

> 注意：扩展格式下**不要写 `bl_info`**。Blender 加载扩展时会 `del mod.bl_info`，
> 运行期引用它会直接 `NameError`，同时还会打印 "bl_info will be ignored" 警告。

然后 `build.cmd` 重新打包。

### 关于插件名与描述的语言

插件列表里的名字和描述是从 `blender_manifest.toml` 直接读的，**没有按语言切换的机制**。
所以只能在 manifest 里写死。当前用的是中英双语：

```toml
name = "Property Defaults (属性默认值)"
tagline = "右键保存任意属性为默认值 / Right-click to save property defaults"
```

想要纯中文或纯英文，改这两行即可，但只对一种语言友好。
