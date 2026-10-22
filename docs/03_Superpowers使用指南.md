# Superpowers 使用指南

[Superpowers](https://github.com/obra/superpowers) 是一套开发工作流 Skill：先问清楚要什么，再写计划，再按测试驱动一步步实现，每步之后审查，最后收尾。它的价值是让 AI 不再“一上来就写代码”，减少返工。本套环境把它设为**默认开启**。

核对日期：2026-10-22（Superpowers v7.0.1）。

## 安装与开启

`setup.sh` 已经在两个客户端的配置里把它设为开启。首次打开时如果还没生效，手动装一次：

| 客户端 | 操作 |
| --- | --- |
| Codex App | 左侧 **Plugins** → 搜索 `Superpowers` → 点 **+** |
| Codex CLI | 会话里输入 `/plugins` → 搜索 `superpowers` → `Install Plugin` |
| Claude Code | 会话里输入 `/plugin install superpowers@claude-plugins-official` |

确认已开启：
- Codex：`~/.codex/config.toml` 里有 `[plugins."superpowers@openai-curated"]` 且 `enabled = true`；新会话里问一句“你有哪些 superpowers skill？”能列出来。
- Claude Code：输入 `/plugin` 能看到 superpowers 处于 enabled。

临时关闭：Codex 把 `enabled` 改为 `false`；Claude Code 在 `/plugin` 里 disable。

## 不用记命令

Skill 会根据你说的话自动触发，正常描述需求即可。下面是它的主线流程，知道每一步在干什么就够了：

| 阶段 | Skill | 会发生什么 | 你要做的 |
| --- | --- | --- | --- |
| 1. 澄清需求 | `brainstorming` | 一次问一个问题，最后把理解的设计分段讲给你确认 | 回答问题；说“对”或指出哪里不对 |
| 2. 隔离分支 | `using-git-worktrees` | 为这次开发建独立分支/工作目录，确认测试基线干净 | 同意或说“直接在当前分支做” |
| 3. 写计划 | `writing-plans` | 拆成 2—5 分钟一步的小任务，每步写清文件、代码、验证方法 | 看一眼计划，同意再开工 |
| 4. 执行 | `executing-plans` / `subagent-driven-development` | 按计划逐步做；后者每个任务派一个新子 agent 并审查 | 默认用前者；想并行提速再说“用子 agent 执行” |
| 5. 测试驱动 | `test-driven-development` | 先写会失败的测试，再写让它通过的最少代码，再重构 | 无 |
| 6. 审查 | `requesting-code-review` / `receiving-code-review` | 对照计划检查，按严重程度报告问题 | 决定哪些要改 |
| 7. 完成前核验 | `verification-before-completion` | 声称完成前必须拿出实际运行结果作证据 | 无 |
| 8. 收尾 | `finishing-a-development-branch` | 跑测试，给出：合并 / 提 PR / 保留 / 丢弃 | 选一个 |

另外两个常用的：
- `systematic-debugging`：遇到 bug 时先复现、找根因，再做最小修复，不靠猜。
- `writing-skills`：想把自己的做法沉淀成新 Skill 时用它写。

## 怎么说话最有效

| 你想要的 | 这样说 |
| --- | --- |
| 做一个新功能 | “我想做 X，先跟我 brainstorm 一下” |
| 已经想清楚了 | “需求是 X，验收是 Y，直接写计划” |
| 照计划干 | “按计划执行” |
| 修 bug | “这个报错 ……，用 systematic debugging 查一下” |
| 小改动，不想走全流程 | “小改动，不用 brainstorm，直接改：……” |
| 做完了 | “收尾吧” |

## 和全局规则怎么配合

`~/.codex/AGENTS.md` 里写了 Superpowers 的使用边界，要点：

- **小改动可以跳过前两步**。目标、边界、验收都清楚时，不必 brainstorm 和写计划。
- **TDD 只测本次改动**，不借机补全量测试。
- **提交、推送、合并、发布始终要你明确选**。`finishing-a-development-branch` 只给选项，不会替你决定。
- **子 agent 要你同意**。默认在当前会话里执行计划，省 Token 也好跟进。
- **你的话优先**。Superpowers 自己也规定用户指令高于它的 Skill；它要求的步骤你明确说跳过，就跳过。

## 不适合用它的场景

写文案、做调研、整理资料、改配置这类非开发任务，正常对话即可，Superpowers 通常不会触发；如果它误触发了，说“这不是开发任务，不用走 superpowers 流程”。
