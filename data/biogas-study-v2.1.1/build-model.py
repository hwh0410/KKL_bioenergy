#!/usr/bin/env python3
"""V2.1.1 building envelope. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.0.3'
layout=json.loads((base.parent/'biogas-study-v1.8/layout.json').read_text())
raw=gzip.decompress((base/'model.glb.gz').read_bytes())
assert raw[:4]==b'glTF' and struct.unpack_from('<I',raw,8)[0]==len(raw)
n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a
g=json.loads(raw[20:20+n]);size,typ=struct.unpack_from('<II',raw,20+n);assert typ==0x004e4942
buf=bytearray(raw[28+n:28+n+size]);assert len(buf)==size
palette={
 'steel':('#C5CDD0',.55,.43),'seam':('#A1ADB2',.45,.49),'roof':('#D5DCDE',.5,.43),
 'dark':('#526B79',.22,.58),'yellow':('#E3BD43',.1,.57),'concrete':('#D8D5CC',0,.92),
 'membrane':('#F0F0E6',0,.83),'membrane_seam':('#D7DCD3',0,.85),'rubber':('#54645F',0,.87),
 'louver':('#35474F',.15,.7),'white':('#E5E8E6',.17,.65),'green':('#A2B5A6',.18,.65),
 'standby':('#B4934C',.1,.7),'media':('#73604B',0,.98),'ceramic':('#D8C9A9',0,.45),'cladding':('#D9DFE1',.22,.65),'roofblue':('#7B929E',.30,.58),'frameblue':('#526B79',.35,.55),'door':('#8498A3',.25,.65)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.1.1 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
def accessor(values,position):
    while len(buf)%4:buf.append(0)
    off=len(buf);data=struct.pack('<%sf'%len(values),*values);buf.extend(data)
    vi=len(g['bufferViews']);g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data),'target':34962})
    a={'bufferView':vi,'componentType':5126,'count':len(values)//3,'type':'VEC3'}
    if position:a.update(min=[min(values[i::3]) for i in range(3)],max=[max(values[i::3]) for i in range(3)])
    idx=len(g['accessors']);g['accessors'].append(a);return idx
class Mesh:
    def __init__(self):self.parts=collections.defaultdict(lambda:[[],[]])
    def tri(self,k,a,b,c):
        u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
        normal=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
        d=math.sqrt(sum(i*i for i in normal))
        if d<1e-10:return
        normal=[i/d for i in normal];p,n=self.parts[k]
        for q in (a,b,c):p.extend(q);n.extend(normal)
    def quad(self,k,a,b,c,d):self.tri(k,a,b,c);self.tri(k,a,c,d)
    def box(self,k,x,y,z,w,h,d):
        a=x-w/2;b=x+w/2;c=y;f=y+h;e=z-d/2;j=z+d/2
        p=[(a,c,e),(b,c,e),(b,f,e),(a,f,e),(a,c,j),(b,c,j),(b,f,j),(a,f,j)]
        for i,q,r,s in ((0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,7,6,2),(0,1,5,4)):self.quad(k,p[i],p[q],p[r],p[s])
    def rings(self,k,rings,N=48,x=0,z=0):
        def p(r,i):return (x+r[1]*math.cos(2*math.pi*i/N),r[0],z+r[1]*math.sin(2*math.pi*i/N))
        for a,b in zip(rings,rings[1:]):
            for i in range(N):self.quad(k,p(a,i),p(b,i),p(b,i+1),p(a,i+1))
        for i in range(N):
            self.tri(k,(x,rings[0][0],z),p(rings[0],i),p(rings[0],i+1))
            self.tri(k,(x,rings[-1][0],z),p(rings[-1],i+1),p(rings[-1],i))
    def tube(self,k,a,b,r,N=8):
        v=[b[i]-a[i] for i in range(3)];length=math.sqrt(sum(i*i for i in v))
        if length<1e-9:return
        v=[i/length for i in v];ref=[0,1,0] if abs(v[1])<.9 else [1,0,0]
        u=[v[1]*ref[2]-v[2]*ref[1],v[2]*ref[0]-v[0]*ref[2],v[0]*ref[1]-v[1]*ref[0]];s=math.sqrt(sum(i*i for i in u));u=[i/s for i in u];w=[v[1]*u[2]-v[2]*u[1],v[2]*u[0]-v[0]*u[2],v[0]*u[1]-v[1]*u[0]]
        def p(c,i):return tuple(c[j]+r*(u[j]*math.cos(2*math.pi*i/N)+w[j]*math.sin(2*math.pi*i/N)) for j in range(3))
        for i in range(N):self.quad(k,p(a,i),p(a,i+1),p(b,i+1),p(b,i))
    def emit(self,name):
        primitives=[]
        for k,(p,n) in self.parts.items():
            primitives.append({'attributes':{'POSITION':accessor(p,True),'NORMAL':accessor(n,False)},'material':materials[k],'mode':4})
        idx=len(g['meshes']);g['meshes'].append({'name':name,'primitives':primitives});return idx
    def bounds(self):
        p=[v for pp,nn in self.parts.values() for v in pp];return [[min(p[i::3]),max(p[i::3])] for i in range(3)]
buildings=json.loads((root/'buildings.json').read_text())['buildings']
ox,oz=layout['coordinate_system']['origin_world_xz']
scene=g['scenes'][g.get('scene',0)]['nodes']
original_nodes=json.dumps(g['nodes'],sort_keys=True)
original_roots=scene[:]
assert len([n for n in g['nodes'] if n.get('extras',{}).get('kind')=='body'])==98
def intersects(a,b):
    return min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])>1e-7 and min(a['z']+a['d'],b['z']+b['d'])-max(a['z'],b['z'])>1e-7
reserves=[p['reserve'] for p in layout['placements']]
roads=layout['roads']
layers={'roof':[],'walls':[],'frame':[]}
checks=[]
def add_layer(m,f,layer):
    if not m.parts:return
    idx=len(g['nodes']);g['nodes'].append({'name':'V2.1.1 '+f['id']+' '+layer,'mesh':m.emit('V2.1.1 '+f['id']+' '+layer),'translation':[ox,0,oz],'extras':{'kind':'civil_layer','layer':layer,'building':f['id']}})
    scene.append(idx);layers[layer].append(idx)
def beam(m,a,b,r=.09):m.tube('frameblue',a,b,r,4)
for f in buildings:
    x,z,w,d,e,r=[f[k] for k in ('x','z','w','d','eave','ridge')]
    footprint=dict(x=x,z=z,w=w,d=d)
    assert not any(intersects(footprint,q) for q in roads),f['id']
    frame=Mesh();roof=Mesh();walls=Mesh()
    # All columns checked against ALL reserve rectangles, not just nominal bodies.
    for c in f['columns']:
        q=dict(x=c['x']-c['w']/2,z=c['z']-c['w']/2,w=c['w'],d=c['w'])
        assert not any(intersects(q,a) for a in reserves+roads),(f['id'],q)
        frame.box('frameblue',c['x'],0,c['z'],c['w'],e,c['w'])
    # longitudinal edge beams and conceptual transverse rafters, above reserve height
    for xx in (x+.10,x+w-.10):
        beam(frame,(xx,e,z+.10),(xx,e,z+d-.10))
    for zz in sorted(set(round(c['z'],5) for c in f['columns'])):
        beam(frame,(x+.10,e,zz),(x+w/2,r,zz))
        beam(frame,(x+w/2,r,zz),(x+w-.10,e,zz))
    beam(frame,(x+w/2,r,z),(x+w/2,r,z+d))
    # Roof slopes as separate surfaces, no eave overhang into road.
    for a,b,c,d0 in [((x,e,z),(x+w/2,r,z),(x+w/2,r,z+d),(x,e,z+d)),((x+w/2,r,z),(x+w,e,z),(x+w,e,z+d),(x+w/2,r,z+d))]:
        roof.quad('roofblue',a,b,c,d0)
        roof.quad('roofblue',tuple([a[0],a[1]+.06,a[2]]),tuple([b[0],b[1]+.06,b[2]]),tuple([c[0],c[1]+.06,c[2]]),tuple([d0[0],d0[1]+.06,d0[2]]))
    for i in range(1,int(d/.75)):
        zz=z+i*.75
        roof.tube('seam',(x,e+.06,zz),(x+w/2,r+.06,zz),.018,4)
        roof.tube('seam',(x+w/2,r+.06,zz),(x+w,e+.06,zz),.018,4)
    if f['closed']:
        # Wall panels placed inside perimeter with 0.08 m thickness; openings are real gaps.
        for side in ('west','east','north','south'):
            along_z=side in ('west','east')
            lo,hi=(z,z+d) if along_z else (x,x+w)
            fixed=(x+.04 if side=='west' else x+w-.04) if along_z else (z+.04 if side=='north' else z+d-.04)
            doors=sorted([a for a in f['doors'] if a['side']==side],key=lambda a:a['from'])
            cuts=sorted(set([lo,hi]+[v for a in doors for v in (a['from'],a['to'])]))
            def panel(a,b,y,h,k='cladding'):
                if b-a<=1e-8 or h<=0:return
                if along_z:walls.box(k,fixed,y,(a+b)/2,.08,h,b-a)
                else:walls.box(k,(a+b)/2,y,fixed,b-a,h,.08)
            for a,b in zip(cuts,cuts[1:]):
                door=next((o for o in doors if o['from']<=a+1e-7 and o['to']>=b-1e-7),None)
                if door:
                    panel(a,b,door['h'],e-door['h'])
                    # open door with rolled-up shutter head; no solid obstruction across opening
                    panel(a,b,door['h']-.12,.12,'door')
                else:panel(a,b,0,e)
            for i in range(1,int((hi-lo)/.8)):
                t=lo+i*.8
                if any(a['from']<t<a['to'] for a in doors):continue
                panel(t-.012,t+.012,.15,e-.25,'seam')
        for zz in (z+.04,z+d-.04):
            walls.tri('cladding',(x,e,zz),(x+w/2,r,zz),(x+w,e,zz))
    # Height clearance based on reserve, not just body. Roof covers intended zone subset only.
    covered=[p for p in layout['placements'] if intersects(footprint,p['reserve'])]
    assert all(p['reserve']['height_allowance_m']+.09<=e+1e-7 for p in covered),(f['id'],[(p['id'],p['reserve']['height_allowance_m']) for p in covered])
    # Check wall strips against reservations; actual door openings not used as justification.
    if f['closed']:
        strips=[dict(x=x,z=z,w=.08,d=d),dict(x=x+w-.08,z=z,w=.08,d=d),dict(x=x,z=z,w=w,d=.08),dict(x=x,z=z+d-.08,w=w,d=.08)]
        assert not any(intersects(s,a) for s in strips for a in reserves),f['id']
    add_layer(frame,f,'frame');add_layer(roof,f,'roof');add_layer(walls,f,'walls')
    checks.append({'id':f['id'],'footprint_m2':round(w*d,2),'columns':len(f['columns']),'covered_equipment':[p['id'] for p in covered],'reserve_height_clearance_m':round(e-max([p['reserve']['height_allowance_m'] for p in covered] or [0]),2),'column_reserve_collisions':0,'road_overlap':0})
assert json.dumps(g['nodes'][:len(json.loads(original_nodes))],sort_keys=True)==original_nodes
assert scene[:len(original_roots)]==original_roots
g['asset']['generator']='KKL V2.1.1 building layers'
g['buffers'][0]['byteLength']=len(buf)
g['extras']={**g.get('extras',{}),'civil_layers':layers}
def write_glb(path,doc):
    payload=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
    out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
    path.write_bytes(gzip.compress(out,mtime=0))
    assert gzip.decompress(path.read_bytes())==out
write_glb(root/'model.glb.gz',g)
(root/'qa.json').write_text(json.dumps({'version':'2.1.1','equipment_unchanged':98,'original_scene_roots_unchanged':True,'buildings':checks,'layer_nodes':layers,'column_collisions':0,'road_overlap':0,'limitations':['Concept columns/rafters only; structural span, wind, fire, vehicle swept paths and odor containment not certified.','Doors are openings, not verified truck access.','D control and switchgear split into two shells to avoid equipment reserve conflicts.']},ensure_ascii=False,indent=2))
(root/'ports.json').write_bytes((base/'ports.json').read_bytes())
print('V2.1.1 verified',checks,layers)
