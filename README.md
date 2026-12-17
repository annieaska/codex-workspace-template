# Codex 工作区模板

给第一次用 Codex（或 Claude Code）的同事准备：一条命令搭好工作区目录、全局规则、Superpowers 开发工作流和长期记忆检索。整套设计的核心是 **会话里只带当前任务需要的最少信息，其余放在文件里按需取回**，长任务不跑偏，也省 Token。

两个客户端共用同一份规则：Codex 读 `AGENTS.md`，Claude Code 读 `CLAUDE.md`（里面只有一行 `@AGENTS.md`）。

## 3 分钟上手

**准备**：macOS，已安装 [Codex App](https://chatgpt.com/codex) 或 Codex CLI；Claude Code 可选。建议先装好 Homebrew，再运行 `brew install git node uv && uv tool install basic-memory`（记忆检索要用）。

**方式 A：让 Codex 帮你装（推荐）。** 在 Codex 里新建一个会话，把下面这段发给它：

```text
请帮我初始化工作环境：
1. 把 https://github.com/annieaska/codex-workspace-template 克隆到 ~/codex-workspace-template
2. 阅读它的 README.md 和 setup.sh
3. 运行 ~/codex-workspace-template/setup.sh ~/codex-workspace
4. 把输出里“还需要你手动做”的事项逐条告诉我
```

**方式 B：自己在终端运行。**

```bash
git clone https://github.com/annieaska/codex-workspace-template ~/codex-workspace-template
~/codex-workspace-template/setup.sh ~/codex-workspace   # 工作区路径可以换
```

装完后，在 Codex 里打开 `~/codex-workspace` 这个文件夹，先发一句“介绍一下这个工作区的规则和目录”，确认它读到了规则。

## 非技术同事：两步省额度

**第 1 步：让 Codex 优化你的设置（每人做一次）。** 在 Codex 里新建一个对话，把下面这段原样发给它，按它的提示回复“确认”；中间如果弹出权限确认，点允许：

```text
请帮我优化 Codex 的额度消耗：
1. 把 https://github.com/annieaska/codex-workspace-template 克隆到 ~/codex-workspace-template（已存在就 git pull）；如果不能联网，告诉我，我手动下载
2. 阅读其中的 docs/09_创意岗位一键优化.md，严格按它的步骤和边界执行
3. 用简单的话告诉我要改什么，等我回复“确认”再改
```

做完后关掉 Codex 重新打开，把“下载”文件夹里的 `codex诊断_名字_日期.json` 发给负责人。

**第 2 步：按 [10_创意岗位Codex使用方法](docs/10_创意岗位Codex使用方法.md) 使用 Codex**：选哪个模型、什么场景用、哪些事放到 ChatGPT Instant、怎么出图不浪费。

## 额度用得快？让 AI 自己诊断

不需要先装这个模板。在 Codex（或 Claude Code）里新建一个会话，把下面这段发给它：

```text
我的 Codex 额度用得很快，请帮我诊断和优化：
1. 把 https://github.com/annieaska/codex-workspace-template 克隆到 ~/codex-workspace-template（已存在就 git pull）；如果不能联网，告诉我，我手动下载
2. 阅读其中的 docs/08_额度自诊断.md，严格按它的步骤和边界执行
3. 先只读诊断，把建议按效果从大到小列给我；等我确认后再改
```

它会跑一个只读的用量统计脚本（只统计 token 数字，不读对话内容），查你的配置，然后给出改哪个文件、改成什么。

## setup.sh 做了什么

| 步骤 | 内容 | 位置 |
| --- | --- | --- |
| 1 | 建好工作区目录骨架、工作区规则、`.gitignore`、项目模板、记忆库模板，并执行 `git init` | `~/codex-workspace/` |
| 2 | 复制本仓库的指南文档，供规则按需引用 | `~/.codex/workspace-guide/` |
| 3 | 安装全局规则，并让 Claude Code 引用同一份 | `~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md` |
| 4 | 在两个客户端里把 Superpowers 设为默认开启 | `~/.codex/config.toml`、`~/.claude/settings.json` |
| 5 | 配置只读的记忆检索 MCP（需已安装 basic-memory） | `~/codex-workspace/.basic-memory/` |
| 6 | 检查客户端是否已安装 | — |

可以重复运行。已存在且被你改过的规则文件不会被覆盖，新版本会写到同目录的 `.new` 文件里供你对比。配置文件只追加缺少的段落，不改动已有内容。

## 文档

| 文档 | 讲什么 |
| --- | --- |
| [AGENTS.md](AGENTS.md) | 全局规则：执行边界、安全、验证节奏、上下文工作集、Superpowers 边界 |
| [01_目录规范](docs/01_目录规范.md) | 工作区目录结构、文件该放哪里、什么时候建项目 |
| [02_Skill与MCP安装](docs/02_Skill与MCP安装.md) | Skill 和 MCP 的区别、插件安装、起步推荐清单、排错 |
| [03_Superpowers使用指南](docs/03_Superpowers使用指南.md) | 开发工作流各阶段、怎么跟 AI 说话最有效、与全局规则如何配合 |
| [04_上下文管理与记忆架构](docs/04_上下文管理与记忆架构.md) | 三层信息结构、PROJECT.md、跨窗口交接、记忆的真源与投影架构 |
| [05_HTML_UI默认样式](docs/05_HTML_UI默认样式.md) | 生成 HTML 页面时的配色、字体、布局和窄屏规则 |
| [06_常用能力推荐](docs/06_常用能力推荐.md) | 作图、剪辑（PR、剪映）、搜索分析推荐装哪些插件、Skill、MCP，以及怎么装 |
| [07_省额度配置](docs/07_省额度配置.md) | 额度用得快时先查这里：按岗位选模型、速度模式、哪些事放到 ChatGPT Instant（不计额度）、图片视频先定稿再生成、Codex 与 Claude Code 配置示例 |
| [08_额度自诊断](docs/08_额度自诊断.md) | 给 AI 执行的流程：跑用量脚本、查配置、按效果排序给建议、确认后再改 |
| [09_创意岗位一键优化](docs/09_创意岗位一键优化.md) | 给 AI 执行：为设计、图片、视频、运营同事一次性设好模型和省额度规则 |
| [10_创意岗位Codex使用方法](docs/10_创意岗位Codex使用方法.md) | 给同事看：每个模型的名字和使用场景、哪些事用 Instant、出图不浪费的做法 |

## 仓库结构

```text
.
├── AGENTS.md                 全局规则 → ~/.codex/AGENTS.md
├── CLAUDE.md                 @AGENTS.md
├── setup.sh                  一键初始化
├── docs/                     指南 → ~/.codex/workspace-guide/
├── templates/
│   ├── workspace/            工作区 AGENTS.md、CLAUDE.md、.gitignore
│   ├── memory/               记忆库 README 与笔记模板
│   └── PROJECT.template.md   长任务状态模板
├── scripts/codex_usage_diag.py  Codex 用量诊断（只读）
└── scripts/memory/           记忆投影与同步脚本 → <工作区>/.basic-memory/
```

## 日常用法速记

- 跨多天的任务：在 `02_项目/01_进行中/` 下建项目目录，复制 `PROJECT.template.md` 当作状态真源。长对话压缩或换窗口前，让 AI 更新它。
- 做开发：直接描述需求，Superpowers 会先跟你澄清，再写计划、测试驱动实现。小改动说“不用 brainstorm，直接改”。
- 需要历史信息：说“回忆一下 X”，AI 才会去查记忆。确认过的结论按模板写进 `07_记忆库/`，再运行 `.basic-memory/sync_memory.sh`。
- 规则要按自己的习惯改：改 `~/.codex/AGENTS.md`（全局）或工作区的 `AGENTS.md`（本工作区）。

## 更新

```bash
git -C ~/codex-workspace-template pull
~/codex-workspace-template/setup.sh ~/codex-workspace
```

指南文档和记忆脚本会直接更新。你改过的规则文件会生成 `.new` 版本，自己对比后合并。

## 隐私边界

这个仓库只包含通用规则、模板和脚本，不含任何业务资料、凭据、真实服务地址或个人配置。你自己的工作区如果要推到远端，只用**私有仓库**。
