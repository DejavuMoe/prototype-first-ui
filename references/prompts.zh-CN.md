# 使用示例

`$prototype-first-ui <模式>` 代表你的 Agent 支持的任何调用方式；
直接描述需求也可以，技能会按意图分流。

## 开始或继续

```text
$prototype-first-ui
运行 doctor 和 status，告诉我这个仓库能验证哪些内容，然后继续等待处理的交付物。
```

## 从想法开始

```text
$prototype-first-ui shape
我想做一个帮自由职业者追踪未付发票的工具，现在还没有任何界面。
只问会影响设计的问题，然后给我一份可以确认的简报。
```

## 让现有产品对齐原型

```text
$prototype-first-ui adopt
我们的设置模块已经上线，但没有原型。请建立一份与线上完全一致的基线，
列出无法还原的部分，并映射到对应的路由和文件，之后的改动都先从原型开始。
```

## 方向探索

```text
$prototype-first-ui explore
基于现有能力和设计系统，为 <产品> 探索三个导航与工作区结构。
动手之前先给每个方向起名并说明它在哪个维度上不同，最后给出取舍，不要替我选。
```

```text
$prototype-first-ui explore
给“长按删除”按钮做三个方案。我选定之后，再围绕那个方向做一轮。
```

## 制作原型

```text
$prototype-first-ui prototype
在 designs/rename/ 中为文件管理器制作批量重命名原型：变更预览、文件名冲突、
进度、取消和错误。完成后附上各状态的链接供审阅。
```

```text
$prototype-first-ui prototype
为 iOS 和 Android 设计同一个引导流程。共享我们的设计令牌，但导航、控件和返回
行为遵循各自平台规范，并列出 HTML 原型无法验证的部分。
```

```text
$prototype-first-ui prototype
设计我们 CLI 的 `deploy` 命令输出：进度、成功、失败和 --json 模式。
无颜色和 80 列终端下也必须清晰可读。
```

## 动效

```text
$prototype-first-ui prototype
给结账原型加动效。先告诉我哪些地方不该动以及原因，
其余的用我们的令牌实现，并带上减弱动效的版本。
```

```text
$prototype-first-ui prototype
编排首次使用页面的入场：谁领头、谁跟随、谁保持静止。先写时间线，再写代码。
```

```text
$prototype-first-ui optimize
审计应用里的每一处动画。列出该删的、该减弱的，以及少数几处动效真正有帮助的地方，
附文件和行号。先不要改动任何代码。
```

```text
$prototype-first-ui optimize
侧边栏动画在手机上掉帧。动代码之前先说出原因，并告诉我哪些还需要真机确认。
```

## 交互

```text
$prototype-first-ui optimize
评审邀请流程的交互：纯键盘、鼠标、触屏、中途打断、请求变慢和失败。
每条发现给出修改前、修改后和原因。
```

```text
$prototype-first-ui prototype
做一个筛选面板：跟手拖动、轻扫即可关闭、关闭途中可以接住拖回。
如果现有的抽屉组件能做到，就用它。
```

```text
$prototype-first-ui optimize
我们的 Web 应用在手机上像个网页：点完按钮 hover 不消失、点按闪一下、
聚焦输入框页面会放大。修掉成因，并说明哪些需要我用手机确认。
```

## 平台与文案

```text
$prototype-first-ui optimize
我们的对话框、菜单和折叠面板都是手写的。告诉我哪些现在浏览器原生就能做、
能得到什么好处，以及哪些因为我们的浏览器支持策略必须保留。
```

```text
$prototype-first-ui critique
评审定价页的文案。哪些句子换成竞品的名字依然成立？要改好它们，你还缺哪些事实？
```

## 压力测试

```text
$prototype-first-ui optimize
用真实可能出现的最坏数据对成员列表做压力测试：超长名和单字母名、无法断行的邮箱、
缺失字段、0 个、1 个和 3,907 个成员。给我看 320px 和 200% 缩放下哪些坏了、哪些扛住了。
```

## 设计评审

```text
$prototype-first-ui critique
我们的设置页看起来过时了。请在移动端和桌面宽度、亮色和暗色下评审，
按质量标准逐项核对并以截图为证据，按影响排序给出改进项；量不出来的地方直接问我。暂时不要改生产代码。
```

## 设计系统

```text
$prototype-first-ui system
基于现有品牌与组件建立项目设计系统：带亮色和暗色模式的语义令牌并在两种模式下
检查对比度、组件状态、动效令牌和组件预览页。只保存在当前项目，不安装或配置全局技能。
```

```text
$prototype-first-ui system
以我们的青绿色（#0f766e）重塑起步设计系统：生成色阶、重新指向强调色角色、
保持所有声明的对比度配对通过，并从同一个令牌文件生成 CSS、iOS、Android 和 Flutter 输出。
```

## 数据看板

```text
$prototype-first-ui prototype
基于这份 CSV 制作看板原型。定义每个指标及其对比基准，用原始行核对汇总和筛选，
并设计加载、空数据和数据过期状态。
```

## 生产 UI 生命周期

```text
$prototype-first-ui audit
审计当前产品的页面、操作、状态和接口，记录到 docs/ui/capabilities.md，
并注明每个界面的使用频率。
```

```text
$prototype-first-ui approve
我批准当前的 designs/<project>/index.html，登记批准状态并创建纯设计提交。
```

```text
$prototype-first-ui implement
实现设计提交 <SHA> 中已批准的 designs/<project>/index.html，本次范围为 <功能>，
包括它的动效表和最坏情况数据。
```

```text
$prototype-first-ui sync
对比生产环境中的 <界面> 与已批准原型，修复实现偏差。
```

```text
$prototype-first-ui verify
对照已批准原型验证 <功能>：交互、动效、文案、响应式布局、主题和键盘可访问性。
```
