import sys, json
from pathlib import Path
from datetime import datetime
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rsi.collect import collect, JST

def test_collect_fixture():
    d = collect(HERE / "fixture", systems={"vd-beta"}, now=datetime(2026, 12, 11, 1, 0, tzinfo=JST))
    ids = [i["id"] for i in d["事项"]]
    assert ids == ["vd-beta", "x"]                      # 系统排在前面
    vd = d["事项"][0]
    assert vd["类别"] == "系统" and vd["剩余天数"] == 1 and vd["面板"].startswith("http")
    assert d["缺状态文件"] == [{"id": "gone", "名称": "没有状态文件"}]
    assert d["待决策"] == ["1. 第一件", "3. 第二件"]
    assert d["收件箱"] == [{"系统": "VD", "未决": 1}]
    t = d["合计"]
    assert (t["卡在本人"], t["待批准对外动作"], t["显卡小时"], t["接口费用元"]) == (1, 1, 3, 12)
    json.dumps(d, ensure_ascii=False)

def test_export(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setenv("RSI_ROOT", str(HERE / "fixture"))
    out = tmp_path / "snap.html"
    subprocess.run([sys.executable, str(HERE.parent / "rsi.py"), "--export", str(out)], check=True)
    html = out.read_text(encoding="utf-8")
    assert "/*__RSI_DATA__*/null" not in html and "VD 公测" in html


def test_open_local_stays_inside_root(monkeypatch):
    import importlib.util, subprocess as sp
    spec = importlib.util.spec_from_file_location("rsimain", HERE.parent / "rsi.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    opened = []
    monkeypatch.setattr(m.subprocess, "Popen", lambda args: opened.append(args))
    monkeypatch.setattr(m.sys, "platform", "linux")
    cfg = {"root": str(HERE / "fixture")}
    assert m.open_local(cfg, "总控状态.json", "a")[0]          # 相对事项目录
    assert m.open_local(cfg, "a/总控状态.json")[0]             # 相对数据根目录
    assert not m.open_local(cfg, "../../etc")[0]              # 根目录之外：拒绝
    assert not m.open_local(cfg, "不存在.md")[0]
    assert len(opened) == 2
