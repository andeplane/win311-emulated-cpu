#!/bin/bash
set -eu
mkdir -p native scratch
stage=$(mktemp -d "$PWD/scratch/build.XXXXXX")
cp -r source/WIN31/SONIC/TOOLS/{BIN,LIB,INC} "$stage"
cp source/WIN31/DOS/TOOLS/BIN/EXE2BIN.EXE "$stage/BIN"
for app in CLOCK CALC; do
    cp -r source/WIN31/WIN31/APPS/$app "$stage"
    cp "$stage/$app/MESSAGES/USA/"* "$stage/$app"
done
sed 's/\r*$/\r/' MAKE.BAT > "$stage/MAKE.BAT"
export HOME=$PWD/scratch SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
if [ -x scratch/dos/usr/bin/dosbox ]; then
    export PATH="$PWD/scratch/dos/usr/bin:$PATH" LD_LIBRARY_PATH="$PWD/scratch/dos/usr/lib/x86_64-linux-gnu"
fi
echo "Building in $stage"
timeout 180 dosbox -c 'config -set cpu cycles=100000' -c "mount c $stage" -c 'c:' -c 'config -securemode' -c 'make.bat' > "$stage/log" 2>&1
for app in CLOCK CALC; do
    file "$stage/$app/$app.EXE" | grep 'MS Windows 3.10'
    cp "$stage/$app/$app.EXE" native/
    cat "$stage/$app/"*.LOG > "native/$app.log"
done
