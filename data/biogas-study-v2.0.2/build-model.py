#!/usr/bin/env python3
"""V2.0.2 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.0.1'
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
 'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.0.2 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Each port is the outer flange face centre, with outward normal, in metres.
def flange(m,ports,name,a,n,length,diam,service):
    end=tuple(a[i]+n[i]*length for i in range(3))
    start=tuple(end[i]-n[i]*.07 for i in range(3))
    m.tube('steel',a,end,diam/2,24)
    m.tube('dark',start,end,diam*.72,32)
    # annular flange face, open bore; bolt heads arranged around face
    ref=(0,1,0) if abs(n[1])<.9 else (1,0,0)
    u=(n[1]*ref[2]-n[2]*ref[1],n[2]*ref[0]-n[0]*ref[2],n[0]*ref[1]-n[1]*ref[0])
    mag=math.sqrt(sum(x*x for x in u));u=tuple(x/mag for x in u)
    v=(n[1]*u[2]-n[2]*u[1],n[2]*u[0]-n[0]*u[2],n[0]*u[1]-n[1]*u[0])
    def point(rad,i):return tuple(end[j]+rad*(u[j]*math.cos(i*math.pi/16)+v[j]*math.sin(i*math.pi/16)) for j in range(3))
    for i in range(32):m.quad('steel',point(diam*.5,i),point(diam*.72,i),point(diam*.72,i+1),point(diam*.5,i+1))
    for i in range(0,32,4):
        q=point(diam*.62,i);m.tube('seam',q,tuple(q[j]+n[j]*.025 for j in range(3)),diam*.045,8)
    ports.append(dict(name=name,service=service,local_xyz_m=list(end),local_outward=list(n),concept_bore_m=diam))
def skid(m,L,W):m.box('concrete',0,0,0,L,.14,W);m.box('dark',0,.14,0,L-.08,.15,W-.08)
def motor(m,x,y,z,L,r):
    m.tube('dark',(x-L/2,y,z),(x+L/2,y,z),r,32)
    for i in range(7):
        a=x-L/2+.05+i*(L-.1)/7;m.tube('seam',(a,y,z),(a+.035,y,z),r+.025,32)
    m.box('dark',x,y+r*.75,z,L*.38,r*.5,r*.9)
def cabinet(m,x,z,w,d,h):
    m.box('white',x,.29,z,w,h-.29,d);m.box('dark',x,h-.34,z+d/2,.65*w,.19,.035)
    m.box('dark',x+w*.31,h*.55,z+d/2,.035,.13,.045)
def solid_port(m,p,name,a,n,length,w,d,service):
    # Rectangular chute; interface plane is at its outer end.
    end=tuple(a[i]+n[i]*length for i in range(3))
    mid=tuple((a[i]+end[i])/2 for i in range(3))
    if n[1]:m.box('steel',mid[0],min(a[1],end[1]),mid[2],w,length,d)
    elif n[0]:m.box('steel',mid[0],mid[1]-d/2,mid[2],length,d,w)
    else:m.box('steel',mid[0],mid[1]-d/2,mid[2],w,d,length)
    p.append(dict(name=name,service=service,local_xyz_m=list(end),local_outward=list(n),concept_opening_m=[w,d],interface_type='rectangular_material_chute'))
def make(tag,L,W,H):
    m=Mesh();p=[]
    if tag=='E01':
        skid(m,L,W)
        # Inclined press barrel, support frame, screen housing, gearmotor and filtrate pan.
        m.box('steel',0,.32,0,2.45,.15,1.15)
        for x in (-.85,.85):m.box('dark',x,.47,0,.16,.48 if x<0 else .78,.85)
        m.tube('steel',(-1.05,.95,0),(1.02,1.43,0),.34,40)
        for i in range(8):
            t=i/8;x=-.95+1.85*t;y=.973+.43*t
            m.tube('seam',(x,y,0),(x+.045,y+.010,0),.365,40)
        motor(m,-1.13,.95,0,.54,.25)
        m.box('dark',1.03,1.06,0,.34,.75,.72)
        solid_port(m,p,'feed_in',(-.65,1.29,0),(0,1,0),.44,.58,.55,'wet_digestate')
        solid_port(m,p,'cake_out',(1.03,1.06,0),(0,-1,0),.42,.42,.45,'dewatered_cake')
        flange(m,p,'filtrate_out',(0,.40,.54),(0,0,1),.35,.12,'filtrate')
    elif tag=='E02':
        skid(m,L,W)
        # Horizontal bowl and bearing housings, drive motors and discharge chutes.
        m.tube('steel',(-1.15,.76,0),(1.18,.76,0),.39,48)
        m.tube('seam',(-1.18,.76,0),(-.95,.76,0),.42,40)
        m.tube('seam',(.95,.76,0),(1.22,.76,0),.42,40)
        for x in (-1.12,1.12):m.box('dark',x,.29,0,.24,.43,.85)
        motor(m,-1.62,.70,0,.64,.26);motor(m,1.60,.70,0,.60,.25)
        m.box('dark',-.25,.29,0,1.9,.16,.95)
        flange(m,p,'feed_in',(-.55,1.13,0),(0,1,0),.22,.15,'wet_digestate')
        flange(m,p,'centrate_out',(-.76,.44,.42),(0,0,1),.34,.13,'centrate')
        solid_port(m,p,'cake_out',(.85,.45,-.15),(0,0,-1),.60,.45,.28,'dewatered_cake')
    elif tag=='E03':
        skid(m,L,W)
        m.box('white',0,.29,0,L-.24,3.16,W-.16)
        m.box('dark',0,3.45,0,L-.1,.13,W-.08)
        for i in range(8):
            x=-L/2+1+i*2
            for z in (-W/2+.045,W/2-.045):
                m.box('seam',x,.58,z,1.70,2.50,.07)
                m.box('white',x,.66,z,1.55,2.34,.075)
                m.box('dark',x+.53,1.65,z,.065,.24,.11)
        for x in (-4.8,0,4.8):
            m.rings('dark',[(3.58,.65),(4.10,.65)],40,x=x)
            m.rings('steel',[(4.10,.52),(4.22,.52)],40,x=x)
        m.box('dark',-L/2+.65,.35,0,.7,.8,W-.45)
        solid_port(m,p,'wet_cake_in',(-L/2+.2,2.15,0),(-1,0,0),.42,.85,.65,'dewatered_cake')
        solid_port(m,p,'dry_cake_out',(L/2-.2,.85,0),(1,0,0),.42,.85,.55,'dried_cake')
        flange(m,p,'hot_air_in',(-3,3.58,0),(0,1,0),.65,.60,'hot_air')
        flange(m,p,'exhaust_air_out',(3,3.58,0),(0,1,0),.65,.60,'exhaust_air')
        flange(m,p,'heating_supply',(0,1.15,-W/2+.05),(0,0,-1),.36,.15,'heating_medium')
        flange(m,p,'heating_return',(0,.68,-W/2+.05),(0,0,-1),.36,.15,'heating_medium')
    elif tag=='E04':
        # Enclosed horizontal screw conveyor on individual legs.
        for x in (-3.25,-1.1,1.1,3.25):
            m.box('concrete',x,0,0,.40,.10,.68)
            m.box('dark',x,.10,0,.13,.60,.13)
            m.box('dark',x,.62,0,.25,.09,.65)
        m.tube('steel',(-3.4,.83,0),(3.65,.83,0),.30,40)
        for x in (-3.3,-1.7,0,1.7,3.5):m.tube('seam',(x,.83,0),(x+.06,.83,0),.33,40)
        motor(m,-3.67,.83,0,.55,.23)
        solid_port(m,p,'solids_in',(-2.9,1.13,0),(0,1,0),.26,.46,.48,'solid_material')
        solid_port(m,p,'solids_out',(3.1,.53,0),(0,-1,0),.31,.46,.48,'solid_material')
    elif tag=='E05':
        # Open-front concrete storage bays, no roof until civil-design stage.
        m.box('concrete',0,0,0,L,.20,W)
        for x in (-L/2+.22,0,L/2-.22):m.box('concrete',x,.20,-.1,.44,2.8,W-.2)
        m.box('concrete',0,.20,-W/2+.23,L,2.8,.46)
        for x in (-L*.25,L*.25):
            m.box('yellow',x,.20,W/2-.18,.12,.06,.33)
        for i,x in enumerate((-L*.25,L*.25),1):
            p.append(dict(name='bay_'+str(i)+'_access',service='bulk_solid_vehicle_access',local_xyz_m=[x,.2,W/2],local_outward=[0,0,1],concept_opening_m=[L/2-.66,2.8],interface_type='open_storage_access'))
    return m,p
tags={'E01':3,'E02':3,'E03':2,'E04':3,'E05':1}
placements={p['id']:p for p in layout['placements']};ox,oz=layout['coordinate_system']['origin_world_xz']
cache={};count=collections.Counter();checks=[];interfaces=[]
body_nodes=[n for n in g['nodes'] if n.get('extras',{}).get('kind')=='body']
assert len(body_nodes)==98
for node in body_nodes:
    ident=node['extras']['id'];p=placements[ident];tag=p['tag']
    if tag not in tags:continue
    b=p['body'];r=p['reserve'];rot=p.get('rotation_deg',0)==90
    w,d,h=b['w'],b['d'],b['h'];L,W=(d,w) if rot else (w,d)
    key=(tag,L,W,h)
    if key not in cache:
        m,ports=make(*key);cache[key]=(m.emit('V2.0.2 '+tag),m.bounds(),ports)
    mesh,bb,ports=cache[key];old=node['translation'][:]
    assert all(abs(a-b)<1e-5 for a,b in zip(node['scale'],[w,h,d]))
    node['mesh']=mesh;node['scale']=[1,1,1];node['translation']=[old[0],old[1]-h/2,old[2]]
    if rot:node['rotation']=[0,math.sqrt(.5),0,math.sqrt(.5)]
    def transform(q):return (q[2],q[1],-q[0]) if rot else tuple(q)
    xx,yy,zz=bb
    if rot:xx,zz=zz,[-xx[1],-xx[0]]
    cx=b['x']+w/2;cz=b['z']+d/2
    assert abs(node['translation'][0]-ox-cx)<1e-5 and abs(node['translation'][2]-oz-cz)<1e-5
    assert cx+xx[0]>=r['x']-1e-5 and cx+xx[1]<=r['x']+r['w']+1e-5,(ident,xx,r)
    assert cz+zz[0]>=r['z']-1e-5 and cz+zz[1]<=r['z']+r['d']+1e-5,(ident,zz,r)
    assert yy[0]>=-1e-5 and yy[1]<=r['height_allowance_m']+1e-5,(ident,yy,r)
    for port in ports:
        q=transform(port['local_xyz_m']);normal=transform(port['local_outward'])
        world=[node['translation'][i]+q[i] for i in range(3)]
        assert r['x']<=world[0]-ox<=r['x']+r['w'] and r['z']<=world[2]-oz<=r['z']+r['d']
        interfaces.append({**port,'equipment_id':ident,'port_id':ident+':'+port['name'],'world_xyz_m':world,'world_outward':normal,'site_local_xyz_m':[world[0]-ox,world[1],world[2]-oz],'status':'concept interface; bore and orientation not vendor verified'})
    node['name']='V2.0.2 equipment | '+ident+' '+p['name'];node['extras']['appearance']='V2.0.2 concept detail'
    count[tag]+=1;checks.append({'id':ident,'nominal_LWH_m':[w,d,h],'detail_LWH_m':[round(xx[1]-xx[0],4),round(zz[1]-zz[0],4),round(yy[1]-yy[0],4)],'reserve_fit':True,'ports':len(ports)})
assert dict(count)==tags,(count,tags)
assert len({p['port_id'] for p in interfaces})==len(interfaces)==38
g['asset']['generator']='KKL V2.0.2 solids handling equipment'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
assert gzip.decompress((root/'model.glb.gz').read_bytes())==out
qa={'version':'2.0.2','new_detail_counts':dict(count),'total_equipment':98,'cumulative_detailed':56,'remaining_simple':42,'reserve_overflow':0,'port_count':len(interfaces),'checks':checks,'limits':['Nominal schedule unchanged; detail envelope measured separately.','Concept flanges, rectangular chutes and open access interfaces are not supplier GA or pipe design.','No connecting pipes, process sizing, flare or explosion safety certification.']}
(root/'qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
previous=json.loads((base/'ports.json').read_text())['ports']
all_ports=previous+interfaces
assert len(previous)==56 and len({p['port_id'] for p in all_ports})==94
(root/'ports.json').write_text(json.dumps({'version':'2.0.2','frame':'GLB X/Y(up)/Z, metres; not georeferenced','new_count':38,'total_count':94,'ports':all_ports},ensure_ascii=False,indent=2))
print('V2.0.2 validated',dict(count),len(interfaces),'ports',len(out),'bytes')
