"""Build the native desktop in a disposable copy of the CD tree."""

from pathlib import Path
import os, shutil, sys, subprocess, concurrent.futures, re

stage = Path(os.environ.get("BUILD_DRIVE", "scratch/drive")).resolve()
root = stage / "WIN31"


def prepare():
    for folder, source in [
        ("WIN31", "WIN31"),
        ("KIT", "SONIC/TOOLS"),
        ("SONIC", "SONIC"),
        ("WINHELP", "WINHELP"),
    ]:
        if not (stage / folder).exists():
            shutil.copytree(Path("source/WIN31") / source, stage / folder)
    (stage / "SONIC/BIN").mkdir(exist_ok=True)
    (stage / "BIN").mkdir(exist_ok=True)


jobs = {
    "tty": "DRIVERS/PRINTERS/TTY",
    "tools": "CORE/DEBUG/TOOLHELP",
    "vadlib": "../SONIC/VADLIBD DEBUG=NO",
    "vsbd": "../SONIC/VSBD DEBUG=NO",
    "sb": "../SONIC/SNDBLST2 DEBUG=NO",
    "mci": "../SONIC/MCIWAVE DEBUG=NO",
    "drivers": "../SONIC/CPL/DRIVERS DEBUG=NO",
    "sndcpl": "../SONIC/CPL/SOUND DEBUG=NO",
    "pack": "APPS/PACKAGER",
    "record": "APPS/RECORDER",
    "sysedit": "APPS/SYSEDIT",
    "tutor": "APPS/TUTOR",
    "term": "APPS/TERMINAL -f terminal.mak",
    "pifedit": "WIN386R/PIFEDIT RETAIL=1",
    "print": "CORE/SHELL/PRINTMAN",
    "media": "../SONIC/MPLAYER DEBUG=NO",
    "wav": "../SONIC/SOUNDREC DEBUG=NO",
    "vmapps": "WIN386R RETAIL=1 vmdosapp",
    "vtdapi": "../SONIC/TIMER/VTDAPI DEBUG=NO",
    "enhance": "WIN386R RETAIL=1",
    "viewer": "../WINHELP/HELP3.1",
    "manual": "HELP progman.hlp",
    "user": "CORE/USER RETAIL=1",
    "gdi": "CORE/GDI RETAIL=1 MAP=map/li/warnfixup",
    "vga": "DRIVERS/DISPLAY/4PLANE/VGA",
    "dosx": "CORE/DOSX OPTIONS=",
    "kernel": "CORE/KERNEL r286",
    "win": "CORE/WINOLDAP/SETUP win.cnf vgalogo.lgo vgalogo.rle",
    "system": "CORE/SYSTEM -f system",
    "kbd": "DRIVERS/KEYBOARD kbd.drv",
    "ps2": "DRIVERS/MOUSE/801",
    "comm": "DRIVERS/COMM",
    "lang": 'CORE/LANGUAGE -f lang.mak LAN=eng "LANFLAG=-DSPECIALCHR -DEXPAND1"',
    "shell": "CORE/SHELL/LIBRARY",
    "progman": "CORE/SHELL/PROGMAN",
    "taskman": "CORE/SHELL/TASKMAN",
    "fonts": "CORE/FONTS fonts.obj",
    "sysfont": "CORE/FONTS/SYSTEM/VGA",
    "fixfont": "CORE/FONTS/FIXED/VGA",
    "dialog": "SDK/COMMDLG",
    "sound": "../SONIC/MMSOUND DEBUG=NO",
    "mmsys": "../SONIC/MMSYSTEM DEBUG=NO",
    "sans": "CORE/FONTS/SSERIF sserife.fon",
    "serif": "CORE/FONTS/SERIF serife.fon",
    "cour": "CORE/FONTS/COUR coure.fon",
    "version": "SDK/VER",
    "dde": "SDK/DDEML",
    "lzlib": "CORE/LZ/LIBS winlza.lib",
    "lz": "CORE/LZ/LZEXPAND",
    "winfile": "CORE/SHELL/WINFILE",
    "calc": "APPS/CALC",
    "olecli": "SDK/OLE/CLIENT RETAIL=1",
    "olesvr": "SDK/OLE/SERVER RETAIL=1",
    "control": "CORE/SHELL/CPL",
    "panel": "CORE/SHELL/CONTROL",
    "char": "APPS/CHARMAP",
    "card": "APPS/CARDFILE",
    "calend": "APPS/CALENDAR",
    "clip": "APPS/CLIPBRD",
    "timer": "../SONIC/TIMER DEBUG=NO",
    "wswap": "CORE/WINOLDAP/SWAPPER -f winoldap",
    "dswap": "CORE/WINOLDAP/SWAPPER",
    "woa": "CORE/WINOLDAP/WOA286RM -f winnewap",
    "grab": "CORE/WINOLDAP/GRABBERS/VGA/VGACOLOR",
    "common": "APPS/COMMON",
    "winver": "APPS/SETUP/WINVER",
    "write": "APPS/WRITE",
    "pbrush": "APPS/PBRUSH",
    "notepad": "APPS/NOTEPAD",
}


