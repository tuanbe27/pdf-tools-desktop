"""Exercise optional command rejection paths, without loading ORT or a model."""
import argparse
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

class MemoryStatus(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (name, ctypes.c_uint64) for name in
        ("total_phys", "avail_phys", "total_page", "avail_page", "total_virtual",
         "avail_virtual", "avail_extended")
    ]

def execute(*args):
    return subprocess.run(args,capture_output=True,encoding="utf-8",errors="replace",timeout=10)

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--exe",type=Path,required=True)
    a=p.parse_args()
    if os.name!="nt":
        p.error("Cần Windows.")
    with tempfile.TemporaryDirectory(prefix="formula-guard-",dir=a.exe.resolve().parent) as d:
        d=Path(d)
        exe=d/"formula-review.exe"
        shutil.copyfile(a.exe,exe)
        pack=d/"formula-plusm-pack"
        pack.mkdir()
        with (pack/"onnxruntime.dll").open("xb") as f:
            # Same length, deterministic incorrect hash; never loaded.
            f.truncate(20_602_168)
        crops=d/"crops"
        crops.mkdir()
        with (crops/"dev-formula.png").open("xb") as f:
            f.write(b"this is not an image; hashing stops before decoding")
        out=d/"result.json"
        r=execute(exe,"__formula-plusm-worker","fp32",crops,out)
        assert r.returncode!=0 and "Sai mã SHA-256 của onnxruntime.dll" in r.stderr,r.stderr
        assert not out.exists()
        print("PASS: DLL sai SHA-256 cùng kích thước bị từ chối, không có đầu ra.")
        r=execute(exe,"formula-plusm","s",crops,out)
        assert r.returncode!=0 and "fp32 hoặc int8" in r.stderr,r.stderr
        assert not out.exists()
        print("PASS: không chọn được công thức S.")
        m=MemoryStatus()
        m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) and m.avail_phys < 2**31:
            r=execute(exe,"formula-plusm","fp32",crops,out)
            if "2 GiB RAM" in r.stderr:
                assert r.returncode!=0 and not out.exists(),r.stderr
                print(f"PASS: cổng RAM thật; trước lúc chạy {m.avail_phys} B, không tạo đầu ra.")
            else:
                print("SKIP: RAM đổi qua ngưỡng giữa kiểm tra và tiến trình CLI.")
        else:
            print("SKIP: hiện không thiếu 2 GiB RAM; biên được kiểm bởi unit test.")

if __name__=="__main__":
    main()
