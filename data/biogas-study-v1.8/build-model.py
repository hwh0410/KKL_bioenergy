#!/usr/bin/env python3
"""Build and verify V1.8 from the V1.7 GLB. No dependencies beyond Python."""
import gzip, json, struct, pathlib
root=pathlib.Path(__file__).resolve().parent
layout=json.loads((root/'layout.json').read_text())
old=gzip.decompress((root.parent/'biogas-study-v1.7/model.glb.gz').read_bytes())
assert old[:4]==b'glTF' and struct.unpack_from('<I',old,8)[0]==len(old)
n,typ=struct.unpack_from('<II',old,12)
assert typ==0x4e4f534a
g=json.loads(old[20:20+n])
binary=old[20+n:]
ox,oz=layout['coordinate_system']['origin_world_xz']
zones={z['id']:z for z in layout['zones']}
roads={r['id']:r for r in layout['roads']}
places={p['id']:p for p in layout['placements']}
changes=layout['rearrangement']['zone_z_translation_m']
road_changes=layout['rearrangement']['road_changes']
counts={'body':0,'reserve':0,'zone':0,'road':0}
for node in g['nodes']:
    e=node.get('extras',{})
    kind=e.get('kind')
    if kind not in counts: continue
    ident=e['id']
    if kind in ('body','reserve'):
        p=places[ident]; r=p[kind]; dz=changes.get(p['zone'],0)
        assert abs(node['translation'][2]+dz-(oz+r['z']+r['d']/2))<1e-5
        node['translation'][2]+=dz
    elif kind=='zone':
        r=zones[ident]; node['translation'][2]+=changes.get(ident,0)
    else:
        if ident not in road_changes: continue
        r=roads[ident];node['translation'][2]=oz+r['z']+r['d']/2;node['scale'][2]=r['d']
    assert abs(node['translation'][0]-(ox+r['x']+r['w']/2))<1e-5
    assert abs(node['translation'][2]-(oz+r['z']+r['d']/2))<1e-5
    assert abs(node['scale'][0]-r['w'])<1e-5 and abs(node['scale'][2]-r['d'])<1e-5
    if kind=='body': assert abs(node['scale'][1]-r['h'])<1e-5
    node['name']=node['name'].replace('V1.7','V1.8')
    counts[kind]+=1
assert counts['body']==98 and counts['reserve']==98 and counts['zone']==9 and counts['road']==3, counts
g['asset']['generator']='KKL V1.8 zone exchange; V1.7 meshes preserved'
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode()
payload+=b' '*(-len(payload)%4)
result=struct.pack('<4sIII',b'glTF',2,20+len(payload)+len(binary),len(payload))+struct.pack('<I',0x4e4f534a)+payload+binary
(root/'model.glb.gz').write_bytes(gzip.compress(result,mtime=0))
assert gzip.decompress((root/'model.glb.gz').read_bytes())==result
print('V1.8 validated',counts,len(result))
