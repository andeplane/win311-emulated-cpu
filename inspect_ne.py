from pathlib import Path
import sys, struct


def imports(path):
    data = Path(path).read_bytes()
    ne = struct.unpack_from("<I", data, 60)[0]
    if data[ne : ne + 2] != b"NE":
        return {}

    def w(offset):
        return struct.unpack_from("<H", data, ne + offset)[0]

    def string(off):
        return data[ne + off + 1 : ne + off + 1 + data[ne + off]].decode("cp437")

    names = [string(w(42) + w(w(40) + i * 2)) for i in range(w(30))]
    return {string(w(38)): names}


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(Path(f).name, imports(f))
