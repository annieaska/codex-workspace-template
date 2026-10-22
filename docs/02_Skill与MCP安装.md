# Skill 与 MCP 安装

先分清两样东西：

- **Skill**：一个文件夹，核心是 `SKILL.md`，告诉 AI 某类任务“怎么做”。它是说明书，不是常驻程序；AI 先看到名称和描述，命中任务时才读全文。
- **MCP**：一个外部工具服务，给 AI 提供“能做什么”（浏览器、抓网页、查文献、读记忆）。客户端按配置启动它，通过标准输入输出或 HTTP 通信。

二者可以独立存在：读了 Skill 不等于装了 MCP，调用 MCP 也不等于获准写生产环境。

## 原则

- **少装、按需装**。每个 MCP 的工具定义、每个 Skill 的描述都会在每次会话开头占用上下文。先装下面“起步推荐”，用到再加；连续一个月没调用过的就停用。
- 功能重叠的只留一个（例如多个网页抓取 MCP）。
- 不从别人那里整份复制 `config.toml`、插件缓存或虚拟环境；在自己机器上用命令重新安装。
- 需要密钥的 MCP 用 `--env` 或环境变量提供，不写进任何会进 Git 的文件。

## 插件（Skill + MCP 的打包）

插件可以同时带 Skill 和 MCP，是最省事的安装方式。

| 客户端 | 怎么装 |
| --- | --- |
| Codex App | 左侧栏 **Plugins** → 搜索 → 点 **+** |
| Codex CLI | 会话里输入 `/plugins` → 搜索 → `Install Plugin` |
| Claude Code | 会话里输入 `/plugin`，或直接 `/plugin install <名称>@claude-plugins-official` |

装好后 Codex 会在 `~/.codex/config.toml` 写入 `[plugins."<名称>@<市场>"] enabled = true`，改成 `false` 即停用。

**起步推荐插件**

| 插件 | 用途 | Codex | Claude Code |
| --- | --- | --- | --- |
| Superpowers | 需求澄清 → 计划 → TDD → 审查 的开发工作流，见 `03_Superpowers使用指南.md` | `superpowers@openai-curated` | `superpowers@claude-plugins-official` |
| GitHub | 读写仓库、PR、Issue | `github@openai-curated` | 用 `gh` 命令行即可 |

`setup.sh` 会把 Superpowers 在两个客户端都设成默认开启。

## 单独安装 Skill

| 位置 | 作用范围 |
| --- | --- |
| `~/.agents/skills/<skill名>/SKILL.md` | 本机所有工作区（Codex） |
| `<工作区>/.agents/skills/<skill名>/SKILL.md` | 只在该工作区（Codex） |
| `~/.claude/skills/<skill名>/SKILL.md` | 本机所有项目（Claude Code） |
| `<工作区>/.claude/skills/<skill名>/SKILL.md` | 只在该项目（Claude Code） |

把 Skill 文件夹整个放进去即可，重启会话后生效。两个客户端都要用时，可以放一份真文件，另一处用软链接：

```bash
ln -s ~/.agents/skills/<skill名> ~/.claude/skills/<skill名>
```

Skill 多了以后（几十个以上），不要让每次会话都背着全部描述：可以只保留常用的参加自动发现，其余做成一个可检索的清单（名称、描述、路径各一列），任务需要时检索少量候选再读 `SKILL.md`。

## 安装 MCP

配置入口：Codex 用户级是 `~/.codex/config.toml` 的 `[mcp_servers.<名称>]`；Claude Code 用 `claude mcp` 管理（`-s user` 表示所有项目可用）。用命令添加比手改文件不容易出错：

```bash
# Codex
codex mcp add <名称> -- <启动命令> [参数...]
codex mcp add <名称> --env KEY=VALUE -- <启动命令>
codex mcp list

# Claude Code
claude mcp add <名称> -s user -- <启动命令> [参数...]
claude mcp list
```

**起步推荐 MCP**（需要 Node.js 或 uv，用 `brew install node uv` 安装）

| 名称 | 用途 | 启动命令 |
| --- | --- | --- |
| playwright | 浏览器自动化、截图、网页测试 | `npx @playwright/mcp@latest` |
| fetch | 抓取网页转成 Markdown | `uvx mcp-server-fetch` |
| context7 | 查询第三方库的最新官方文档 | `npx -y @upstash/context7-mcp` |
| basic-memory | 长期记忆检索（只读） | 由 `setup.sh` 生成 `<工作区>/.basic-memory/run_mcp.sh` |

例如：

```bash
codex mcp add playwright -- npx @playwright/mcp@latest --output-dir "$HOME/<工作区>/99_临时/浏览器输出"
claude mcp add playwright -s user -- npx @playwright/mcp@latest --output-dir "$HOME/<工作区>/99_临时/浏览器输出"
```

给 playwright 指定 `--output-dir`，截图和下载就不会散落在工作区根目录。

**限制 MCP 暴露的工具**：Codex 可以只开放部分工具，减少上下文和误操作。例如记忆只开放读取：

```toml
[mcp_servers.basic-memory]
command = "/绝对路径/run_mcp.sh"
enabled_tools = ["search_notes", "read_note"]
```

## 验证与排错

- 装完重开会话，Codex 输入 `/mcp`、Claude Code 输入 `/mcp` 查看连接状态。配置写了不代表连上了，以这里的状态为准。
- 连不上时先在终端直接运行启动命令，看报错（缺 Node、缺 uv、路径不对最常见）。
- `npx`、`uvx` 首次运行要下载包，较慢属正常。
- 首次使用某个 Skill 或 MCP 时，AI 会简短说明它是什么、用来做什么（全局规则里的约定）。
