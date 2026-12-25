"""Extract a verified Win31 MODE1/2352 dump without mounting or running it."""
import hashlib, pycdlib
from pathlib import Path
for name,md5 in [('Win31.bin','c4d42aec681cde0836b4788dffcd8640'),('Win31.cue','74b754ad7dd6a9f5db60e337f89ad04b')]:
    with open(name,'rb') as f:
        if hashlib.file_digest(f,'md5').hexdigest()!=md5:
            raise ValueError(f'{name} did not match archive metadata')
Path('scratch').mkdir(exist_ok=True)
with open("Win31.bin","rb") as f, open("scratch/data.iso","wb") as out:
    while b:=f.read(2352):
        out.write(b[16:2064])
iso=pycdlib.PyCdlib()
iso.open("scratch/data.iso")
base=Path("source").resolve()
count=0
for p,dirs,files in iso.walk(iso_path="/"):
    for name in files:
        path=p.rstrip("/")+"/"+name
        dest=base/path[1:].split(';')[0]
        if not dest.resolve().is_relative_to(base): raise ValueError(path)
        dest.parent.mkdir(parents=True,exist_ok=True)
        iso.get_file_from_iso(local_path=str(dest),iso_path=path)
        count+=1
print(f'Extracted {count} files')
iso.close()
