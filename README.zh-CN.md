# Prototype-first UI

[English](README.md)

面向通用 AI Agent 的技能，帮助产品做出好用、有品位的界面。它不是一套风格包：
它从人如何感知和操作出发做判断，并在进入生产之前，
先在渲染出来的原型上把结果证明给你看。

它可以伴随产品的整个生命周期：

| 你现在有的 | 技能做什么 |
|---|---|
| 只有想法，还没有界面 | 梳理成简报，探索真正不同的方向，把选定的方向做成原型 |
| 已有界面，需要改进 | 评审渲染结果，直接修复缺陷，改动先做原型 |
| 要彻底重构 | 审计现状，探索方向，按切片逐步替换 |
| 有产品但没有原型 | 建立一份与线上一致的基线原型，此后每次改动都从原型开始 |
| 一次变更，或两边出现偏差 | 先改原型、按原型实现；不一致时分类并对齐 |

适用于任何产品界面：Web 应用、网站与落地页、数据看板、iOS / Android / 桌面应用、
浏览器扩展、CLI/TUI。它明确不做幻灯片、文档、打印版式和邮件。

一个 `SKILL.md` 按需求只加载少量相关参考文档。工具都是可选的、仅依赖标准库的 Python；
任何能读写文件的 Agent 不用工具也能按技能执行。

## 全过程

```text
想法 ─ 梳理 ─┐
             ├─ 探索 ─ 原型 ─ 打磨 ─ 评审 ─ 批准 ─ 实现 ─ 验证
产品 ─ 审计 ─ 对齐 ┘    │       │                            │
                   在真实维度  状态 → 交互              变更：先改原型
                   上分化的变体 → 动效 → 压力测试       同步：对齐偏差
```

## Agent 能得到什么

- **每个模式一页。** [工作流](references/workflow.md)只负责分流，指向十二份短的操作页；
  每页写明 Agent 负责什么、步骤、可核对的完成条件和汇报内容。新会话用 `pfui.py status`
  就知道自己在哪一页。
- **七条原则**：规则背后的依据，遇到规则没覆盖的情况也能自己推理。
- **新产品或推翻重做时停四次**：确认定题、从两三个真实方向里选一个、冻结设计语言
  （一张实时规范页加一个做到位的界面）、再铺开其余界面。`pfui.py check` 会报出越过停顿的工作。
- **用大白话评审**：预览链接、带状态表的变更说明，以及不懂设计也能回答的问题。
  Agent 只报告能量化的结果，从不给界面好不好看打分，这个判断属于评审人。
- **不留浏览器默认外观**：原生元素保留行为，外观全部按令牌绘制，
  包括下拉框展开的列表、复选框和滚动条。
- **界面模式**：干活（Operate）、说服（Persuade）、阅读（Read）、体验（Experience）
  决定字体、密度、色彩、动效和新意怎么用。日常工具和落地页不按同一套规则评判。
- **一个工作循环**：定位、分流、定方向、构建、打磨、渲染与评审、交付，
  并用固定格式区分“已验证”和“未验证”。
- **变体探索**：在真实维度上分化的命名方向，每个都完整可用；通过切换器逐个全尺寸审阅，
  切换器本身从不给被审阅的界面加动画。
- **动效**：先过一道门槛，决定它到底该不该动（频率、目的、功能），再谈配方：
  工具、属性、曲线、时长、弹簧、可打断性、编排、减弱动效、性能；
  动效审计既会加，也同样会删。
- **交互**：按下即反馈、键盘路径、浮层行为、1:1 跟手并带着松手速度收尾的手势，
  以及让网页在手机上“像装上去的应用”的那些细小修复。
- **组件配方**：纯 HTML、CSS 和 JavaScript 写成（菜单、提示、对话框、可拖拽抽屉、
  轮播、通知、折叠、标签页、列表增删、弹簧），带脚本的配方都在真实浏览器里跑过，
  并附有迁移到任意框架的对照表。
- **Web 平台优先**：先用原生 `dialog`、`popover`、`details` 和滚动吸附，再考虑库；
  对较新特性有明确的支持策略；表单、无障碍细节，以及把性能当作体验的一部分。
- **压力测试**：一份“真实可能出现”的最坏数据目录、对应的故障特征和修复方法，
  通过与演示数据相同的入口切换进去。
- **数据看板**：把“什么算问题”写成数字规则、编码阶梯、颜色强度朝问题方向增长、
  诚实的涨跌标记，以及已知总数核对。
- **落地页与文案**：一个提议、一类受众、一个动作；用事实清单决定页面能说什么；
  把文案的“AI 味”当作评审证据。
- **质量标准与评审**：层级、字体、色彩与对比度、状态、无障碍、国际化；
  用“每个维度都要做决定”取代审美禁令；中文与双语界面；评审先看渲染结果再看 lint，
  能核对的逐项给出证据，发现分为 P0 到 P3，其余交给评审人判断。
