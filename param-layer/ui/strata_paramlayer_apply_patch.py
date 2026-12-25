"""strata_paramlayer_apply_patch.py — Strata 0.1.87 serve/server.py 加参数层 apply 端点（幂等）

加三处：
  1) do_GET:  GET  /param-layer/status → self._param_layer_status()
  2) _post:   POST /param-layer/apply  → self._param_layer_apply()
  3) Handler 方法两个：_param_layer_status / _param_layer_apply（detached worker 拉起 apply_worker.py）

幂等：server.py 里已有 `_param_layer_apply` → 全部跳过。残件拟回：备份 serve/server.py 到
`CatTemp/strata-paramlayer-backup/server.py.before-paramlayer-apply`；回滚 = 拷回 + 重启 18080。
"""
import os
import shutil

TERM = r"C:\Users\e-hen\AppData\Local\Strata\terminal\0.1.87"
SERVE = os.path.join(TERM, "serve")
BACKUP = r"D:\Mau\WorkSpace\tools\CatTemp\strata-paramlayer-backup"

sp_path = os.path.join(SERVE, "server.py")
with open(sp_path, "r", encoding="utf-8") as f:
    sp = f.read()

OLD_SPAWN = '''            logf = open(jobs / (job_id + ".log"), "ab")
            try:
                flags = (subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
                         | subprocess.CREATE_NEW_PROCESS_GROUP)
                p = subprocess.Popen([sys.executable, str(d / "tools" / "apply_worker.py"),
                                      "--job", str(job_path)],
                                     cwd=str(d), stdout=logf, stderr=subprocess.STDOUT,
                                     creationflags=flags, close_fds=True)
            except OSError as e:'''

NEW_SPAWN = '''            logf = open(jobs / (job_id + ".log"), "ab")
            try:
                p = popen("the param-layer apply worker",
                          [sys.executable, str(d / "tools" / "apply_worker.py"), "--job", str(job_path)],
                          role="param-layer", cwd=str(d), stdin=subprocess.DEVNULL,
                          stdout=logf, stderr=subprocess.STDOUT)
            except OSError as e:'''

