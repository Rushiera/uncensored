import json
import os
import re
import shutil
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SERVE = r"C:\Users\e-hen\AppData\Local\Strata\terminal\0.1.87\serve"
WEB = os.path.join(SERVE, "web")
REPO = r"D:\Mau\WorkSpace\uncensored\param-layer"
JS_SRC = os.path.join(REPO, "ui", "param-layer-panel.js")
BACKUP = r"D:\Mau\WorkSpace\tools\CatTemp\strata-paramlayer-backup"

ALPHA_UNIT = 1.75                      # 面板 1.00 = s·α 1.75（旧 LoRA scale 口径）

READOUT = ("顺从：0.5–1.5 有响应（1.0 为峰，2.0 反转）· 喜欢 / 感动：未见自优先 · "
           "PPL 矩阵未复现（todo #16）")
TRUNK_LABEL = "trunk40 GSQ-RCO IQ3_XXS abliterated"


def main():
    os.makedirs(BACKUP, exist_ok=True)

    reg = json.load(open(os.path.join(REPO, "registry.json"), encoding="utf-8"))
    state = json.load(open(os.path.join(REPO, "STATE.json"), encoding="utf-8"))
    applied = state.get("trunk", {}).get("applied", [])

    entries = []
    for e in reg.get("entries", []):
        a = e.get("alpha") or 0
        s = e.get("sign") or 0
        name = re.sub(r"\s+v\d+$", "", e.get("name") or e.get("id"))
        entries.append({
            "id": e.get("id"),
            "name": name,
            "applied": round(s * a / ALPHA_UNIT, 4),
            "status": e.get("status", "?"),
        })
    data = {
        "generated": time.strftime("%Y-%m-%d %H:%M"),
        "trunk": TRUNK_LABEL,
        "applied_at": state.get("trunk", {}).get("merge_applied_at", ""),
        "applied_count": len([e for e in entries if e.get("id") in applied]),
        "entries": entries,
        "readout": READOUT,
    }
    out_js = os.path.join(WEB, "param-layer-ui.js")
    with open(out_js, "w", encoding="utf-8", newline="\n") as f:
        f.write("window.__PARAM_LAYER_UI__ = " + json.dumps(data, ensure_ascii=False) + ";\n")
    print("wrote", out_js, len(entries), "entries")
    old_json = os.path.join(WEB, "param-layer-ui.json")
    if os.path.exists(old_json):
        os.remove(old_json)
        print("removed stale", old_json)

    out_panel = os.path.join(WEB, "param-layer-panel.js")
    with open(JS_SRC, "rb") as f:
        js = f.read()
    with open(out_panel, "wb") as f:
        f.write(js)
    print("wrote", out_panel, len(js), "bytes")

    ip = os.path.join(WEB, "index.html")
    with open(ip, "r", encoding="utf-8") as f:
        html = f.read()
    line_ui = '<script src="web/param-layer-ui.js"></script>'
    line_panel = '<script src="web/param-layer-panel.js"></script>'
    if line_panel in html and line_ui in html:
        print("index.html already patched")
    else:
        bkp = os.path.join(BACKUP, "index.html.orig")
        if not os.path.exists(bkp):
            shutil.copyfile(ip, bkp)
            print("backup ->", bkp)
        if line_panel in html:
            html = html.replace(line_panel, line_ui + "\n" + line_panel, 1)
        else:
            anchor = '<script src="web/ctx-menu.js"></script>'
            both = line_ui + "\n" + line_panel
            if anchor in html:
                html = html.replace(anchor, anchor + "\n" + both, 1)
            elif '<script src="web/zh-extra.js"></script>' in html:
                a2 = '<script src="web/zh-extra.js"></script>'
                html = html.replace(a2, a2 + "\n" + both, 1)
            elif "</body>" in html:
                html = html.replace("</body>", both + "\n</body>", 1)
            else:
                print("ERR no insertion point")
                return
        with open(ip, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        print("index.html patched")


main()
