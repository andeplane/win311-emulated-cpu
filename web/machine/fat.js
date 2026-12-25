// Read DOS 8.3 entries from the single FAT16 partition on this virtual disk.
// The only host edit is the fixed-size boot command, before the BIOS starts.
class DosDisk {
  constructor(buffer) {
    this.buffer = buffer;
    this.view = new DataView(buffer);
    const base = 512 * this.view.getUint32(446 + 8, true);
    const sector = this.word(base + 11);
    const fatSize = sector * this.word(base + 22);
    this.block = sector * this.view.getUint8(base + 13);
    this.fat = base + sector * this.word(base + 14);
    this.root = this.fat + fatSize * this.view.getUint8(base + 16);
    this.data = this.root + 32 * this.word(base + 17);
    if (
      sector !== 512 ||
      this.block !== 2048 ||
      this.data > buffer.byteLength ||
      this.word(510) !== 0xaa55
    )
      throw Error("Unexpected disk format");
  }
  word(i) {
    return this.view.getUint16(i, true);
  }
  *chain(first) {
    const seen = new Set();
    let n = first;
    while (n >= 2 && n < 0xfff8) {
      const offset = this.data + (n - 2) * this.block;
      if (seen.has(n) || offset + this.block > this.buffer.byteLength)
        throw Error("Invalid FAT chain");
      seen.add(n);
      yield offset;
      n = this.word(this.fat + n * 2);
    }
  }
  *files(dir = 0, prefix = "", seen = new Set()) {
    if (seen.has(dir)) return;
    seen.add(dir);
    const dec = new TextDecoder("windows-1252");
    for (const base of dir ? this.chain(dir) : [this.root]) {
      for (let i = base; i < (dir ? base + this.block : this.data); i += 32) {
        const first = this.view.getUint8(i),
          flags = this.view.getUint8(i + 11);
        if (!first) return;
        if (first === 0xe5 || first === 46 || flags & 8) continue;
        const short = dec.decode(new Uint8Array(this.buffer, i, 11));
        const name =
          prefix +
          [short.slice(0, 8).trimEnd(), short.slice(8).trimEnd()]
            .filter(Boolean)
            .join(".");
        const head = this.word(i + 26);
        if (flags & 16) yield* this.files(head, name + "\\", seen);
        else yield { name, head, size: this.view.getUint32(i + 28, true) };
      }
    }
  }
  read(file) {
    if (file.size > this.buffer.byteLength) throw Error("Invalid file size");
    const bytes = new Uint8Array(file.size);
    let pos = 0;
    for (const offset of this.chain(file.head)) {
      const count = Math.min(this.block, file.size - pos);
      bytes.set(new Uint8Array(this.buffer, offset, count), pos);
      if ((pos += count) === file.size) break;
    }
    if (pos !== file.size) throw Error("Incomplete file");
    return bytes;
  }
  boot(mode) {
    const cmds = { enhanced: "WIN /3", standard: "WIN /S", dos: "CD \\  " };
    const file = [...this.files()].find((f) => f.name === "BOOT.BAT");
    if (file?.size !== 8 || file.head < 2)
      throw Error("BOOT.BAT is missing or modified");
    const offset = this.chain(file.head).next().value;
    const cmd = new TextDecoder().decode(this.read(file)).trimEnd();
    const known = Object.keys(cmds).find((m) => cmds[m].trimEnd() === cmd);
    if (!known) throw Error("Custom BOOT.BAT detected");
    if (!Object.hasOwn(cmds, mode)) return known;
    new Uint8Array(this.buffer, offset, 8).set(
      new TextEncoder().encode(cmds[mode] + "\r\n"),
    );
    return mode;
  }
}
