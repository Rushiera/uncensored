import os
import subprocess

cmd = r"C:\Users\<user>\AppData\Local\Strata\terminal\current\bin\strata.cmd"
args = [
    "launch",
    "--preset", "qwen4-abliterated",
    "--tune", "quick",
    "--retune",
    "--yes",
    "--no-tui",
]
out = open(r"D:\Mau\CatCatBigParty\Project\uncensored\raw\strata\strata-launch7.out", "wb")
err = open(r"D:\Mau\CatCatBigParty\Project\uncensored\raw\strata\strata-launch7.err", "wb")
p = subprocess.Popen(["cmd.exe", "/c", cmd] + args, stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, close_fds=True)
print("spawned pid", p.pid)
