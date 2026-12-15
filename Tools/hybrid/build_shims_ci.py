"""Build Windows forwarder shims (libSceAgc.prx, libSceAgcDriver.prx, libSceVideoOut.prx) for CI."""
import pathlib
import re
import subprocess
import sys

SHIMS = ("libSceAgc.prx", "libSceAgcDriver.prx", "libSceVideoOut.prx")
HOST_FORWARDS = {
    "libSceAgcDriver.prx": {
        "doCCHPPfxkI": "astrohybrid_host.AstroHybridHostHdr_nid_no_patch",
        "KMphJjTcNgk": "astrohybrid_host.AstroHybridNoteReportedToneMapPeak_nid_no_patch",
    },
}


def main() -> int:
    if len(sys.argv) != 4:
        print("usage: build_shims_ci.py <kytyGpuNids.inc> <llvm_bin_dir> <out_dir>", file=sys.stderr)
        return 2
    nids_file = pathlib.Path(sys.argv[1])
    llvm = pathlib.Path(sys.argv[2])
    out_dir = pathlib.Path(sys.argv[3])
    work = out_dir / "_shim_work"
    work.mkdir(parents=True, exist_ok=True)

    empty = work / "empty.c"
    empty.write_text("int astrohybrid_shim;\n", encoding="ascii")
    obj = work / "empty.obj"
    subprocess.run([str(llvm / "clang-cl.exe"), "/nologo", "/c", f"/Fo{obj}", str(empty)], check=True)

    rows = [
        re.match(r'KYTY_GPU_NID\(\d+, "([^"]+)", "([^"]+)"', line)
        for line in nids_file.read_text(encoding="utf-8").splitlines()
    ]
    for lib in SHIMS:
        nids = [m.group(1) for m in rows if m and m.group(2) == lib]
        lines = [f"LIBRARY {lib}", "EXPORTS"]
        lines += [f'    "{nid}" = kyty_gpu.{nid}' for nid in nids]
        for nid, target in HOST_FORWARDS.get(lib, {}).items():
            lines.append(f'    "{nid}" = {target}')
        df = work / f"{lib}.def"
        df.write_text("\n".join(lines) + "\n", encoding="ascii")
        subprocess.run(
            [
                str(llvm / "lld-link.exe"),
                "/NOLOGO",
                "/DLL",
                "/NOENTRY",
                "/MACHINE:X64",
                f"/DEF:{df}",
                f"/OUT:{out_dir / lib}",
                f"/IMPLIB:{work / (lib + '.lib')}",
                str(obj),
            ],
            check=True,
        )
        print(f"Built shim {lib} ({len(lines) - 2} exports)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
