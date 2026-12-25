"""Stage the Windows directory for the FAT16 disk builder."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from inspect_ne import imports
import struct, os, io, wave, math

base = Path(os.environ.get("BUILD_DRIVE", "scratch/drive")) / "WIN31"
disk = {}
modules = {}


def put(path, data):
    if isinstance(data, str):
        data = data.replace("\n", "\r\n").encode("cp437")
    disk["WINDOWS/" + path] = data


def copy(path, rename=None):
    f = base / path
    out = rename or "SYSTEM/" + f.name
    put(out, f.read_bytes())
    if f.suffix not in [".FON", ".TSK"] and f.name not in [
        "DOSX.EXE",
        "WSWAP.EXE",
        "DSWAP.EXE",
    ]:
        modules.update(imports(f))


for file in """CORE/WINOLDAP/SWAPPER/WSWAP.EXE CORE/WINOLDAP/SWAPPER/DSWAP.EXE CORE/WINOLDAP/WOA286RM/WINOLDAP.MOD
CORE/SHELL/CONTROL/MAIN.CPL ../SONIC/TIMER/TIMER.DRV CORE/DOSX/DOSX.EXE CORE/KERNEL/RETAIL2/KRNL286.EXE CORE/SYSTEM/SYSTEM.DRV
CORE/GDI/RETAIL/GDI.EXE CORE/USER/RETAIL/USER.EXE CORE/LANGUAGE/LANGENG.DLL
DRIVERS/DISPLAY/4PLANE/VGA/VGA.DRV DRIVERS/KEYBOARD/KBD.DRV
DRIVERS/MOUSE/801/MOUSE.DRV DRIVERS/COMM/COMM.DRV
../SONIC/MMSOUND/MMSOUND.DRV ../SONIC/MMSYSTEM/MMSYSTEM.DLL
CORE/FONTS/SYSTEM/VGA/VGASYS.FON CORE/FONTS/FIXED/VGA/VGAFIX.FON
CORE/FONTS/FIXED/VGA/VGAOEM.FON CORE/FONTS/SSERIF/SSERIFE.FON
CORE/FONTS/SERIF/SERIFE.FON CORE/FONTS/COUR/COURE.FON
CORE/SHELL/LIBRARY/SHELL.DLL SDK/COMMDLG/COMMDLG.DLL SDK/VER/VER.DLL
SDK/OLE/CLIENT/RETAIL/OLECLI.DLL SDK/OLE/SERVER/RETAIL/OLESVR.DLL APPS/PBRUSH/PBRUSH.DLL CORE/LZ/LZEXPAND/LZEXPAND.DLL SDK/DDEML/RETAIL/DDEML.DLL""".split():
    copy(file)
for file in ["CORE/SHELL/PROGMAN/PROGMAN.EXE", "CORE/SHELL/TASKMAN/TASKMAN.EXE"]:
    copy(file, Path(file).name)
put(
    "SYSTEM/VGACOLOR.2GR",
    (base / "CORE/WINOLDAP/GRABBERS/VGA/VGACOLOR/VGACOLOR.2GR").read_bytes(),
)
put("SYSTEM/WINOA386.MOD", (base / "WIN386R/WINOA386.MOD").read_bytes())
for f in (base / "WIN386R").glob("*.FON"):
    put("SYSTEM/" + f.name, f.read_bytes())
put("SYSTEM/VGA.3GR", (base / "WIN386R/VGA.3GR").read_bytes())
put("SYSTEM/VTDAPI.386", (base / "../SONIC/BIN/VTDAPI.386").read_bytes())
put("SYSTEM/WIN386.EXE", (base / "WIN386R/WIN386.EXE").read_bytes())
put("SYSTEM/KRNL386.EXE", Path("native/KRNL386.EXE").read_bytes())
for driver in ["MCIWAVE.DRV", "DRIVERS.CPL", "SND.CPL"]:
    copy("../SONIC/BIN/" + driver)
copy("../SONIC/BIN/SNDBLST2.DRV", "SYSTEM/SNDBLST.DRV")
for driver in ["VSBD.386", "VADLIBD.386"]:
    put("SYSTEM/" + driver, (base / "../SONIC/BIN" / driver).read_bytes())
# A short non-musical test beep for the Windows sound control panel.
beep = io.BytesIO()
with wave.open(beep, "wb") as w:
    w.setparams((1, 1, 11025, 0, "NONE", ""))
    w.writeframes(
        bytes(
            128 + round(65 * math.sin(2 * math.pi * i * 740 / 11025) * (1 - i / 2000))
            for i in range(2000)
        )
    )
put("BEEP.WAV", beep.getvalue())
put(
    "WIN.COM",
    b"".join(
        (base / "CORE/WINOLDAP/SETUP" / f).read_bytes()
        for f in ["WIN.CNF", "VGALOGO.LGO", "VGALOGO.RLE"]
    ),
)

apps = [
    ("File Manager", "CORE/SHELL/WINFILE/LFN/WINFILE.EXE"),
    ("Notepad", "APPS/NOTEPAD/NOTEPAD.EXE"),
    ("Calculator", "APPS/CALC/CALC.EXE"),
    ("Clock", Path("native/CLOCK.EXE").resolve()),
    ("Paintbrush", "APPS/PBRUSH/PBRUSH.EXE"),
    ("Control Panel", "CORE/SHELL/CPL/CONTROL.EXE"),
    ("Character Map", "APPS/CHARMAP/CHARMAP.EXE"),
    ("Cardfile", "APPS/CARDFILE/CARDFILE.EXE"),
    ("Calendar", "APPS/CALENDAR/CALENDAR.EXE"),
    ("Clipboard", "APPS/CLIPBRD/CLIPBRD.EXE"),
    ("Windows Version", "APPS/SETUP/WINVER/WINVER.EXE"),
    ("Write", "APPS/WRITE/WRITE.EXE"),
]
utilities = [
    ("Windows Tutorial", "APPS/TUTOR/WINTUTOR.EXE"),
    ("System Editor", "APPS/SYSEDIT/SYSEDIT.EXE"),
    ("PIF Editor", "WIN386R/PIFEDIT/PIFEDIT.EXE"),
    ("Terminal", "APPS/TERMINAL/TERMINAL.EXE"),
    ("Object Packager", "APPS/PACKAGER/PACKAGER.EXE"),
    ("Recorder", "APPS/RECORDER/RECORDER.EXE"),
    ("Media Player", "../SONIC/BIN/MPLAYER.EXE"),
    ("Sound Recorder", "../SONIC/BIN/SOUNDREC.EXE"),
    ("Print Manager", "CORE/SHELL/PRINTMAN/PRINTMAN.EXE"),
    ("Windows Help", "../WINHELP/HELP3.1/NBIN/WINHELP.EXE"),
]
copy("CORE/DEBUG/TOOLHELP/TOOLHELP.DLL")
copy("DRIVERS/PRINTERS/TTY/TTY.DRV")
copy("APPS/RECORDER/RECORDER.DLL")
put("WINTUTOR.DAT", (base / "APPS/TUTOR/WINTUTOR.DAT").read_bytes())
items = []
for label, path in apps + utilities:
    name = Path(path).name
    copy(path, name)
    items.append((label, name))
print("Apps:", items)
for name, deps in modules.items():
    missing = set(deps) - {m.upper() for m in modules}
    if missing:
        raise RuntimeError(f"Unresolved imports in {name}: {missing}")


# GROUPDEF and ITEMDEF as defined in CORE/SHELL/PROGMAN/PROGMAN.H.
# Zero icon metrics request Program Manager to extract icons from the EXEs.
def group(title, apps, minimized=False):
    n = len(apps)
    data = bytearray(34 + 2 * n)

    def string(s):
        p = len(data)
        data.extend(s.encode("cp437") + b"\0")
        if len(data) % 2:
            data.append(0)
        return p

    titlepos = string(title)
    for i, (label, cmd) in enumerate(apps):
        p = len(data)
        struct.pack_into("<H", data, 34 + 2 * i, p)
        data.extend(bytes(24))
        offsets = string(label), string(cmd), string(cmd)
        struct.pack_into(
            "<12H",
            data,
            p,
            23 + 111 * (i % 4),
            8 + 72 * (i // 4),
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            *offsets,
        )
    struct.pack_into(
        "<4s15H",
        data,
        0,
        b"PMCC",
        0,
        len(data),
        *(
            (2, 48, 26, 532, 296, 20, 288)
            if minimized
            else (1, 14, 12, 498, 282, 0xFFFF, 0xFFFF)
        ),
        titlepos,
        0,
        0,
        0,
        0,
        n,
    )
    check = -sum(struct.unpack("<%dH" % (len(data) // 2), data)) & 65535
    struct.pack_into("<H", data, 4, check)
    return data


put("CONTROL.INI", (base / "APPS/SETUP/CONTROL.SRC").read_bytes())
put("SYSTEM/MMTASK.TSK", (base / "../SONIC/MMSYSTEM/MMTASK/MMTASK.TSK").read_bytes())
for f in (base / "APPS/WALLPAPE").glob("*.BMP"):
    put(f.name, f.read_bytes())
for f in (base / "HELP").glob("*.HLP"):
    put(f.name, f.read_bytes())
fonts = []
for f in sorted((base / "CORE/FONTS/TRUETYPE").glob("*.TTF")):
    fot = base / "BUILD/NODEBUG" / (f.stem + ".FOT")
    if not fot.exists():
        continue
    put("SYSTEM/" + f.name, f.read_bytes())
    put("SYSTEM/" + fot.name, fot.read_bytes())
    families = {
        "ARIAL": "Arial",
        "TIMES": "Times New Roman",
        "COUR": "Courier New",
        "SYMBOL": "Symbol",
        "WINGDING": "Wingdings",
    }
    family = next(key for key in families if f.stem.startswith(key))
    style = {"": "", "BD": " Bold", "I": " Italic", "BI": " Bold Italic"}[
        f.stem[len(family) :]
    ]
    fonts.append(families[family] + style + " (TrueType)=" + fot.name)
put("MAIN.GRP", group("Main", items[: len(apps)]))
put("TOOLS.GRP", group("Utilities", items[len(apps) :], True))
put(
    "PROGMAN.INI",
    r"""[Settings]
