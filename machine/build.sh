#!/bin/bash
set -euo pipefail
root=$PWD
target=${1:-dos}
case "$target" in
    dos|windows) ;;
    *) echo "Usage: bash machine/build.sh [dos|windows]" >&2; exit 2 ;;
esac
mkdir -p scratch/pcbuild
cd scratch/pcbuild
export PATH=$PWD/usr/bin:$PATH
dos=../msdos/SRC
files=$(mktemp -d "$PWD/install.XXXXXX")
trap 'rm -rf "$files"' EXIT
nasm "$root/machine/mbr.asm" -o drive.img
truncate -s $((65*16*63*512)) drive.img
dd if="$dos/BOOT/MSBOOT.BIN" of=msboot.bin bs=512 skip=62 count=1 status=none
part=drive.img@@32256
mformat -i "$part" -B msboot.bin -N 0x31000400 -T 65457 -H 63 -h 16 -s 63 -c 4 ::
printf '\200' | dd of=drive.img bs=1 seek=$((32256+36)) conv=notrunc status=none
mcopy -i "$part" "$dos/BIOS/IO.SYS" "$dos/DOS/MSDOS.SYS" "$dos/CMD/COMMAND/COMMAND.COM" ::
mattrib -i "$part" +s +r +h ::IO.SYS ::MSDOS.SYS
extra=()
out=dos.img.gz
if [[ $target == windows ]]; then
    cp "$root/source/WIN31/WIN31/BUILD/NODEBUG/HIMEM.SYS" "$files"/
    unzip -qo "$root/scratch/windows.zip" 'WINDOWS/*' -d "$files"
    # Use BIOS disk access with no paging VxD. Match the emulated SB16 IRQ.
    sed 's/$/\r/' "$root/machine/v86.ini" >settings.txt
    sed -i '/^\[386Enh\]/r settings.txt
/^device=\*\(cdpscsi\|blockdev\|pagefile\|pageswap\)/d
/^network=\*/d
s/^int=7/int=5/'  "$files"/WINDOWS/SYSTEM.INI
    sed 's/$/\r/' "$root/machine/config.sys" >"$files"/CONFIG.SYS
    sed 's/$/\r/' "$root/machine/autoexec.bat" >"$files"/AUTOEXEC.BAT
    printf 'WIN /3\r\n' >"$files/BOOT.BAT"
    extra=(HIMEM.SYS WINDOWS)
    out=drive.img.gz
else
    printf '%s\r\n' 'FILES=60' 'BUFFERS=20' 'SHELL=C:\COMMAND.COM C:\ /E:1024 /P' >"$files/CONFIG.SYS"
    printf '%s\r\n' '@echo off' 'prompt $p$g' 'path C:\;C:\DOS' 'ver' \
        'echo Type DIR C:\DOS to see the installed tools.' \
        'echo To start Windows, select Load Windows or drop your disk onto the page.' \
        'call C:\BOOT.BAT' >"$files/AUTOEXEC.BAT"
    printf '%s\r\n' 'CD \  ' >"$files/BOOT.BAT"
fi
mkdir "$files/DOS"
for item in ATTRIB.EXE CHKDSK.COM COMP.COM EDLIN.COM FC.EXE FIND.EXE LABEL.COM MEM.EXE MODE.COM MORE.COM SHARE.EXE SORT.EXE TREE.COM XCOPY.EXE; do
    cp "$dos/CMD/${item%.*}/$item" "$files/DOS/"
done
for item in CONFIG.SYS AUTOEXEC.BAT BOOT.BAT DOS "${extra[@]}"; do
    mcopy -i "$part" -s "$files/$item" ::
done
mdir -a -i "$part" ::
gzip -n -c drive.img > "$root/web/machine/$out"
