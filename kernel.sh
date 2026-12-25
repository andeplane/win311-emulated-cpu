#!/bin/bash
set -eu
mkdir -p scratch native
stage=$(mktemp -d "$PWD/scratch/kernel.XXXXXX")
echo "$stage"
mkdir -p "$stage/WIN31/CORE"
cp -r source/WIN31/WIN31/DEV "$stage/WIN31"
cp -r source/WIN31/WIN31/CORE/{KERNEL,INC,LIBW} "$stage/WIN31/CORE"
cat <<'BAT' | sed 's/$/\r/' > "$stage/K.BAT"
@echo off
set path=D:\WIN31\DEV\TOOLS;Z:\
set lib=D:\WIN31\CORE\LIBW;D:\WIN31\DEV\LIB
set include=D:\WIN31\CORE\INC;D:\WIN31\DEV\INC
set make=XMSMAKE
cd \WIN31\CORE\KERNEL
xmsmake r386 > D:\KRNL.LOG
exit
BAT
export HOME=$PWD/scratch SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
if [ -x scratch/dos/usr/bin/dosbox ]; then
    export PATH="$PWD/scratch/dos/usr/bin:$PATH" LD_LIBRARY_PATH="$PWD/scratch/dos/usr/lib/x86_64-linux-gnu"
fi
timeout 300 dosbox -c 'config -set cpu cycles=max' -c "mount d $stage" -c 'd:' -c 'config -securemode' -c 'k.bat' > "$stage/log" 2>&1
tail -20 "$stage/KRNL.LOG"
out="$stage/WIN31/CORE/KERNEL/RETAIL3"
file "$out/KRNL386.EXE" | grep 'MS Windows'
cp "$out"/KRNL386{.EXE,.SYM,F.SYM,F.MAP} native/
cp "$stage/KRNL.LOG" native/KRNL386.log