Window=42 44 594 450 1
Order=2 1
AutoArrange=0
SaveSettings=1
[Groups]
Group1=C:\WINDOWS\MAIN.GRP
Group2=C:\WINDOWS\TOOLS.GRP
""",
)
put(
    "SYSTEM.INI",
    r"""[boot]
shell=progman.exe
display.drv=vga.drv
system.drv=system.drv
comm.drv=comm.drv
286grabber=vgacolor.2gr
386grabber=vga.3gr
network.drv=
oemfonts.fon=vgaoem.fon
fonts.fon=vgasys.fon
fixedfon.fon=vgafix.fon
mouse.drv=mouse.drv
keyboard.drv=kbd.drv
sound.drv=mmsound.drv
language.dll=langeng.dll
taskman.exe=taskman.exe
drivers=mmsystem.dll

[keyboard]
[386Enh]
display=*vddvga
keyboard=*vkd
mouse=*vmd
network=*vnetbios,*dosnet
device=*vpicd
device=*vtd
device=vtdapi.386
device=vadlibd.386
device=vsbd.386
device=*reboot
device=*vdmad
device=*vsd
device=*v86mmgr
device=*pageswap
device=*dosmgr
device=*vmpoll
device=*wshell
device=*blockdev
device=*pagefile
device=*vfd
device=*parity
device=*biosxlat
device=*vcd
device=*vmcpd
device=*combuff
device=*cdpscsi
local=CON
FileSysChange=off
[standard]
[drivers]
timer=timer.drv
wave=sndblst.drv
[mci]
WaveAudio=mciwave.drv
[sndblst.drv]
port=220
int=7
dmachannel=1
""",
)
put(
    "WIN.INI",
    r"""[windows]
