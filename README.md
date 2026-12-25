# Windows 3.1 on a browser x86 PC

Boot an emulated PC from its BIOS in a desktop browser. [v86](https://github.com/copy/v86) runs the x86 processor in WebAssembly, with 16 MiB of RAM, VGA, a 32 MiB IDE drive, PS/2 input and Sound Blaster audio. SeaBIOS loads the master boot record, which starts MS-DOS 4.00 from a FAT16 partition. Everything runs locally after the static files load.

**A fresh clone boots MS-DOS.** Load a local Windows image to run the native Windows desktop. The Windows build targets **Windows 3.1 (3.10)** despite the repository name. The original CD, Windows software and HIMEM.SYS are excluded from the public checkout.

[**Start the PC on GitHub Pages**](https://andeplane.github.io/win311-emulated-cpu/)

## Run locally

```sh
git clone https://github.com/andeplane/win311-emulated-cpu.git
cd win311-emulated-cpu
python3 -m http.server 3000 --bind 127.0.0.1 --directory web
```

Open [http://127.0.0.1:3000/](http://127.0.0.1:3000/) in a current desktop browser. Click the display and try `MEM` or `DIR C:\DOS`. No npm install or DOSBox is needed to run the PC.

![The browser PC after booting the included disk and running MEM](docs/dos.png)

## Run Windows

1. Open [the PC](https://andeplane.github.io/win311-emulated-cpu/) and click **Load Windows** or drop your `Windows31.img` or `.img.gz` onto the page. Compressed images work as downloaded.
2. Windows starts automatically. This browser remembers the disk for future visits. If drive C already contains work, the PC asks before replacing it. Use **Files → Download .img** first for a backup.
3. Use **Machine** to choose 386 Enhanced Mode, Standard Mode or the DOS prompt. Choose **Start Windows** to return from a DOS boot with Windows already installed.

**Need a disk?** Use a Windows drive exported by this project or [build one from your source CD](#windows-31). The loader expects the project's FAT16 layout and eight-byte `BOOT.BAT`. Retail floppies, ISO files and arbitrary hard disks won't load. The image stays local to your browser.

Double-click an icon to launch a program. Click the display for audio and keyboard focus. Use **Sync mouse** if the guest pointer drifts. **Pause** stops the virtual CPU while the page remains open.

Save documents inside the guest, then click **Save disk** to persist drive C in IndexedDB. Reloading boots the last saved disk and discards unsaved changes and RAM. All three modes share the same drive on this browser origin. **Files** can export individual files or the whole disk. **Machine → Restore original disk** deletes the saved disk and returns to the included MS-DOS image.

## Build the disks

The following optional steps use Linux, Bash, Python 3.11+, GNU coreutils, file, curl, unzip, gzip, NASM, mtools and DOSBox 0.74-3. Run commands from the repository root in a path without spaces. DOSBox hosts historical compilers during the build. The browser runs v86.

### MS-DOS

```sh
mkdir -p scratch/pcbuild
curl -fL https://codeload.github.com/microsoft/MS-DOS/zip/refs/heads/main -o scratch/pcbuild/msdos.zip
python3 machine/msdos.py
bash machine/build.sh dos
```

The build checks the SHA-256 of the Microsoft archive against the snapshot at [2d04cacc](https://github.com/microsoft/MS-DOS/tree/2d04cacc5322951f187bb17e017c12920ac8ebe2/v4.0). If upstream main changes, the check will stop the build. It stages sources under `scratch/msdos`, builds the boot sector, IO.SYS, kernel, COMMAND.COM and 14 utilities, then installs them on the IDE disk. The public image lives at `web/machine/dos.img.gz`.

### Windows 3.1

Build MS-DOS above first. Supply your own authorized copy of the [IBM Win-OS/2 source CD](https://archive.org/details/ibm-os2-v2.x-windows-3.1-source-code) labeled `970720_0047`. Put `Win31.bin` and `Win31.cue` at the repository root. The extractor checks both files against the archive metadata. Use an isolated build environment for legacy toolchains.

```sh
python3 -m pip install --target scratch/python pycdlib==1.23.0
PYTHONPATH="$PWD/scratch/python" python3 extract.py
bash native.sh
bash kernel.sh
python3 buildos.py
python3 disk.py
bash machine/build.sh windows
```

Load `scratch/pcbuild/drive.img` or `web/machine/drive.img.gz` with **Load Windows**. Each disk build replaces the raw image. Keep the Windows outputs private when serving or copying the web directory.

The scripts compile the retail 386 kernel, Clock, Calculator and other desktop components using the CD toolchain. They stage files under `scratch/drive`, assemble WIN.COM, check Win16 imports and package the desktop with drivers, fonts and Help files. Some components, including HIMEM.SYS, come prebuilt from the CD. Calculator uses alternate floating-point support because WIN87EM.DLL was missing. The build selects BIOS disk access and disables paging. It doesn't reproduce every feature of a retail distribution.

## Browser verification

Start the server above and install Node.js, Playwright and Chromium. Set `CHROMIUM` if the executable is outside `/usr/bin/chromium`.

```sh
npm install --no-save playwright
node test-machine.cjs http://127.0.0.1:3000/machine/
# With a locally built Windows image
WINDOWS_IMG=web/machine/drive.img.gz node test-machine.cjs http://127.0.0.1:3000/machine/
```

The tests boot DOS, run MEM and reject a malformed image. The extended test loads Windows, pauses and resumes the CPU, opens Notepad with the PS/2 mouse, writes and exports a document, verifies persistence, reads it with DOS TYPE and restarts in Standard Mode. Screenshots go to `scratch/`.

## Update GitHub Pages

GitHub Pages serves the root of the `gh-pages` branch. After testing and pushing a change to `main`, a maintainer can publish the committed `web/` tree from the repository root.

```sh
git fetch origin main gh-pages
git ls-tree -r --name-only origin/main:web
```

Check the list before publishing. It should include `machine/dos.img.gz` and exclude any local Windows images. The commands below use only files tracked in Git.

```sh
revision=$(git commit-tree origin/main:web -p origin/gh-pages -m "Publish browser PC from $(git rev-parse --short origin/main)")
git push origin "$revision":refs/heads/gh-pages
```

Check the [Pages deployment](https://github.com/andeplane/win311-emulated-cpu/actions) and run `node test-machine.cjs https://andeplane.github.io/win311-emulated-cpu/machine/` after it completes.

## Sources and licenses

See [software notices](web/machine/NOTICE.txt) for v86, SeaBIOS, VGA firmware and the IBM/Microsoft MIT release of MS-DOS. Those licenses do not grant rights to Windows.
