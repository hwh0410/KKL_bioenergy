#!/usr/bin/env python3
"""V2.1.5a appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.1.5'
layout=json.loads((base/'layout.json').read_text())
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
 'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.1.5a '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# True spherical segment, not a vertically stretched ellipsoid.
# Preserve nominal maximum membrane diameter 22 m and total height 17 m.
R=11.;H=17.;base_y=.43;cy=H-R
theta0=math.asin((base_y-cy)/R)
m=Mesh()
m.rings('concrete',[(0,R),(.28,R)],96)
anchor=R*math.cos(theta0)
m.rings('rubber',[(.28,anchor+.06),(base_y,anchor+.06)],96)
angles=sorted(set([theta0,0.,math.pi/2]+[theta0+(math.pi/2-theta0)*i/64 for i in range(65)]))
rings=[(cy+R*math.sin(a),R*math.cos(a)) for a in angles]
m.rings('membrane',rings,128)
# Seam details inset very slightly to keep the nominal envelope.
for i in range(12):
    a=i*math.pi/6
    for (y,r),(yy,rr) in zip(rings,rings[1:]):
        r=max(0,r-.018);rr=max(0,rr-.018)
        m.tube('membrane_seam',(r*math.cos(a),y,r*math.sin(a)),(rr*math.cos(a),yy,rr*math.sin(a)),.012)
# Preserve previous blower position and existing conceptual endpoints.
m.box('dark',R+.5,.12,0,.72,.8,1.1)
m.tube('steel',(anchor-.04,.55,0),(R+.16,.55,0),.15,24)
m.tube('steel',(0,.55,-anchor+.04),(0,.55,-R-.20),.15,24)
mesh=m.emit('C01 spherical membrane 22m diameter 17m total height')
pos,norm=m.parts['membrane']
pts=list(zip(pos[::3],pos[1::3],pos[2::3]))
assert max(abs(math.sqrt(x*x+(y-cy)**2+z*z)-R) for x,y,z in pts if abs(y-base_y)>1e-7 and abs(y-H)>1e-7)<1e-7
bb=[[min(pos[i::3]),max(pos[i::3])] for i in range(3)]
assert abs(bb[0][1]-bb[0][0]-22)<1e-7 and abs(bb[2][1]-bb[2][0]-22)<1e-7 and abs(bb[1][1]-H)<1e-7,bb
checks=[]
placements={p['id']:p for p in layout['placements']}
ox,oz=layout['coordinate_system']['origin_world_xz']
for node in g['nodes']:
    e=node.get('extras',{})
    if e.get('kind')!='body' or e.get('id') not in ('C01-1','C01-2'):continue
    p=placements[e['id']];r=p['reserve'];b=p['body'];t=node['translation']
    assert node.get('scale',[1,1,1])==[1,1,1]
    assert abs(t[0]-ox-b['x']-b['w']/2)<1e-5 and abs(t[2]-oz-b['z']-b['d']/2)<1e-5
    bounds=m.bounds()
    assert t[0]+bounds[0][0]>=ox+r['x']-1e-5 and t[0]+bounds[0][1]<=ox+r['x']+r['w']+1e-5
    assert t[2]+bounds[2][0]>=oz+r['z']-1e-5 and t[2]+bounds[2][1]<=oz+r['z']+r['d']+1e-5
    assert bounds[1][1]<=r['height_allowance_m']
    node['mesh']=mesh
    checks.append({'id':e['id'],'center_world_xz':[t[0],t[2]],'membrane_xz_diameter_m':[22,22],'height_m':17,'sphere_radius_m':11,'anchor_diameter_m':2*anchor,'reserve_fit':True})
assert len(checks)==2
g['asset']['generator']='KKL V2.1.5a spherical gas holder correction'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
assert gzip.decompress((root/'model.glb.gz').read_bytes())==out
for name in ('layout.json','ports.json','process-links.json','layout-overview.svg'):(root/name).write_bytes((base/name).read_bytes())
(root/'qa.json').write_text(json.dumps({'version':'2.1.5a','previous_geometry':'circular footprint, vertically elongated ellipsoidal profile','new_geometry':'sphere segment','checks':checks,'unchanged':'equipment positions, reserve dimensions, roads, buildings, process ports','limitations':'Concept membrane profile; actual supplier anchor ring and pressure design unverified.'},ensure_ascii=False,indent=2))
print('V2.1.5a verified',checks)