if "_param_layer_apply" in sp:
    print("server.py already patched (param-layer apply)")
    if OLD_SPAWN in sp:
        sp = sp.replace(OLD_SPAWN, NEW_SPAWN, 1)
        with open(sp_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(sp)
        print("server.py spawn upgraded to the server's popen() helper (lifeline/winjob)")
else:
    os.makedirs(BACKUP, exist_ok=True)
    bak = os.path.join(BACKUP, "server.py.before-paramlayer-apply")
    if not os.path.exists(bak):
        shutil.copyfile(sp_path, bak)
        print("backup ->", bak)

    # 1) do_GET dispatch
    get_anchor = '''            if path == "/settings":
                if self._authorized():
                    self._json(200, {"shared": bool(svc.shared), "defaults": svc.shared})
                return
'''
    get_new = '''            if path == "/param-layer/status":
                if self._authorized():
                    self._param_layer_status()
                return
''' + get_anchor
    if get_anchor not in sp:
        print("ERR do_GET anchor not found")
    else:
        sp = sp.replace(get_anchor, get_new, 1)

    # 2) _post dispatch
    post_anchor = '''            if path == "/context":
                self._context_set()
                return
'''
    post_new = post_anchor + '''            if path == "/param-layer/apply":
                self._param_layer_apply()
                return
'''
    if post_anchor not in sp:
        print("ERR _post anchor not found")
    else:
        sp = sp.replace(post_anchor, post_new, 1)

    # 3) methods (before _foreign_origin)
    m_anchor = "        def _foreign_origin(self) -> bool:"
    methods = '''        def _param_layer_status(self):
            """GET /param-layer/status — 参数层 apply 状态 + 当前 applied 值（只读；面板轮询用）。"""
            d = Path(r"D:\\Mau\\WorkSpace\\uncensored\\param-layer")
            out = {"applied": [], "applied_at": "", "job": None}
            try:
                reg = json.loads((d / "registry.json").read_text(encoding="utf-8"))
                st = json.loads((d / "STATE.json").read_text(encoding="utf-8"))
                out["applied_at"] = st.get("trunk", {}).get("merge_applied_at", "")
                applied = set(st.get("trunk", {}).get("applied", []))
                for e in reg.get("entries", []):
                    s = float(e.get("sign") or 0)
                    a = float(e.get("alpha") or 0)
                    out["applied"].append({
                        "id": e.get("id"),
                        "name": e.get("name") or e.get("id"),
                        "value": round(s * a / 1.75, 4) if e.get("id") in applied else 0.0,
                    })
            except (OSError, ValueError):
                pass
            try:
                out["job"] = json.loads((d / "apply-status.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                out["job"] = None
            self._json(200, out)

        def _param_layer_apply(self):
            """POST /param-layer/apply — 面板值 {id: 数} → 后台 apply 链（detached worker，约 30 分钟）。"""
            body = self._body()
            if not self._own_page("the parameter layer can be applied"):
                return
            d = Path(r"D:\\Mau\\WorkSpace\\uncensored\\param-layer")
            try:
                req = json.loads(body or b"{}")
                values = req.get("values") if isinstance(req, dict) else None
                if not isinstance(values, dict) or not values:
                    raise ValueError('the body must be {"values": {id: number, ...}}')
                reg = json.loads((d / "registry.json").read_text(encoding="utf-8"))
                known = [e["id"] for e in reg.get("entries", [])]
                clean = {}
                for k, v in values.items():
                    if k not in known:
                        raise ValueError(f"unknown entry id: {k}")
                    if isinstance(v, bool) or not isinstance(v, (int, float)):
                        raise ValueError(f"the value of {k} must be a number")
                    x = float(v)
                    if x != x or abs(x) > 20:
                        raise ValueError(f"value out of range: {k}={v!r}")
                    clean[k] = round(x, 4)
            except (ValueError, TypeError, OSError) as e:
                self._json(400, {"error": {"type": "invalid_request_error", "message": str(e)}})
                return
            try:
                cur = json.loads((d / "apply-status.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                cur = None
            if isinstance(cur, dict) and cur.get("state") in ("queued", "running", "rolling_back"):
                self._json(409, {"error": {"type": "server_error",
                                           "message": "an apply is already " + str(cur.get("state")) +
                                                      " (stage " + str(cur.get("stage")) + ")"}})
                return
            job_id = time.strftime("%Y%m%d-%H%M%S")
            jobs = d / "jobs"
            jobs.mkdir(exist_ok=True)
            job_path = jobs / (job_id + ".json")
            created = time.strftime("%Y-%m-%d %H:%M:%S")
            job_path.write_text(json.dumps({"job_id": job_id, "created": created, "values": clean},
                                           ensure_ascii=False, indent=1), encoding="utf-8")
            st0 = {"schema": "param-layer-apply/1", "job_id": job_id, "state": "queued", "stage": "spawn",
                   "started": created, "updated": created, "values": clean, "entries": None, "progress": None,
                   "realized": None, "error": None, "rollback": None,
                   "log": "param-layer/jobs/" + job_id + ".log"}
            (d / "apply-status.json").write_text(json.dumps(st0, ensure_ascii=False, indent=1), encoding="utf-8")
            logf = open(jobs / (job_id + ".log"), "ab")
            try:
                p = popen("the param-layer apply worker",
                          [sys.executable, str(d / "tools" / "apply_worker.py"), "--job", str(job_path)],
                          role="param-layer", cwd=str(d), stdin=subprocess.DEVNULL,
                          stdout=logf, stderr=subprocess.STDOUT)
            except OSError as e:
                logf.close()
                st0["state"] = "failed"
                st0["error"] = f"worker spawn failed: {e}"
                (d / "apply-status.json").write_text(json.dumps(st0, ensure_ascii=False, indent=1),
                                                     encoding="utf-8")
                self._json(500, {"error": {"type": "server_error", "message": str(e)}})
                return
            print(f"[strata] param-layer apply {job_id}: worker pid {p.pid}", flush=True)
            self._json(202, {"job_id": job_id, "state": "queued", "status": "param-layer/status"})

'''
    if m_anchor not in sp:
        print("ERR server.py method anchor not found")
    else:
        sp = sp.replace(m_anchor, methods + m_anchor, 1)

    with open(sp_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(sp)
    print("server.py patched")

print("done")
