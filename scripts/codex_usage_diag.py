#!/usr/bin/env python3
"""Codex 用量诊断（只读）。

用法:
  python3 codex_usage_diag.py                 # 诊断本机最近 30 天，生成报告
  python3 codex_usage_diag.py --days 14       # 改时间窗
  python3 codex_usage_diag.py merge a.json b.json ...   # 汇总多人结果成对比表

只读取 ~/.codex（或 $CODEX_HOME）下的会话日志与配置的“元数据”：
token 数、模型、推理档位、压缩次数、工具调用次数与输出体积、规则文件大小。
不读取、不输出任何对话内容、代码、文件内容、密钥或完整路径（工作目录只保留最后一级文件夹名）。
"""
import argparse, collections, glob, json, os, re, sys, time
from datetime import datetime

HOME = os.path.expanduser("~")
CODEX = os.environ.get("CODEX_HOME") or os.path.join(HOME, ".codex")


def short(p):
    return os.path.basename(p.rstrip("/\\")) or p if p else ""


def classify(meta):
    src = meta.get("source")
    if isinstance(src, dict):
        sub = src.get("subagent")
        if isinstance(sub, dict) and sub.get("other") == "guardian":
            return "自动审批审核(guardian)"
        return "子agent"
    if src == "exec":
        return "codex exec"
    return "交互会话"


def scan_session(path):
    s = dict(kind="?", model=None, effort=None, cwd="", turns=0, compactions=0,
             tool_calls=0, tool_out_chars=0, tool_out_max=0, tools_schema_chars=0, images=0,
             first_input=None, peak_input=0, window=None, total=None, rate=None, ts=None,
             is_home=False)
    models = collections.Counter()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            t = o.get("type"); p = o.get("payload") or {}
            pt = p.get("type") if isinstance(p, dict) else None
            if t == "session_meta":
                s["kind"] = classify(p)
                cwd = p.get("cwd") or ""
                s["cwd"] = short(cwd)
                s["is_home"] = os.path.normpath(cwd) in (os.path.normpath(HOME), "/")
                s["ts"] = p.get("timestamp") or o.get("timestamp")
            elif t == "turn_context":
                models[(p.get("model"), p.get("effort"))] += 1
            elif t == "event_msg" and pt == "task_started":
                s["turns"] += 1
            elif t == "response_item":
                if pt == "compaction":
                    s["compactions"] += 1
                elif pt in ("function_call", "custom_tool_call", "local_shell_call"):
                    s["tool_calls"] += 1
                elif pt and pt.endswith("_output"):
                    out = p.get("output")
                    if isinstance(out, list):
                        n = 0
                        for it in out:
                            if isinstance(it, dict) and it.get("type") == "input_image":
                                s["images"] += 1
                            else:
                                n += len(json.dumps(it, ensure_ascii=False))
                    else:
                        n = len(out) if isinstance(out, str) else len(json.dumps(out, ensure_ascii=False))
                    s["tool_out_chars"] += n
                    s["tool_out_max"] = max(s["tool_out_max"], n)
                elif pt == "additional_tools":
                    s["tools_schema_chars"] = max(s["tools_schema_chars"],
                                                  len(json.dumps(p.get("tools"), ensure_ascii=False)))
            elif t == "event_msg" and pt == "token_count":
                info = p.get("info") or {}
                last = info.get("last_token_usage") or {}
                inp = last.get("input_tokens") or 0
                if inp and s["first_input"] is None:
                    s["first_input"] = inp
                s["peak_input"] = max(s["peak_input"], inp)
                s["window"] = info.get("model_context_window") or s["window"]
                tot = info.get("total_token_usage")
                if tot and (s["total"] is None or tot.get("total_tokens", 0) >= s["total"].get("total_tokens", 0)):
                    s["total"] = tot
                rl = p.get("rate_limits")
                if rl:
                    s["rate"] = rl
    if models:
        (s["model"], s["effort"]), _ = models.most_common(1)[0]
    return s


def read_config():
    cfg = {}
    path = os.path.join(CODEX, "config.toml")
    if not os.path.exists(path):
        return cfg
    txt = open(path, encoding="utf-8", errors="replace").read()
    for key in ("model", "model_reasoning_effort", "model_auto_compact_token_limit",
                "model_verbosity", "service_tier", "approvals_reviewer", "approval_policy", "plan_mode_reasoning_effort"):
        m = re.search(r'^\s*%s\s*=\s*"?([^"\n#]+)"?' % key, txt, re.M)
        if m:
            cfg[key] = m.group(1).strip()
    cfg["mcp_servers"] = sorted(set(re.findall(r'^\s*\[mcp_servers\.([^.\]]+)\]', txt, re.M)))
    cfg["profiles"] = sorted(set(re.findall(r'^\s*\[profiles\.([^.\]]+)\]', txt, re.M)))
    return cfg


def file_size(p):
    try:
        return os.path.getsize(p)
    except OSError:
        return 0


