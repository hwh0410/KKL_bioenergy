"""Fetch CC0 Poly Haven HDRI files into the Pages artifact, not the Git history."""
import pathlib,urllib.request,time,re,sys,hashlib,json
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
assets=['sunflowers_puresky','hilly_terrain_01_puresky']
manifest={}
for asset in assets:
 for res,width in [('1k',1024),('2k',2048),('4k',4096)]:
  name=f'{asset}_{res}.hdr'
  url=f'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{res}/{name}'
  for attempt in range(3):
   try:
    req=urllib.request.Request(url,headers={'User-Agent':'KKL-bioenergy-CC0-sky-build/1.0'})
    with urllib.request.urlopen(req,timeout=90) as r: data=r.read(80_000_001)
    assert len(data)<80_000_001 and len(data)>10000
    assert data.startswith((b'#?RADIANCE',b'#?RGBE'))
    match=re.search(rb'-Y\s+(\d+)\s+\+X\s+(\d+)',data[:8192])
    assert match and int(match[2])==width and int(match[1])==width//2,(name,match)
    (out/name).write_bytes(data)
    manifest[name]={'source':url,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'license':'CC0'}
    print(name,len(data),'bytes',flush=True);break
   except Exception as e:
    if attempt==2:raise
    print('Retry',name,str(e),flush=True);time.sleep(2**attempt)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
(out/'LICENSE.txt').write_text('Poly Haven CC0 sky assets. Original photography: Sergej Majboroda. Pure sky edits: Jarod Guest. https://polyhaven.com/license\nhttps://polyhaven.com/a/sunflowers_puresky\nhttps://polyhaven.com/a/hilly_terrain_01_puresky\n')