def build(name):
    directory, _, arg = jobs[name].partition(" ")
    folder = directory.replace("/", "\\")
    (stage / ("T" + name.upper())).mkdir(exist_ok=True)
    bat = stage / (name.upper() + ".BAT")
    log = stage / (name.upper() + ".LOG")
    log.unlink(missing_ok=True)
    commands = rf"""@echo off
set path=D:\WIN31\DEV\TOOLS;D:\KIT\BIN;Z:\
set lib=D:\WIN31\CORE\LIBW;D:\WIN31\DEV\LIB;D:\KIT\LIB
set include=D:\WIN31\CORE\INC;D:\WIN31\DEV\INC;D:\KIT\INC
set make=XMSMAKE
set build=1
set TEMP=D:\T{name}
set TMP=D:\T{name}
set final=1
cd \WIN31\{folder}
xmsmake {arg} > D:\{log.name}
exit
"""
    if directory.startswith("../SONIC"):
        commands = commands.replace(
            "set include=",
            r"set include=D:\SONIC\INC;D:\SONIC\MMSYSTEM;D:\SONIC\DDK;D:\SONIC\TIMER\VTDAPI;",
        )
    if name == "panel":
        commands = commands.replace(
            "\nexit", "\nrc -31 control.res main.cpl >> D:\\PANEL.LOG\nexit"
        )
    if name == "viewer":
        (stage / "WINHELP/TOOLS.INI").write_bytes(
            b"[nmake]\r\nTHCTOOLS=d:\\winhelp\\thctools\r\n"
        )
        helpdir = stage / "WINHELP" / "HELP3.1"
        for folder in ["WINLIB", "NWINLIB", "NBIN"]:
            (helpdir / folder).mkdir(exist_ok=True)
        for lib in (helpdir / "NWINLIB").glob("*.LIB"):
            lib.unlink()
        about = helpdir / "SRC/WINAPP/HDLGFILE.C"
        about.write_bytes(
            about.read_bytes().replace(b'"Built on: " szVerUser', b'"Local build"')
        )
        mf = helpdir / "MAKEFILE"
        lines = mf.read_bytes().splitlines(keepends=True)
        mf.write_bytes(
            b"".join(
                line
                for line in lines
                if not line.startswith(
                    (b"!INCLUDE $(HC)", b"!INCLUDE $(FORAGE)", b"!INCLUDE $(SHED)")
                )
            )
        )
        commands = commands.replace(
            r"xmsmake  > D:\VIEWER.LOG",
            r"""set INIT=D:\WINHELP
set THCTOOLS=D:\WINHELP\THCTOOLS
set HELPDIR=D:\WINHELP\HELP3.1
set lib=D:\WINHELP\THCTOOLS\LIB;D:\KIT\LIB
set include=D:\WINHELP\THCTOOLS\INCLUDE;D:\KIT\INC
set CL=used
set MASM=used
set path=D:\WINHELP\HELP3.1\BIN;D:\WINHELP\THCTOOLS\BINR;D:\WINHELP\THCTOOLS\BIN;%path%
D:\WINHELP\THCTOOLS\BINR\RDR D:\VIEWER.LOG D:\WINHELP\THCTOOLS\BINR\NMAKE.EXE winhelp BROWSE=0""",
        )
    if name == "manual":
        for target in (root / "HELP").glob("*.HLP"):
            target.unlink()
        commands = commands.replace(
            "xmsmake progman.hlp > D:\\MANUAL.LOG",
            "\n".join(
                "hc31 " + target + "\\" + target + ".hpj >> D:\\MANUAL.LOG"
                for target in "progman winhelp notepad write winfile calendar cardfile clipbrd pbrush charmap control calc glossary apps packager recorder terminal pifedit printman mplayer soundrec".split()
            ),
        )
    if name in ("vtdapi", "vsbd", "vadlib"):
        commands = commands.replace(
            "set path=", r"set path=D:\WIN31\WIN386R\TOOLS;"
        ).replace("set include=", r"set include=D:\WIN31\WIN386R\INCLUDE;")
    if name == "vtdapi":
        drv = stage / "SONIC/TIMER/VTDAPI"
        # DOSBox shell and the bundled sed do not agree on end-of-line quoting.
        # Expand the DEF template in the same makefile instead.
        parts = re.findall(
            r's/XX/ +(_[^\n/]+)/" blankln.txt >> \$\(DEVICE\).def',
            (drv / "MAKEFILE").read_text("cp437"),
        )
        assert len(parts) == 6
        (drv / "VTDAPI.DEF").write_bytes(
            (
                "\r\n".join(
                    [
                        "LIBRARY VTDAPI",
                        "PROTMODE",
                        "EXETYPE DEV386",
                        "SEGMENTS",
                        *parts,
                        "EXPORTS",
                        "VTDAPI_DDB @1",
                        "",
                    ]
                )
            ).encode()
        )
    if name == "calc":
        link = root / "APPS/CALC/SCICALC.LNK"
        link.write_bytes(link.read_bytes().replace(b"mlibcew", b"mlibcaw"))
        mf = root / "APPS/CALC/MAKEFILE"
        mf.write_bytes(mf.read_bytes().replace(b"-FPc", b"-FPa"))
    bat.write_bytes(commands.replace("\n", "\r\n").encode())
    env = dict(
        os.environ,
        HOME=str(stage.parent),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
    )
    if Path("scratch/dos/usr/bin/dosbox").exists():
        env.update(
            PATH=str(stage.parent / "dos/usr/bin") + ":" + env["PATH"],
            LD_LIBRARY_PATH=str(stage.parent / "dos/usr/lib/x86_64-linux-gnu"),
        )
    print("Building", name, flush=True)
    with open(stage.parent / (name + ".out"), "w") as output:
        proc = subprocess.run(
            [
                "timeout",
                "420",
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
                bat.name,
            ],
            env=env,
            stdout=output,
            stderr=output,
        )
    output = log.read_text("cp437") if log.exists() else ""
    if (
        proc.returncode
        or not output
        or re.search(r"fatal error|error [a-z]+[0-9]+ *:|: stop\.", output, re.I)
    ):
        print(name, "FAILED", output[-300:], flush=True)
        return False
    print(name, "done", flush=True)
    return True