- **平台规范**：Web、iOS/iPadOS、Android、macOS、Windows、Linux、浏览器扩展、
  CLI/TUI、电视、手表和空间计算。
- **起步设计系统**：207 个 DTCG 令牌（亮色/暗色双模式），声明了 58 组对比度配对
  （共 116 项检查）全部通过；组件放在 cascade layer 中，自带按压反馈、动效令牌、
  减弱动效的底线和触屏默认值，附带实时预览页；另有应用和网站原型脚手架。
- **工具**（`scripts/pfui.py`）：环境诊断、进度状态、脚手架、本地审阅台、一键检查、
  48 条设计 lint 规则、原型与生产截图的并排对照，以及从同一份令牌生成 CSS、iOS、Android、Flutter 的管线。
- **治理机制**：内容防火墙（需求说明永远不会变成界面文案）、两条通道的门禁
  （设计变更需要已批准的原型；缺陷修复可以直接改生产代码）、不可信媒体策略、脱敏示例数据。

## 快速开始

在目标项目中安装技能后（见下文）：

```sh
S=.agents/skills/prototype-first-ui/scripts
python $S/pfui.py doctor                                   # 这台机器能验证什么？
python $S/pfui.py init system --name "Harbor"              # 令牌、组件、预览页
python $S/pfui.py init app --name "Orders" --platform ios  # 原型骨架：状态、数据集、动效令牌、规范页
python $S/pfui.py serve designs --open                     # 评审工作台，http://127.0.0.1:8765/__pfui/
python $S/pfui.py check                                    # 记录、令牌、对比度、lint
```

AI 按"轮"提交工作（`pfui.py submit`），你在评审工作台里看：切换状态、变体、
数据集、主题、平台和宽度，以四分之一速度或减弱模式播放动效，查看和上一轮相比
改了什么，点一下画面上的元素写批注，然后批准或要求修改。工作台有中文界面。
每个状态也有固定的地址：

```text
index.html?state=empty&theme=dark&platform=ios
index.html?variant=dense&data=worst&motion=slow
```

然后这样对 Agent 说：

```text
$prototype-first-ui explore
用我们的令牌和同一份数据，给邀请页做三个真正不同的方案，并告诉我每个方案的代价。
```

## 模式

| 模式 | 产出 |
|---|---|
| `shape` | 为还没有界面的想法写出并确认简报：用户、任务、频率、页面、承诺 |
| `explore` | 在真实维度上分化的命名变体，可切换审阅，附取舍对照表 |
| `prototype` | 页面、流程和组件，每个状态、变体和数据集都有独立链接 |
| `critique` | 以证据支撑的逐项核对、分级的发现，以及交给评审人的问题 |
| `optimize` | 动效审计、交互评审、触屏、平台或文案检查、压力测试的发现清单 |
| `adopt` | 与线上一致的基线原型，并映射到对应的路由和文件 |
| `system` | 令牌、主题、组件、预览页和使用说明 |
| `audit`、`approve`、`implement`、`verify`、`sync` | 生产 UI 生命周期 |

设计变更保留门禁：原型、审阅、显式批准（同时记录受审文件的内容指纹）、实现门禁、实现一个切片、验证。
缺陷修复（对比度、溢出、缺失的焦点环、与已批准原型的偏差）可以直接修改，
改动最小并单独提交。独立原型按同样方式验证，但不虚构路由或审批提交。

## 命令

| 命令 | 用途 |
|---|---|
| `pfui.py doctor` | Git、浏览器、自动化、技术栈（框架、组件库与动效库）、令牌来源 |
| `pfui.py status` | 交付物、审阅状态、下一步该谁行动以及下一条命令 |
| `pfui.py init system\|app\|site` | 起步系统或原型骨架；文案以 `{{slot}}` 留作待决内容 |
| `pfui.py serve` | 本地预览和评审工作台：项目、每一轮、两轮之间的变化、全部状态、钉在元素上的批注、批准与修改决定 |
| `pfui.py stop`、`submit`、`feedback`、`resolve` | AI 一侧的评审动作：登记简报和方向、提交一轮、读取批注、逐条回复 |
| `pfui.py rigor`、`screen`、`migrate` | 项目走多重的流程（`sketch`、`standard`、`strict`）；添加界面；升级 5.x 的记录 |
| `pfui.py calibrate`、`brand` | 六个二选一的口味问题并保存回答；主色和语气这两个品牌决定 |
| `pfui.py check [--final]` | 审阅记录、UI 契约、来源、文案清单、令牌对比度、lint |
| `pfui.py tokens check\|build\|ramp\|contrast\|accent\|sync` | DTCG 令牌转 CSS、iOS 资源目录与 Swift、Android 资源、Flutter |
| `pfui.py lint` | 可访问名称、焦点、对比度、触控尺寸、字体与色彩纪律、动效工艺（ease-in、scale(0)、过长时长、布局属性过渡、未限定的 hover）、占位符、资源 |
| `pfui.py shots` | 用本机 Chrome 或 Edge 截下每个状态、宽度、主题和数据集，并拼成全览图 |
| `pfui.py probe`、`verify` | 逐个状态量渲染后的页面（横向滚动、文字被截断、挤在一起的小按钮、缺图缺文件、脚本报错），并指出是哪个元素；`check` 加 `probe` 合成一个退出码，附 Woodpecker 和 GitHub Actions 的 CI 模板 |
| `pfui.py export` | 把评审导出成不需要服务器就能打开的只读文件夹，用于发送或存档 |
| `pfui.py approve`、`revise` | 登记用户在对话里给出的决定；批准时为它覆盖的文件记录内容指纹 |
| `pfui.py content`、`pfui.py gate` | 渲染文案清单和生产 UI 门禁 |

