import os
import traceback

src = r"C:\Users\<user>\AppData\Local\Strata\terminal\u6129ec"
dst = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87.incoming"
try:
    os.rename(src, dst)
    print("RENAMED OK ->", dst)
except Exception:
    traceback.print_exc()
    print("exists src", os.path.exists(src), "dst", os.path.exists(dst))