if __name__ == "__main__":
    prepare()
    # Schedule the longest jobs first and preserve shared directory and library dependencies.
    needs = {
        "vsbd": ["vadlib"],
        "sb": ["vsbd"],
        "vmapps": ["enhance"],
        "pifedit": ["enhance", "vmapps"],
        "vtdapi": ["timer", "enhance"],
        "panel": ["shell"],
        "dswap": ["wswap"],
        "calend": ["common"],
        "lz": ["lzlib"],
        **{j: ["fonts"] for j in ("sysfont", "fixfont", "sans", "serif", "cour")},
    }
    first = [
        "user",
        "enhance",
        "gdi",
        "viewer",
        "manual",
        "winfile",
        "vga",
        "kernel",
        "shell",
        "fonts",
        "common",
        "lzlib",
        "timer",
        "wswap",
    ]
    wanted = list(dict.fromkeys(sys.argv[1:] or first + list(jobs)))
    if set(wanted) - jobs.keys():
        sys.exit("Unknown build target")
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        tasks = {}

        def schedule(job):
            if job in tasks:
                return
            deps = [d for d in needs.get(job, []) if d in wanted]
            for d in deps:
                schedule(d)
            tasks[job] = pool.submit(
                lambda: all(tasks[d].result() for d in deps) and build(job)
            )

        for job in wanted:
            schedule(job)
        failed = [name for name, future in tasks.items() if not future.result()]
        if failed:
            sys.exit("Failed or skipped: " + ", ".join(failed))
