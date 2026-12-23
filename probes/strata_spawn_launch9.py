import os
import subprocess

cmd = r"C:\Users\<user>\AppData\Local\Strata\terminal\current\bin\strata.cmd"
args = [
    "launch",
    "--preset", "qwen4-abliterated",
    "--set", "vram-reserve-mib=960",
    "--yes",
    "--no-tui",
]
out = open(r"D:\Mau\WorkSpace\uncensored\raw\strata\strata-launch9.out", "wb")
err = open(r"D:\Mau\WorkSpace\uncensored\raw\strata\strata-launch9.err", "wb")
p = subprocess.Popen(["cmd.exe", "/c", cmd] + args, stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, close_fds=True)
print("spawned pid", p.pid)
