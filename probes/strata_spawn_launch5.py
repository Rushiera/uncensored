import os
import subprocess

cmd = r"C:\Users\<user>\AppData\Local\Strata\terminal\current\bin\strata.cmd"
args = [
    "launch",
    "--family", "qwen4-35b-a3b",
    "--model", "GSQ-RCO-IQ3_XXS-abliterated",
    "--context", "128k",
    "--vision", "on",
    "--tune", "skip",
    "--access", "local",
    "--port", "18080",
    "--yes",
    "--no-tui",
]
env = os.environ.copy()
env["HF_ENDPOINT"] = "https://hf-mirror.com"
out = open(r"D:\Mau\WorkSpace\tools\CatTemp\strata-launch5.out", "wb")
err = open(r"D:\Mau\WorkSpace\tools\CatTemp\strata-launch5.err", "wb")
p = subprocess.Popen(["cmd.exe", "/c", cmd] + args, stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, close_fds=True, env=env)
print("spawned pid", p.pid)
