# -*- coding: utf-8 -*-
"""读取总控目录（事项登记、各事项的总控状态.json、待决策、收件箱），汇成一份面板数据。
只用标准库；只读，不写任何文件。"""
import json, re
from pathlib import Path
from datetime import datetime, date, timezone, timedelta

JST = timezone(timedelta(hours=9))
健康序 = {"卡住": 0, "有风险": 1, "正常": 2}


def _读json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def _路径(root, rel):
    return Path(root).joinpath(*rel.replace("\\", "/").split("/"))


def _清理(t):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", t).strip()


def _未决条目(text):
    """取出 '- [ ] ...' 开头的行，返回标题列表。"""
    return [d["标题"] for d in _未决详情(text)]


def _未决详情(text):
    """'- [ ] 标题' 以及其下缩进的说明行，直到下一个顶层条目。"""
    out, cur = [], None
    for line in text.splitlines():
        m = re.match(r"^- \[( |x)\]\s*(.*)$", line)
        if m:
            cur = {"标题": _清理(m.group(2)), "说明": []} if m.group(1) == " " else None
            if cur is not None:
                out.append(cur)
            continue
        if line.startswith("#"):
            cur = None
            continue
        if cur is not None and line.strip():
            cur["说明"].append(_清理(line.strip().lstrip("-").strip()))
    return out


def collect(root, systems=(), now=None):
    root = Path(root)
    ctrl = root / "_总控"
    now = now or datetime.now(JST)
    today = now.date()
    reg = _读json(ctrl / "协议" / "事项登记.json") or {"事项": []}

    items, missing = [], []
    for it in reg.get("事项", []):
        s = _读json(_路径(root, it["路径"]) / "总控状态.json") if it.get("路径") else None
        if not s:
            missing.append({"id": it["id"], "名称": it.get("名称", it["id"])})
            continue
        try:
            age = (now - datetime.fromisoformat(s["更新时间"])).total_seconds() / 86400
        except Exception:
            age = None
        due = s.get("截止")
        try:
            days_left = (date.fromisoformat(due) - today).days if due else None
        except Exception:
            days_left = None
        items.append({
            "id": it["id"],
            "类别": "系统" if it["id"] in systems else "事项",
            "名称": s.get("名称") or it.get("名称"),
            "主线": s.get("主线") or it.get("主线"),
            "健康": s.get("健康", "未知"),
            "卡在": s.get("卡在"),
            "阶段": s.get("阶段", ""),
            "下一步": s.get("下一步", []),
            "链接": s.get("链接") or {},
            "路径": it.get("路径"),
            "已否定": s.get("已否定", []),
            "截止": due,
            "剩余天数": days_left,
            "待决策": s.get("待决策", []),
            "待批准对外动作": s.get("待批准对外动作", []),
            "本周花费": s.get("本周花费", {}),
            "更新时间": s.get("更新时间"),
            "距上次更新天数": None if age is None else round(age, 1),
            "更新者": s.get("更新者"),
            "面板": (s.get("链接") or {}).get("面板"),
        })
    items.sort(key=lambda x: (x["类别"] != "系统", 健康序.get(x["健康"], 3), x["名称"]))

    待 = ctrl / "待决策.md"
    pending_full = _未决详情(待.read_text(encoding="utf-8")) if 待.exists() else []
    pending = [d["标题"] for d in pending_full]
    todo = []
    for i in items:
        for n in i["下一步"]:
            if n.get("谁做") == "本人":
                todo.append({"id": i["id"], "名称": i["名称"], "做什么": n.get("做什么", ""),
                             "完成标准": n.get("完成标准", ""), "截止": i["截止"], "剩余天数": i["剩余天数"]})
    todo.sort(key=lambda t: (t["剩余天数"] is None, t["剩余天数"] if t["剩余天数"] is not None else 0))
    inbox = []
    box = ctrl / "收件箱"
    if box.exists():
        for f in sorted(box.glob("*.md")):
            n = len(_未决条目(f.read_text(encoding="utf-8")))
            if n:
                inbox.append({"系统": f.stem, "未决": n})

    gpu = sum((i["本周花费"] or {}).get("显卡小时", 0) or 0 for i in items)
    api = sum((i["本周花费"] or {}).get("接口费用元", 0) or 0 for i in items)
    return {
        "生成时间": now.isoformat(timespec="minutes"),
        "事项": items,
        "缺状态文件": missing,
        "待决策": pending,
        "待决策详情": pending_full,
        "我的待办": todo,
        "收件箱": inbox,
        "合计": {
            "系统": sum(1 for i in items if i["类别"] == "系统"),
            "事项": sum(1 for i in items if i["类别"] == "事项"),
            "卡在本人": sum(1 for i in items if i["卡在"] == "本人"),
            "我的待办": len(todo),
            "卡住": sum(1 for i in items if i["健康"] == "卡住"),
            "待决策": len(pending),
            "待批准对外动作": sum(len(i["待批准对外动作"]) for i in items),
            "显卡小时": gpu,
            "接口费用元": api,
        },
    }
