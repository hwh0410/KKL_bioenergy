#!/usr/bin/env python3
"""V2.3.6: unique per-equipment picking materials; geometry unchanged."""
import pathlib,json,gzip,struct,copy,shutil,collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.5'
raw=gzip.decompress((base/'model.glb.gz').read_bytes())
n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a
g=json.loads(raw[20:20+n]);binary=raw[20+n:]
data=json.loads((base/'visual-data.json').read_text())
ids={e['id'] for e in data['equipment']}
mapping={};counts=collections.Counter();original=copy.deepcopy(g['nodes'])
for node in g['nodes']:
    e=node.get('extras',{});ident=e.get('id')
    if e.get('kind')!='body' or ident not in ids or 'mesh' not in node:continue
    mesh=copy.deepcopy(g['meshes'][node['mesh']])
    for p in mesh['primitives']:
        old=p.get('material')
        key=(ident,old)
        if key not in mapping:
            mat=copy.deepcopy(g['materials'][old]) if old is not None else {}
            mat['name']='KKL_EQ|'+ident+'|'+str(old)
            mapping[key]=len(g['materials']);g['materials'].append(mat)
        p['material']=mapping[key]
    node['mesh']=len(g['meshes']);g['meshes'].append(mesh);counts[ident]+=1
assert set(counts)==ids and len(ids)==98,(len(counts),sorted(ids-set(counts)))
for a,b in zip(original,g['nodes']):
    assert {k:v for k,v in a.items() if k!='mesh'}=={k:v for k,v in b.items() if k!='mesh'}
    if a.get('mesh')!=b.get('mesh'):
        aa=g['meshes'][a['mesh']]['primitives'];bb=g['meshes'][b['mesh']]['primitives']
        assert [{k:v for k,v in p.items() if k!='material'} for p in aa]==[{k:v for k,v in p.items() if k!='material'} for p in bb]
g['asset']['generator']='KKL V2.3.6 equipment picking'
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
out=struct.pack('<4sIII',b'glTF',2,20+len(payload)+len(binary),len(payload))+struct.pack('<I',0x4e4f534a)+payload+binary
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg','rack-plan.svg','qa-plan.svg','issues.json','routes.json','support-bridge-report.json'):shutil.copyfile(base/n,root/n)
data['version']='2.3.6';data['picking']={'equipment_count':len(counts),'material_count':len(mapping),'method':'frontmost surface material identity','geometry_unchanged':True}
(root/'visual-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
qa=json.loads((base/'qa.json').read_text());qa.update(version='2.3.6',equipment_pickable=len(counts),equipment_pick_materials=len(mapping),engineering_geometry_unchanged=True)
(root/'qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
print('V2.3.6 QA',json.dumps(data['picking']))
