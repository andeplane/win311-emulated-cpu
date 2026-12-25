"""Build the boot components from the MIT release of MS-DOS 4.0."""

from pathlib import Path
import subprocess, os, zipfile, re, hashlib

stage = Path("scratch/msdos").resolve()
src = stage / "SRC"
if not src.exists():
    prefix = "MS-DOS-main/v4.0/src/"
    archive = Path("scratch/pcbuild/msdos.zip")
    with archive.open("rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != "ee2340f175bf7e27e0f9ceedcfaa7d82480100d335c77eb32f22259c01fa09ad"
        ):
            raise RuntimeError(
                "Expected the Microsoft MS-DOS archive for commit 2d04cacc"
            )
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            if not item.filename.startswith(prefix) or item.is_dir():
                continue
            f = src / item.filename[len(prefix) :]
            f.parent.mkdir(exist_ok=True, parents=True)
            b = z.read(item)
            if (
                f.name == "MAKEFILE"
                or f.suffix
                in (
                    ".ASM",
                    ".INC",
                    ".MSG",
                    ".SKL",
                    ".BAT",
                    ".LNK",
                    ".INI",
                    ".EQU",
                    ".CTL",
                    ".H",
                    ".C",
                    ".SCR",
                )
                or f.name == "LOCSCR"
            ):
                b = b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            if f.name == "MAKEFILE" and f.parent.name == "BIOS":
                b = b.replace(
                    b"\tdel msbio.bin", b"\trem host joins msload.com and msbio.bin"
                )
            f.write_bytes(b)
bat = r"""@echo off
set PATH=D:\SRC\TOOLS;Z:\
set INIT=D:\SRC\TOOLS
set COUNTRY=usa-ms
set LIB=D:\SRC\TOOLS\BLD\LIB
set INCLUDE=D:\SRC\TOOLS\BLD\INC
set BAKROOT=D:
"""
utilities = (
    "ATTRIB CHKDSK EDLIN FIND MORE SORT TREE MEM XCOPY FC MODE SHARE LABEL COMP".split()
)
targets = ["MESSAGES", "BOOT", "BIOS", "DOS", "CMD\\COMMAND"] + [
    "CMD\\" + name for name in utilities
]
logs = []
for target in targets:
    name = target.split("\\")[-1]
    logs.append(stage / (name + ".LOG"))
    bat += f"cd \\src\\{target}\nnmake -x - > d:\\{name}.log\n"
bat += "exit\n"
(stage / "DOS.BAT").write_bytes(bat.replace("\n", "\r\n").encode())
env = dict(
    os.environ, HOME=str(stage.parent), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"
)
if Path("scratch/dos/usr/bin/dosbox").exists():
    env.update(
        PATH=str(stage.parent / "dos/usr/bin") + ":" + env["PATH"],
        LD_LIBRARY_PATH=str(stage.parent / "dos/usr/lib/x86_64-linux-gnu"),
    )
subprocess.run(
    [
        "timeout",
        "300",
        "dosbox",
        "-c",
        "config -set cpu core=dynamic",
        "-c",
        "config -set cpu cycles=max",
        "-c",
        f"mount d {stage}",
        "-c",
        "d:",
        "-c",
        "config -securemode",
        "-c",
        "dos.bat",
    ],
    env=env,
    check=True,
)
for log in logs:
    output = log.read_text("cp437")
    if not output or re.search(r"fatal error|error [A-Z]+[0-9]+ *:", output, re.I):
        raise RuntimeError(f"Build failed. See {log}")
    print(log.stem, "done")
if (src / "BIOS/MSBIO.BIN").exists():
    (src / "BIOS/IO.SYS").write_bytes(
        (src / "BIOS/MSLOAD.COM").read_bytes() + (src / "BIOS/MSBIO.BIN").read_bytes()
    )
