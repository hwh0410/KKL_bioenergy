#!/usr/bin/env python3
"""V2.0.3 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.0.2'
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
 'standby':('#B4934C',.1,.7),'media':('#73604B',0,.98),'ceramic':('#D8C9A9',0,.45)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.0.3 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Electrical endpoints are underground routing references at equipment foundation level.
def electric(m,p,name,x,z,service='electrical_power'):
    m.box('dark',x,0,z,.15,.10,.15)
    p.append(dict(name=name,service=service,local_xyz_m=[x,0,z],local_outward=[0,-1,0],interface_type='bottom_cable_entry',routing='underground_concept'))
def hopper(m,x,z,L,W,y0,y1):
    a=[(x-L*.16,y0,z-W*.18),(x+L*.16,y0,z-W*.18),(x+L*.16,y0,z+W*.18),(x-L*.16,y0,z+W*.18)]
    b=[(x-L/2,y1,z-W/2),(x+L/2,y1,z-W/2),(x+L/2,y1,z+W/2),(x-L/2,y1,z+W/2)]
    for i in range(4):
        m.quad('steel',a[i],a[(i+1)%4],b[(i+1)%4],b[i])
        m.tube('seam',b[i],b[(i+1)%4],.035)
    # open top, visible recessed base
    m.quad('louver',*a)
def vessel(m,p,L,H,tag):
    r=L/2;wall=H-.65
    m.rings('concrete',[(0,r),(.18,r)])
    m.rings('steel',[(.18,r-.04),(wall,r-.04)],64)
    m.rings('roof',[(wall,r-.04),(H-.27,r*.83),(H-.20,.32)],64)
    for y in (.35,wall*.33,wall*.66,wall-.06):
        m.rings('seam',[(y,r-.005),(y+.045,r-.005)],64)
    for i in range(16):
        a=i*math.pi/8;x=(r-.015)*math.cos(a);z=(r-.015)*math.sin(a)
        m.tube('seam',(x,.25,z),(x,wall-.08,z),.012)
    if tag=='A06':
        m.rings('dark',[(H-.25,.25),(H,.25)],32)
    else:m.rings('dark',[(H-.22,.23),(H,.23)],32,x=.45)
    # short roof access ladder and rail; use external reserve, not body enlargement
    for a in (-.20,.20):m.tube('yellow',(a,.20,r+.20),(a,wall+.65,r+.20),.025)
    for i in range(int(wall/.31)):
        y=.28+i*.31;m.tube('yellow',(-.20,y,r+.20),(.20,y,r+.20),.022)
    rr=r-.25
    for i in range(20):
        a=i*math.pi/10;b=(i+1)*math.pi/10
        x,z=rr*math.cos(a),rr*math.sin(a);xx,zz=rr*math.cos(b),rr*math.sin(b)
        m.tube('yellow',(x,wall,z),(x,wall+.65,z),.025)
        m.tube('yellow',(x,wall+.65,z),(xx,wall+.65,zz),.025)
    if tag=='D05':
        flange(m,p,'hot_water_in',(0,H-.95,-r+.04),(0,0,-1),.38,.15,'hot_water')
        flange(m,p,'hot_water_out',(0,.7,-r+.04),(0,0,-1),.38,.15,'hot_water')
        flange(m,p,'return',(r-.04,1.25,0),(1,0,0),.30,.12,'hot_water')
        flange(m,p,'drain',(-r+.04,.45,0),(-1,0,0),.28,.08,'drain')
        flange(m,p,'instrument',(r-.04,H*.55,0),(1,0,0),.22,.05,'instrument')
    else:
        service='sludge' if tag=='A02' else 'wet_feed' if tag=='A06' else 'digestate'
        flange(m,p,'feed_in',(0,wall-.40,-r+.04),(0,0,-1),.35,.25,service)
        flange(m,p,'product_out',(0,.65,-r+.04),(0,0,-1),.38,.25,service)
        flange(m,p,'drain',(-r+.04,.40,0),(-1,0,0),.26,.10,'drain')
        flange(m,p,'instrument',(r-.04,H*.55,0),(1,0,0),.22,.05,'instrument')
        if tag=='A06':
            flange(m,p,'dilution_in',(r-.04,wall-.6,0),(1,0,0),.3,.12,'recycle_liquid')
            electric(m,p,'motor_power',.2,0)
def make(tag,L,W,H):
    m=Mesh();p=[]
    if tag in ('A02','A06','B05','D05'):
        vessel(m,p,L,H,tag)
    elif tag in ('A03','A05'):
        skid(m,L,W)
        for x in (-L*.38,L*.38):
            for z in (-W*.36,W*.36):
                m.box('dark',x,.29,z,.16,H*.55,.16)
        hopper(m,0,0,L-.16,W-.16,H*.30,H-.10)
        m.tube('steel',(-L*.35,H*.27,0),(L*.36,H*.27,0),W*.13,32)
        motor(m,-L*.37,H*.27,0,L*.19,W*.09)
        if tag=='A05':
            for x in (-L*.36,L*.36):m.box('seam',x,.29,0,.20,.14,.25)
            cabinet(m,L*.35,W*.30,.40,.36,H*.68)
        solid_port(m,p,'solids_out',(L*.36,H*.27,0),(1,0,0),.30,W*.26,W*.24,'solid_feed')
        p.append(dict(name='solids_in',service='bulk_solid_feed',local_xyz_m=[0,H-.10,0],local_outward=[0,1,0],concept_opening_m=[L-.16,W-.16],interface_type='open_hopper'))
        electric(m,p,'motor_power',-L*.2,0)
    elif tag=='A04':
        for x in (-L*.40,-L*.13,L*.13,L*.40):
            m.box('concrete',x,0,0,.38,.10,W*.85)
            m.box('dark',x,.10,0,.13,H*.48,.13)
        m.tube('steel',(-L*.40,H*.66,0),(L*.46,H*.66,0),W*.32,40)
        for i in range(5):
            x=-L*.36+i*L*.19;m.tube('seam',(x,H*.66,0),(x+.06,H*.66,0),W*.35,40)
        motor(m,-L*.46,H*.66,0,L*.07,W*.23)
        solid_port(m,p,'solids_in',(-L*.36,H*.66+W*.32,0),(0,1,0),.25,W*.65,W*.6,'solid_feed')
        solid_port(m,p,'solids_out',(L*.38,H*.66-W*.32,0),(0,-1,0),.25,W*.65,W*.6,'solid_feed')
        electric(m,p,'motor_power',-L*.40,0)
    elif tag in ('A07','B06','A08','F02'):
        skid(m,L,W)
        motor(m,-L*.32,H*.47,0,L*.30,W*.29)
        m.box('yellow',-L*.10,H*.25,0,L*.12,H*.42,W*.58)
        if tag in ('A07','B06'):
            m.tube('steel',(-L*.04,H*.47,0),(L*.43,H*.47,0),W*.30,40)
            for x in (L*.02,L*.32,L*.40):
                m.tube('seam',(x,H*.47,0),(x+.05,H*.47,0),W*.34,32)
            if tag=='A07':
                hopper(m,L*.10,0,L*.30,W*.90,H*.72,H+.20)
                p.append(dict(name='solids_in',service='high_solids_feed',local_xyz_m=[L*.10,H+.20,0],local_outward=[0,1,0],concept_opening_m=[L*.30,W*.90],interface_type='open_hopper'))
            else:flange(m,p,'digestate_in',(L*.06,H*.47+W*.30,0),(0,1,0),.25,.22,'digestate')
            flange(m,p,'product_out',(L*.43,H*.47,0),(1,0,0),.34,.22,'high_solids_feed' if tag=='A07' else 'digestate')
        else:
            # Distinct centrifugal vs compact transfer/metering concept.
            if tag=='A08':m.tube('steel',(L*.13,H*.47,-W*.35),(L*.13,H*.47,W*.35),W*.40,48)
            else:m.box('green',L*.16,.32,0,L*.32,H*.54,W*.72)
            flange(m,p,'liquid_in',(L*.32,H*.47,0),(1,0,0),.36,.13,'recycle_liquid' if tag=='A08' else 'digestate_liquid')
            flange(m,p,'liquid_out',(L*.13,H*.72,0),(0,1,0),.25,.13,'recycle_liquid' if tag=='A08' else 'digestate_liquid')
        electric(m,p,'motor_power',-L*.30,0)
    elif tag=='B07':
        skid(m,L,W)
        for x in (-L*.30,L*.30):m.box('dark',x,.29,0,.25,.52,W*.70)
        m.tube('steel',(-L*.40,H*.53,0),(L*.40,H*.53,0),W*.34,48)
        for x in (-L*.38,L*.36):m.tube('seam',(x,H*.53,0),(x+.09,H*.53,0),W*.39,48)
        flange(m,p,'digestate_in',(-L*.40,H*.53,0),(-1,0,0),.42,.25,'digestate')
        flange(m,p,'digestate_out',(L*.40,H*.53,0),(1,0,0),.42,.25,'digestate')
        flange(m,p,'heat_supply',(-L*.25,H*.53+W*.34,0),(0,1,0),.32,.15,'heating_medium')
        flange(m,p,'heat_return',(L*.25,H*.53+W*.34,0),(0,1,0),.32,.15,'heating_medium')
    elif tag=='F03':
        skid(m,L,W);r=W*.37;x=-L*.18
        m.rings('green',[(.29,r*.85),(.5,r),(H-.45,r),(H,.25)],64,x=x)
        for y in (1,2.7,4.5):m.rings('seam',[(y,r+.025),(y+.06,r+.025)],64,x=x)
        m.tube('dark',(L*.28,1.0,-.38),(L*.28,1.0,.38),.55,48)
        motor(m,L*.28,.65,-.58,.7,.22)
        m.box('green',L*.28,.29,.65,.85,.46,.75)
        flange(m,p,'odor_air_in',(L*.28,1,.38),(0,0,1),.48,.55,'odor_air')
        flange(m,p,'treated_air_out',(x,H-.60,r),(0,0,1),.35,.55,'treated_air')
        flange(m,p,'makeup',(x,2.4,-r),(0,0,-1),.30,.12,'process_water')
        flange(m,p,'drain',(x,.65,-r),(0,0,-1),.30,.12,'scrubber_liquid')
        electric(m,p,'fan_pump_power',L*.25,0)
    elif tag=='F04':
        m.box('concrete',0,0,0,L,.25,W)
        for x in (-L/2+.20,0,L/2-.20):m.box('concrete',x,.25,0,.40,H-.25,W)
        for z in (-W/2+.20,W/2-.20):m.box('concrete',0,.25,z,L,H-.25,.40)
        for x in (-L*.25,L*.25):
            m.box('media',x,.25,0,L/2-.65,H-.65,W-.85)
            for i in range(12):
                for j in range(6):
                    xx=x+(i-5.5)*(L/2-.9)/12;zz=(j-2.5)*(W-.9)/6
                    m.box('media',xx,H-.40,zz,.34,.05+((i*7+j*3)%5)*.025,.38)
        m.box('concrete',0,H-.15,0,.65,.15,W)
        flange(m,p,'odor_air_in',(-L/2+.20,.65,0),(-1,0,0),.50,.75,'odor_air')
        flange(m,p,'leachate_drain',(0,.40,-W/2+.20),(0,0,-1),.30,.15,'drain')
    elif tag=='D04':
        skid(m,L,W)
        for x in (-L*.38,L*.38):
            for z in (-W*.36,W*.36):m.box('dark',x,.29,z,.14,H*.46,.14)
        m.box('steel',0,H*.52,0,L-.1,H*.31,W-.12)
        for i in range(23):
            x=-L*.45+i*L*.90/22
            for z in (-W*.48,W*.48):m.box('seam',x,H*.53,z,.055,H*.28,.07)
        for x in (-L*.25,L*.25):
            r=W*.37;m.rings('dark',[(H*.83,r),(H*.92,r)],48,x=x)
            m.rings('seam',[(H*.92,r*.92),(H*.95,r*.92)],48,x=x)
            for i in range(6):
                a=i*math.pi/3;m.tube('steel',(x,H*.95,0),(x+r*.75*math.cos(a),H*.95,r*.75*math.sin(a)),.045)
        flange(m,p,'coolant_in',(-L*.35,H*.66,-W*.48),(0,0,-1),.34,.15,'coolant')
        flange(m,p,'coolant_out',(L*.35,H*.66,-W*.48),(0,0,-1),.34,.15,'coolant')
        electric(m,p,'fan_power',0,0)
    elif tag=='H01':
        skid(m,L,W);m.box('dark',0,.29,0,L*.72,H*.58,W*.65)
        for i in range(10):
            x=-L*.34+i*L*.68/9
            for z in (-W*.39,W*.39):m.box('seam',x,.45,z,.07,H*.45,W*.18)
        for x in (-L*.25,0,L*.25):
            m.rings('ceramic',[(H*.68,.12),(H*.91,.12)],24,x=x,z=-W*.18)
            for i in range(5):
                y=H*.69+i*H*.04;m.rings('ceramic',[(y,.19),(y+.035,.19)],24,x=x,z=-W*.18)
            m.rings('dark',[(H*.91,.075),(H,.075)],24,x=x,z=-W*.18)
        electric(m,p,'lv_cable',-L*.25,0,'electrical_lv')
        electric(m,p,'hv_cable',L*.25,0,'electrical_hv')
        electric(m,p,'earth',0,W*.25,'earthing')
    elif tag in ('H02','H03','G02'):
        skid(m,L,W)
        N=12 if tag=='H02' else 4 if tag=='H03' else 2
        cell=L/N
        for i in range(N):
            x=-L/2+(i+.5)*cell
            m.box('white',x,.29,0,cell-.035,H-.29,W-.07)
            m.box('seam',x,.40,W/2-.015,cell-.13,H-.53,.04)
            m.box('white',x,.45,W/2+.01,cell-.19,H-.65,.045)
            m.box('dark',x,H*.68,W/2+.035,cell*.46,.19,.04)
            m.box('dark',x+cell*.31,H*.42,W/2+.05,.035,.14,.035)
            for j in range(5):m.box('louver',x,.50+j*.055,W/2+.035,cell*.55,.025,.03)
        electric(m,p,'power_in',-L*.30,0,'electrical_power')
        electric(m,p,'power_out',L*.30,0,'electrical_power' if tag!='H03' else 'control_signal')
        electric(m,p,'earth',0,0,'earthing')
        if tag=='H03':electric(m,p,'communications',0,-W*.25,'control_signal')
    elif tag=='G03':
        skid(m,L,W);cabinet(m,-L*.24,0,L*.47,W*.78,H)
        m.box('louver',-L*.24,.55,W*.40,L*.34,.7,.06)
        m.rings('steel',[(.29,.43),(.45,.43),(H*.67,.43),(H*.75,.30)],48,x=L*.28)
        flange(m,p,'compressed_air_out',(L*.28,H*.75,0),(0,1,0),.25,.08,'compressed_air')
        flange(m,p,'wash_water_in',(L*.28,.65,.43),(0,0,1),.25,.10,'wash_water')
        flange(m,p,'wash_water_out',(L*.28,1.1,.43),(0,0,1),.25,.10,'wash_water')
        electric(m,p,'power_in',-L*.24,0)
    return m,p
tags={"A02":1,"A03":2,"A04":4,"A05":2,"A06":3,"A07":3,"A08":2,"B05":2,"B06":3,"B07":2,"F02":2,"F03":3,"F04":1,"D04":4,"D05":2,"H01":2,"H02":1,"H03":1,"G03":1,"G02":1}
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
        m,ports=make(*key);cache[key]=(m.emit('V2.0.3 '+tag),m.bounds(),ports)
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
    node['name']='V2.0.3 equipment | '+ident+' '+p['name'];node['extras']['appearance']='V2.0.3 concept detail'
    count[tag]+=1;checks.append({'id':ident,'nominal_LWH_m':[w,d,h],'detail_LWH_m':[round(xx[1]-xx[0],4),round(zz[1]-zz[0],4),round(yy[1]-yy[0],4)],'reserve_fit':True,'ports':len(ports)})
assert dict(count)==tags,(count,tags)
assert len(checks)==42
assert all(n.get('extras',{}).get('appearance') for n in body_nodes), 'all 98 devices must be detailed'
assert len({p['port_id'] for p in interfaces})==len(interfaces)==151
g['asset']['generator']='KKL V2.0.3 all equipment appearance'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
assert gzip.decompress((root/'model.glb.gz').read_bytes())==out
qa={'version':'2.0.3','new_detail_counts':dict(count),'total_equipment':98,'cumulative_detailed':98,'remaining_simple':0,'reserve_overflow':0,'port_count':len(interfaces),'checks':checks,'limits':['Nominal schedule unchanged; detail envelope measured separately.','Concept flanges, material openings and electrical interfaces are not supplier GA or pipe design.','No connecting pipes, process sizing, flare or explosion safety certification.']}
(root/'qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
previous=json.loads((base/'ports.json').read_text())['ports']
all_ports=previous+interfaces
assert len(previous)==94 and len({p['port_id'] for p in all_ports})==245
(root/'ports.json').write_text(json.dumps({'version':'2.0.3','frame':'GLB X/Y(up)/Z, metres; not georeferenced','new_count':151,'total_count':245,'ports':all_ports},ensure_ascii=False,indent=2))
print('V2.0.3 validated',dict(count),len(interfaces),'ports',len(out),'bytes')