def skills_info():
    n, desc = 0, 0
    for root in (os.path.join(CODEX, "skills"), os.path.join(HOME, ".agents", "skills")):
        for f in glob.glob(os.path.join(root, "**", "SKILL.md"), recursive=True):
            n += 1
            head = open(f, encoding="utf-8", errors="replace").read(4000)
            m = re.search(r"^description:\s*(.+)$", head, re.M)
            desc += len(m.group(1)) if m else 0
    return n, desc


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def diagnose(days):
    cutoff = time.time() - days * 86400
    files = []
    for sub in ("sessions", "archived_sessions"):
        files += glob.glob(os.path.join(CODEX, sub, "**", "rollout-*.jsonl"), recursive=True)
    files = [f for f in files if file_size(f) and os.path.getmtime(f) >= cutoff]
    sessions = [scan_session(f) for f in files]
    sessions = [s for s in sessions if s["total"]]

    def tok(s, k):
        return (s["total"] or {}).get(k, 0) or 0

    total = sum(tok(s, "total_tokens") for s in sessions)
    inp = sum(tok(s, "input_tokens") for s in sessions)
    cached = sum(tok(s, "cached_input_tokens") for s in sessions)
    out = sum(tok(s, "output_tokens") for s in sessions)
    reason = sum(tok(s, "reasoning_output_tokens") for s in sessions)

    by_kind = collections.Counter(); by_model = collections.Counter(); by_cwd = collections.Counter()
    for s in sessions:
        t = tok(s, "total_tokens")
        by_kind[s["kind"]] += t
        by_model["%s / %s" % (s["model"], s["effort"])] += t
        by_cwd[s["cwd"] + (" (主目录!)" if s["is_home"] else "")] += t

    inter = [s for s in sessions if s["kind"] in ("交互会话", "codex exec")]
    firsts = sorted(s["first_input"] for s in inter if s["first_input"])
    median_first = firsts[len(firsts) // 2] if firsts else 0
    long_sess = [s for s in inter if s["window"] and s["peak_input"] >= 0.6 * s["window"]]
    compacted = [s for s in inter if s["compactions"]]
    tool_calls = sum(s["tool_calls"] for s in sessions)
    tool_out = sum(s["tool_out_chars"] for s in sessions)
    big_out = max([s["tool_out_max"] for s in sessions] or [0])
    schema = max([s["tools_schema_chars"] for s in sessions] or [0])
    turns = sum(s["turns"] for s in inter)
    latest = max((s for s in sessions if s["rate"]), key=lambda s: s["ts"] or "", default=None)
    rate = latest["rate"] if latest else {}

    cfg = read_config()
    nskill, skill_desc = skills_info()
    agents_global = file_size(os.path.join(CODEX, "AGENTS.md"))

    m = {
        "生成时间": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "时间窗_天": days,
        "会话数": len(sessions),
        "交互轮数": turns,
        "总token": total,
        "输入token": inp,
        "缓存命中token": cached,
        "缓存命中率%": pct(cached, inp),
        "输出token": out,
        "推理token": reason,
        "推理占输出%": pct(reason, out),
        "平均每次提问累计token": round(total / turns) if turns else 0,
        "首轮输入中位数(基础上下文)": median_first,
        "上下文用到60%以上的会话数": len(long_sess),
        "发生自动压缩的会话数": len(compacted),
        "工具调用次数": tool_calls,
        "工具输出总字符": tool_out,
        "单次工具输出最大字符": big_out,
        "工具定义体积字符": schema,
        "工具返回图片张数": sum(s["images"] for s in sessions),
        "按来源token": dict(by_kind.most_common()),
        "按模型/推理档位token": dict(by_model.most_common()),
        "按工作目录token_前8": dict(by_cwd.most_common(8)),
        "全局AGENTS.md字节": agents_global,
        "Skill数量": nskill,
        "Skill描述总字符": skill_desc,
        "配置": cfg,
        "额度快照": {
            "套餐": rate.get("plan_type"),
            "5小时窗口已用%": (rate.get("primary") or {}).get("used_percent"),
            "7天窗口已用%": (rate.get("secondary") or {}).get("used_percent"),
        },
    }
    m["问题提示"] = flags(m, by_kind, by_model, total)
    return m


def flags(m, by_kind, by_model, total):
    f = []
    if m["首轮输入中位数(基础上下文)"] > 30000:
        f.append("基础上下文偏重：新会话第一轮就输入约 %d token，检查 AGENTS.md、MCP 工具、Skill 数量" % m["首轮输入中位数(基础上下文)"])
    if m["缓存命中率%"] < 60 and m["输入token"] > 1e6:
        f.append("缓存命中率低（%s%%）：频繁切换模型/档位、改规则文件或会话中途换配置都会让缓存失效" % m["缓存命中率%"])
    if m["会话数"] and (m["上下文用到60%以上的会话数"] + m["发生自动压缩的会话数"]) > 0.2 * m["会话数"]:
        f.append("长会话偏多：%d 个会话上下文过 60%%、%d 个触发压缩，建议一个任务一个新会话" % (m["上下文用到60%以上的会话数"], m["发生自动压缩的会话数"]))
    astra = sum(v for k, v in by_model.items() if "astra" in k.lower())
    if total and astra / total > 0.3:
        f.append("Astra 占 %.0f%% token：Astra 单价是 Sol 的 4 倍、Luna 的 80 倍，日常任务按岗位改用 Terra/Sol/Luna（见 07_省额度配置）" % (100 * astra / total))
    hi = sum(v for k, v in by_model.items() if k.endswith(("/ xhigh", "/ max", "/ ultra")))
    if total and hi / total > 0.3:
        f.append("xhigh 及以上推理档位占比 %.0f%%：按模型推荐档位起步（Astra 从 low、Sol 用客户端默认），难题再调高" % (100 * hi / total))
    tier = (m["配置"].get("service_tier") or "").lower()
    if tier and tier not in ("default", "standard", "flex"):
        f.append("速度模式是 %s：Fast 约 2–2.5 倍、Ultrafast 约 6–8 倍消耗，日常用 Standard" % tier)
    if m["工具返回图片张数"] > 100:
        f.append("工具返回了 %d 张图片：看图很耗额度，只放当前任务需要的那几张" % m["工具返回图片张数"])
    g = by_kind.get("自动审批审核(guardian)", 0)
    if total and g / total > 0.15:
        f.append("自动审批审核占 %.0f%% token：每次审批都会重读上下文，考虑放宽沙箱/审批策略或减少需审批操作" % (100 * g / total))
    sub = by_kind.get("子agent", 0)
    if total and sub / total > 0.3:
        f.append("子 agent 占 %.0f%% token：并行/子任务成本高，确认是否必要" % (100 * sub / total))
    if m["单次工具输出最大字符"] > 100000 or (m["工具调用次数"] and m["工具输出总字符"] / m["工具调用次数"] > 8000):
        f.append("工具输出过大：有命令一次输出 %d 字符进入上下文，建议用 rg/head 限定范围、不 cat 整个文件或日志" % m["单次工具输出最大字符"])
    if len(m["配置"].get("mcp_servers", [])) > 5 or m["工具定义体积字符"] > 60000:
        f.append("MCP/工具定义偏多：%d 个 MCP 服务器，工具定义约 %d 字符，每轮都要带上" % (len(m["配置"].get("mcp_servers", [])), m["工具定义体积字符"]))
    if m["全局AGENTS.md字节"] > 12000:
        f.append("全局 AGENTS.md 有 %d 字节，每个会话都会加载，建议精简" % m["全局AGENTS.md字节"])
    if any("主目录!" in k for k in m["按工作目录token_前8"]):
        f.append("有会话直接在用户主目录或根目录打开，搜索/读取容易扫到大量无关文件")
    return f or ["未发现明显异常"]


def to_markdown(m):
    L = ["# Codex 用量诊断（%s，近 %d 天）" % (m["生成时间"], m["时间窗_天"]), "", "## 问题提示"]
    L += ["- " + x for x in m["问题提示"]]
    L += ["", "## 关键指标"]
    for k, v in m.items():
        if not isinstance(v, (dict, list)) and k not in ("生成时间", "时间窗_天"):
            L.append("- %s：%s" % (k, "{:,}".format(v) if isinstance(v, int) else v))
    for k in ("按来源token", "按模型/推理档位token", "按工作目录token_前8", "额度快照", "配置"):
        L += ["", "## " + k]
        L += ["- %s：%s" % (a, "{:,}".format(b) if isinstance(b, int) else b) for a, b in m[k].items()]
    return "\n".join(L) + "\n"


def merge(paths):
    cols = ["会话数", "总token", "平均每次提问累计token", "缓存命中率%", "推理占输出%", "首轮输入中位数(基础上下文)",
            "上下文用到60%以上的会话数", "发生自动压缩的会话数", "单次工具输出最大字符", "全局AGENTS.md字节", "Skill数量"]
    print("文件," + ",".join(cols) + ",主要模型档位,问题数")
    for p in paths:
        m = json.load(open(p, encoding="utf-8"))
        top = next(iter(m["按模型/推理档位token"]), "")
        n = 0 if m["问题提示"] == ["未发现明显异常"] else len(m["问题提示"])
        print(",".join([os.path.basename(p)] + [str(m.get(c, "")) for c in cols] + [top, str(n)]))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "merge":
        return merge(sys.argv[2:])
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--name", default="", help="写在文件名里的名字，方便汇总")
    ap.add_argument("--out", default=os.getcwd(), help="输出目录，默认当前目录")
    a = ap.parse_args()
    if not os.path.isdir(CODEX):
        sys.exit("没找到 Codex 数据目录：%s（可用 CODEX_HOME 指定）" % CODEX)
    m = diagnose(a.days)
    stem = "codex诊断_%s%s" % (a.name + "_" if a.name else "", datetime.now().strftime("%Y%m%d"))
    jp = os.path.join(a.out, stem + ".json"); mp = os.path.join(a.out, stem + ".md")
    json.dump(m, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(mp, "w", encoding="utf-8").write(to_markdown(m))
    print(to_markdown(m))
    print("已生成：\n  %s\n  %s" % (jp, mp))


if __name__ == "__main__":
    main()
