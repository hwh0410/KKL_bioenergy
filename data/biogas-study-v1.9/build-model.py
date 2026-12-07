#!/usr/bin/env python3
"""V1.9 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v1.8'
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
    materials[key]=len(g['materials']);g['materials'].append({'name':'V1.9 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
def ladder(m,x,z,top):
    for a in (-.24,.24):m.tube('yellow',(x+a,.25,z),(x+a,top,z),.035)
    y=.35
    while y<top-.1:m.tube('yellow',(x-.24,y,z),(x+.24,y,z),.025);y+=.32
def tank(w,d,h,standby=False,liquid=False):
    m=Mesh();r=w/2; roof=h-.65; wall=roof-.45
    m.rings('concrete',[(0,r),(.24,r)])
    m.rings('steel',[(.24,r-.06),(wall,r-.06)])
    m.rings('roof',[(wall,r-.06),(roof,.65 if not liquid else r-.06)])
    for y in (.32,wall*.25,wall*.5,wall*.75,wall-.03):m.rings('seam',[(y,r-.015),(y+.055,r-.015)])
    for i in range(24):
        a=2*math.pi*i/24;x=(r-.025)*math.cos(a);z=(r-.025)*math.sin(a)
        m.tube('seam',(x,.3,z),(x,wall-.08,z),.018)
    if not liquid:
        m.rings('dark',[(roof,.36),(h,.36)],24)
        for i in range(8):
            a=i*math.pi/4;x=.38*math.cos(a);z=.38*math.sin(a);m.tube('seam',(x,roof+.08,z),(x,h-.08,z),.025)
    else:m.box('dark',0,roof,0,.65,.35,.65)
    # Roof railing, side ladder and flanged nozzle are accessories within reservation.
    rr=r-.3
    for i in range(24):
        a=2*math.pi*i/24;b=2*math.pi*(i+1)/24
        x,z=rr*math.cos(a),rr*math.sin(a);xx,zz=rr*math.cos(b),rr*math.sin(b)
        m.tube('yellow',(x,wall,z),(x,wall+1,z),.033)
        for y in (wall+.5,wall+1):m.tube('yellow',(x,y,z),(xx,y,zz),.035)
    ladder(m,0,r+.28,wall+1)
    m.tube('steel',(0,1.15,-r+.1),(0,1.15,-r-.42),.20,20)
    m.tube('dark',(0,1.15,-r-.40),(0,1.15,-r-.50),.29,24)
    m.box('standby' if standby else 'dark',0,h*.52,r-.01,1.05,.5,.06)
    return m
def dome(w,d,h):
    m=Mesh();r=w/2
    m.rings('concrete',[(0,r),(.28,r)])
    m.rings('rubber',[(.28,r),(.43,r)])
    # Bulged membrane on circular anchoring ring; actual diameter and height retained.
    rings=[]
    for i in range(33):
        a=i*math.pi/2/32;rings.append((.43+(h-.43)*math.sin(a),r*math.cos(a)))
    m.rings('membrane',rings,96)
    for i in range(12):
        a=i*2*math.pi/12
        for (y,rad),(yy,rad2) in zip(rings,rings[1:]):
            m.tube('membrane_seam',((rad+.012)*math.cos(a),y,(rad+.012)*math.sin(a)),((rad2+.012)*math.cos(a),yy,(rad2+.012)*math.sin(a)),.016)
    m.box('dark',r+.5,.12,0,.72,.8,1.1)
    m.tube('steel',(r-.06,.55,0),(r+.16,.55,0),.15)
    return m
def generator(w,d,h):
    m=Mesh();L=w;W=d
    m.box('concrete',0,0,0,L,.18,W)
    m.box('dark',0,.18,0,L-.1,.25,W-.1)
    m.box('white',0,.43,0,L-.14,h-1.25,W-.16)
    m.box('dark',0,h-.82,0,L,.18,W)
    for i in range(int(L/.27)):
        x=-L/2+.16+i*.27
        for z in (-W/2+.035,W/2-.035):m.box('steel',x,.55,z,.065,h-1.6,.045)
    for x in (-L*.30,L*.12):
        m.box('dark',x,.62,W/2-.01,1.15,2.65,.06)
        m.box('white',x,.69,W/2+.03,1.01,2.51,.045)
        m.box('dark',x+.38,1.78,W/2+.07,.07,.18,.08)
    for z in (-W/2+.03,W/2-.03):
        m.box('louver',L*.33,1.05,z,2.2,2.15,.08)
        for i in range(13):m.box('steel',L*.33,1.1+i*.15,z,2.12,.065,.1)
    m.tube('steel',(-L*.18,h-.64,0),(-L*.18,h-.08,0),.16,20)
    m.tube('dark',(-L*.18,h-.08,0),(-L*.18,h,0),.22,20)
    m.box('dark',L*.18,h-.64,0,1.4,.4,.8)
    return m
def silo(w,d,h):
    m=Mesh()
    for x in (-w*.39,w*.39):
        for z in (-d*.39,d*.39):m.box('dark',x,0,z,.22,2.55,.22);m.box('concrete',x,0,z,.55,.2,.55)
    # Rectangular hopper transition to small discharge throat.
    a=[(-w*.13,.8,-d*.16),(w*.13,.8,-d*.16),(w*.13,.8,d*.16),(-w*.13,.8,d*.16)]
    b=[(-w/2,2.55,-d/2),(w/2,2.55,-d/2),(w/2,2.55,d/2),(-w/2,2.55,d/2)]
    for i in range(4):m.quad('steel',a[i],a[(i+1)%4],b[(i+1)%4],b[i])
    m.box('steel',0,2.55,0,w,h-2.8,d);m.box('roof',0,h-.25,0,w,.25,d)
    for i in range(1,8):
        x=-w/2+i*w/8
        for z in (-d/2+.015,d/2-.015):m.box('seam',x,2.6,z,.055,h-2.9,.035)
    m.box('dark',0,.43,0,w*.27,.42,d*.32)
    ladder(m,w*.28,d/2+.23,h-.3)
    return m
# Reuse mesh templates by family and size. For rotated boxes, keep the equipment's long-axis orientation.
tags={'B01':19,'C01':2,'D01':4,'A01':3,'F01':2}
placements={p['id']:p for p in layout['placements']}
cache={};checks=[];count=collections.Counter();body_nodes=[n for n in g['nodes'] if n.get('extras',{}).get('kind')=='body']
assert len(body_nodes)==98
for node in body_nodes:
    ident=node['extras']['id'];p=placements[ident];tag=p['tag']
    if tag not in tags:continue
    b=p['body'];r=p['reserve'];rot=p.get('rotation_deg',0)==90 and tag in ('A01','D01')
    w,d,h=b['w'],b['d'],b['h'];L,W=(d,w) if rot else (w,d)
    key=(tag,L,W,h,p.get('operation')=='備用')
    if key not in cache:
        m=tank(L,W,h,key[-1],tag=='F01') if tag in ('B01','F01') else dome(L,W,h) if tag=='C01' else generator(L,W,h) if tag=='D01' else silo(L,W,h)
        cache[key]=(m.emit('V1.9 '+tag+(' standby' if key[-1] else '')),m.bounds())
    mesh,bb=cache[key]
    old_translation=node['translation'][:];old_scale=node['scale'][:]
    assert all(abs(a-b)<1e-5 for a,b in zip(old_scale,[w,h,d]))
    # All geometry authored in real metres relative to body centre and base.
    node['mesh']=mesh;node['scale']=[1,1,1];node['translation']=[old_translation[0],old_translation[1]-h/2,old_translation[2]]
    if rot:node['rotation']=[0,math.sqrt(.5),0,math.sqrt(.5)]
    # World-aligned footprint after quarter turn (x'=z,z'=-x).
    xx,yy,zz=bb
    if rot:xx,zz=zz,[-xx[1],-xx[0]]
    cx=b['x']+w/2;cz=b['z']+d/2
    assert cx+xx[0]>=r['x']-1e-5 and cx+xx[1]<=r['x']+r['w']+1e-5,ident
    assert cz+zz[0]>=r['z']-1e-5 and cz+zz[1]<=r['z']+r['d']+1e-5,ident
    assert yy[0]>=-1e-5 and yy[1]<=r['height_allowance_m']+1e-5,ident
    node['name']=node['name'].replace('V1.8','V1.9')
    node['extras']['appearance']='V1.9 concept equipment detail; nominal body schedule unchanged'
    count[tag]+=1
    checks.append({'id':ident,'nominal_LWH_m':[w,d,h],'detailed_envelope_LWH_m':[round(xx[1]-xx[0],4),round(zz[1]-zz[0],4),round(yy[1]-yy[0],4)],'reserve_fit':True})
assert dict(count)==tags,(count,tags)
g['asset']['generator']='KKL V1.9 parametric appearance upgrade'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
assert gzip.decompress((root/'model.glb.gz').read_bytes())==out
qa={'version':'1.9','detailed_counts':dict(count),'total_devices':98,'detailed_devices':30,'remaining_simple_devices':68,'shared_mesh_templates':len(cache),'reserve_overflow':0,'details':checks,'limitations':['Concept appearance only; no supplier GA verification.','Nominal body dimensions unchanged; ladders, rails and flanges included in detailed envelope.','No piping or structural/fire verification.']}
(root/'qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
print('V1.9 verified',dict(count),'templates',len(cache),'GLB bytes',len(out))
