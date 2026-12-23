import os
import traceback

base = r"C:\Users\<user>\AppData\Local\Strata\terminal"
src = os.path.join(base, "0.1.87.incoming")
dst = os.path.join(base, "0.1.87")
try:
    os.rename(src, dst)
    print("RENAMED ->", dst)
except Exception:
    traceback.print_exc()
print("listing", os.listdir(base)[:10])