完整说明见[工具参考](references/tooling.md)。

## 依赖

- 支持文件读写的 AI Agent；执行检查需要命令行。
- 可选：Python 3.9+（只用标准库）运行工具；Git 用于生产 UI 的设计范围检查；
  浏览器、模拟器用于渲染审阅；真机用于判断手势与触感。`pfui.py doctor` 会列出现有能力。

## 安装

只在项目级安装，不要全局安装。在目标项目目录运行，选择项目级作用域和所用 Agent：

```sh
npx skills add DejavuMoe/prototype-first-ui --skill prototype-first-ui --copy
```

也可以从 [GitHub Releases](https://github.com/DejavuMoe/prototype-first-ui/releases)
下载技能包，解压到 `<项目>/.agents/skills/prototype-first-ui/`
或宿主的项目级技能目录（例如 `.claude/skills/`）。不支持自动发现的 Agent，
可在 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md` 或其规则文件中指向安装后的 `SKILL.md`。
安装器需要 Node.js，手动解压不需要。

本仓库是技能的分发源码，不是产品工作区。

## 示例

```text
$prototype-first-ui prototype
为文件管理器制作批量重命名原型：预览、冲突、进度、取消和错误。附上状态链接供审阅。

$prototype-first-ui optimize
审计应用里的每一处动画。在改任何东西之前，告诉我哪些该删、哪些该减弱，
以及少数几处真正值得加动效的地方。

$prototype-first-ui optimize
用真实可能出现的最坏数据对成员列表做压力测试，给我看 320px 下哪些地方坏了。
```

审阅通过后，用 `$prototype-first-ui implement` 并给出已批准的文件。
更多示例：[中文](references/prompts.zh-CN.md) · [English](references/prompts.en.md)。

[技能指令](SKILL.md) · [原型](references/ui-design.md) · [动效](references/motion.md) ·
[交互](references/interaction.md) · [组件配方](references/recipes.md) ·
[Web 平台](references/web-platform.md) · [压力测试](references/stress-test.md) ·
[数据看板](references/data-visualization.md) · [落地页与文案](references/landing-page.md) ·
[设计质量](references/design-quality.md) · [平台规范](references/platforms.md) ·
[工作流](references/workflow.md) · [发布指南](RELEASING.md) · [更新日志](CHANGELOG.md)

## 从 3.x 升级

4.0 把技能收窄到界面设计与原型，同时覆盖完整生命周期。

- 审批门禁现在分两条通道。如果你的项目要求所有可见改动都先做原型，
  在 `AGENTS.md` 里写明即可，更严格的规则优先。

- 已移除：`compose` 与 `visualize` 模式、`pfui.py init deck` 和 `init doc`、
  邮件 lint 媒介、打印/幻灯片/邮件平台规范、`doctor` 的导出器探测，
  以及 `bootstrap` 历史重置（`bootstrap.py` 只保留非破坏性的 `scaffold`）。
  已有的幻灯片和文档目录不会被改动，但不再按该类型生成脚手架或做 lint。
- 起步令牌更名：`easing.enter` 改为 `easing.out`，`easing.exit` 已删除（退出同样用 ease-out），
  新增 `easing.in-out`、`easing.sheet` 和 `duration.sheet`。
  已有原型保留当时复制的旧样式快照，直到你主动刷新。
- 已有原型可能出现新的 lint 发现：`ease-in`、`scale-zero` 为警告，
  `motion-duration`、`layout-animation`、`hover-motion` 为提示。
- 审批记录、UI 契约、文案清单和来源登记均不变。从 2.x 升级请先按
  [升级说明](references/design-review.md#upgrading-a-2x-project)处理。

## 许可证

[MIT](LICENSE)
