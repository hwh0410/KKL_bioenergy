#!/usr/bin/env python3
"""V2.4.0: procedural daylight environment and material-only rendering upgrade."""
import json,math,struct,gzip,pathlib,shutil,copy
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.6'
raw=gzip.decompress((base/'model.glb.gz').read_bytes())
n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a
g=json.loads(raw[20:20+n]);binary=raw[20+n:]
original=copy.deepcopy(g)
def linear(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
changed=0
for m in g['materials']:
    name=m.get('name','')
    # Pickable materials retain their unique identity; resolve their authored parent name.
    if name.startswith('KKL_EQ|'):
        try:name=original['materials'][int(name.rsplit('|',1)[1])].get('name','')
        except (ValueError,IndexError):continue
    key=name.lower().split()[-1] if name else ''
    p=m.get('pbrMetallicRoughness')
    if not p:continue
    style={'steel':(.78,.29),'seam':(.65,.36),'roof':(.55,.38),'dark':(.35,.43),'louver':(.25,.52),'membrane':(.0,.69),'membrane_seam':(.0,.76),'concrete':(.0,.86),'gaspipe':(.36,.34),'feedpipe':(.3,.4),'digestpipe':(.3,.4),'hotpipe':(.35,.36),'returnpipe':(.3,.4),'coolpipe':(.35,.36),'coolreturn':(.35,.36),'liquidpipe':(.35,.36),'recyclepipe':(.35,.36),'odorpipe':(.22,.46),'treatedpipe':(.22,.46)}
    if key in style:
        p['metallicFactor'],p['roughnessFactor']=style[key];changed+=1
        if key in ('steel','seam','dark','gaspipe','hotpipe','coolpipe','liquidpipe'):
            c=p.get('baseColorFactor',[1,1,1,1]);p['baseColorFactor']=[max(0,min(1,v*.93)) for v in c[:3]]+c[3:]
assert changed>0
assert all(g[k]==original[k] for k in ('nodes','meshes','accessors','bufferViews','scenes','extras'))
g['asset']['generator']='KKL V2.4.0 daylight rendering'
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
out=struct.pack('<4sIII',b'glTF',2,20+len(payload)+len(binary),len(payload))+struct.pack('<I',0x4e4f534a)+payload+binary
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
# Locally generated Radiance HDR, no external asset/network dependency.
W,H=256,128
sun=(.57,.76,.31);norm=math.sqrt(sum(v*v for v in sun));sun=tuple(v/norm for v in sun)
def rgbe(rgb):
    v=max(rgb)
    if v<1e-30:return (0,0,0,0)
    f,e=math.frexp(v);scale=f*256/v
    return tuple(min(255,int(c*scale)) for c in rgb)+(e+128,)
with (root/'daylight.hdr').open('wb') as f:
    f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {H} +X {W}\n'.encode())
    for y in range(H):
        theta=math.pi*(y+.5)/H;row=[]
        for x in range(W):
            phi=2*math.pi*(x+.5)/W;d=(math.sin(theta)*math.cos(phi),math.cos(theta),math.sin(theta)*math.sin(phi))
            up=d[1];a=max(0,up);dot=max(0,sum(u*v for u,v in zip(d,sun)))
            sky=(.40+.18*a,.45+.17*a,.53+.20*a) if up>=0 else (.22,.20,.17)
            # Broad directional lobe plus compact bright sun for metallic reflections.
            lobe=2.8*dot**18+24*dot**450
            row.append(rgbe(tuple(sky[i]+lobe*c for i,c in enumerate((1.,.88,.71)))))
        f.write(bytes((2,2,W>>8,W&255)))
        for c in range(4):
            for start in range(0,W,128):
                seq=bytes(p[c] for p in row[start:start+128]);f.write(bytes((len(seq),)));f.write(seq)
for name in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg','rack-plan.svg','qa-plan.svg','issues.json','routes.json','support-bridge-report.json'):shutil.copyfile(base/name,root/name)
data=json.loads((base/'visual-data.json').read_text());data['version']='2.4.0a';(root/'visual-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
qa=json.loads((base/'qa.json').read_text());qa.update(version='2.4.0a',render_materials_updated=changed,engineering_geometry_unchanged=True,environment='procedural warm clear-sky HDR daylight; not measured site lighting')
(root/'qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
print('V2.4.0 QA',json.dumps(dict(materials_updated=changed,geometry_unchanged=True,hdr_size=[W,H])))