load=
run=
spooler=yes
device=Generic / Text Only,TTY,FILE:
MouseSpeed=0
[ports]
FILE:=
[devices]
Generic / Text Only=TTY,FILE:
[PrinterPorts]
Generic / Text Only=TTY,FILE:,15,45
[fonts]
MS Sans Serif 8,10,12,14,18,24=SSERIFE.FON
MS Serif 8,10,12,14,18,24=SERIFE.FON
Courier 10,12,15=COURE.FON
"""
    + "\n".join(fonts)
    + r"""
[TrueType]
TTEnable=1
[extensions]
txt=notepad.exe ^.txt
wri=write.exe ^.wri
bmp=pbrush.exe ^.bmp
wav=soundrec.exe ^.wav
cal=calendar.exe ^.cal
crd=cardfile.exe ^.crd
rec=recorder.exe ^.rec
trm=terminal.exe ^.trm
ini=notepad.exe ^.ini
[embedding]
Package=Package,Package,packager.exe,picture
PBrush=Paintbrush Picture,Paintbrush Picture,pbrush.exe,picture
SoundRec=Sound,Sound,soundrec.exe,picture
[mci extensions]
wav=waveaudio
[Sounds]
SystemDefault=beep.wav, Default Beep
SystemExclamation=beep.wav, Exclamation
SystemStart=, Windows Start
SystemExit=, Windows Exit
SystemHand=beep.wav, Critical Stop
SystemQuestion=, Question
SystemAsterisk=, Asterisk
""",
)
# Stage only the Windows tree. The IDE builder installs the DOS boot files.
with ZipFile("scratch/windows.zip", "w", compression=ZIP_DEFLATED) as z:
    for name, contents in sorted(disk.items()):
        z.writestr(name, contents)
