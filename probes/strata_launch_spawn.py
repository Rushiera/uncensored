import subprocess, sys

# usage: py-run strata_launch_spawn.py -- <outfile> <strata launch args...>
argv = sys.argv[1:]
if argv and argv[0] == "--":
    argv = argv[1:]
outpath = argv[0]
args = argv[1:]
cmd = r"C:\Users\<user>\AppData\Local\Strata\terminal\current\bin\strata.cmd"
out = open(outpath, "wb")
err = open(outpath[:-4] + ".err" if outpath.lower().endswith(".out") else outpath + ".err", "wb")
p = subprocess.Popen(["cmd.exe", "/c", cmd] + args, stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, close_fds=True)
print("spawned pid", p.pid)
