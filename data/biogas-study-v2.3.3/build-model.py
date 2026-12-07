#!/usr/bin/env python3
"""V2.3.3 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.2'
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
 'gaspipe':('#D8AA32',.35,.54),'feedpipe':('#A68A52',.25,.56),'digestpipe':('#9A6745',.25,.56),'liquidpipe':('#4A89BB',.3,.55),'recyclepipe':('#367B9B',.3,.55),'hotpipe':('#C76550',.3,.55),'returnpipe':('#BD967F',.3,.55),'coolpipe':('#63B8BF',.3,.55),'coolreturn':('#478F9A',.3,.55),'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.3 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Rack integration around existing pipe coordinates, with conservative envelope checks.
import copy,itertools
prior=json.loads((base/'routes.json').read_text());oldqa=json.loads((base/'qa.json').read_text())
segments=prior['segments'];ox,oz=layout['coordinate_system']['origin_world_xz']
original=copy.deepcopy(g['nodes']);scene=g['scenes'][g.get('scene',0)]['nodes']
roads=layout['roads'];buildings=json.loads((root.parent/'biogas-study-v2.1.1/buildings.json').read_text())['buildings']
def contains(q,x,z,pad=0):return q['x']-pad<=x<=q['x']+q['w']+pad and q['z']-pad<=z<=q['z']+q['d']+pad
def road(x,z,pad=0):return any(contains(q,x,z,pad) for q in roads)
def rotate(v,q):
    x,y,z,w=q;u=(x,y,z)
    cross=lambda a,b:(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    a=cross(u,v);b=cross(u,a)
    return [v[i]+2*(w*a[i]+b[i]) for i in range(3)]
obstacles=[]
for n in original:
    e=n.get('extras',{})
    if e.get('kind')!='body':continue
    vv=[]
    for p in g['meshes'][n['mesh']]['primitives']:
        a=g['accessors'][p['attributes']['POSITION']]
        for v in itertools.product(*zip(a['min'],a['max'])):
            v=rotate([v[i]*n.get('scale',[1,1,1])[i] for i in range(3)],n.get('rotation',[0,0,0,1]))
            vv.append([v[i]+n['translation'][i]-[ox,0,oz][i] for i in range(3)])
    obstacles.append((e['id'],[min(v[i] for v in vv) for i in range(3)],[max(v[i] for v in vv) for i in range(3)]))
for f in buildings:
    for i,c in enumerate(f['columns']):
        x,z,w=c['x'],c['z'],c['w'];obstacles.append((f['id']+':column:'+str(i),[x-w/2,0,z-w/2],[x+w/2,f['eave'],z+w/2]))
    # Avoid adding any new rack within building footprint, pending beam/door verification.
for i,q in enumerate(segments):
    r=q['diameter_m']/2
    obstacles.append(('pipe:'+str(i),[min(q['a'][j],q['b'][j])-r for j in range(3)],[max(q['a'][j],q['b'][j])+r for j in range(3)]))
for i,h in enumerate(prior.get('supports',[])):
    x,y,z=h['point'];obstacles.append(('support:'+str(i),[x-.14,0,z-.14],[x+.14,y,z+.14]))
for i,h in enumerate(prior.get('condensate_reservations',[])):
    if 'collector_point' in h:
        x,y,z=h['collector_point'];obstacles.append(('drain:'+str(i),[x-.18,y-.15,z-.18],[x+.18,h['point'][1],z+.18]))
def box_clear(lo,hi,ignore=()):
    return not any(k not in ignore and all(lo[i]<h[i]+.025 and hi[i]>l[i]-.025 for i in range(3)) for k,l,h in obstacles)
# Add conceptual mechanical details, leaving all prior meshes and centreline routes intact.
# Existing square joints remain; collar-based detailing is NOT a true swept-radius elbow replacement.
ports=json.loads((base/'ports.json').read_text())['ports']
by={p['port_id']:p for p in ports}
by.update({p['port_id']:p for p in prior.get('odor_collection_interfaces',[])})
detail=Mesh();supports=Mesh();items=[];rejected=collections.Counter();seen=set()
def add(a,b):return [a[i]+b[i] for i in range(3)]
def sub(a,b):return [a[i]-b[i] for i in range(3)]
def mul(a,t):return [v*t for v in a]
def unit(a):
    d=math.sqrt(sum(v*v for v in a))
    return mul(a,1/d) if d>1e-9 else [0,0,0]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def key(p):return tuple(round(v,5) for v in p)
def envelope(a,b,r):return [min(a[j],b[j])-r for j in range(3)],[max(a[j],b[j])+r for j in range(3)]
def inside_building(p):return any(contains(f,p[0],p[2],.15) for f in buildings if all(k in f for k in ('x','z','w','d')))
def clear(a,b,r,ignore=()):
    lo,hi=envelope(a,b,r)
    return box_clear(lo,hi,ignore)
def mark(kind,p,net,**kw):
    items.append(dict(kind=kind,point=p,network=net,**kw))
def flange(m,p,d,r):
    # Twin raised collars, circumferential visible bolt heads.
    d=unit(d);u=unit(cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]));v=cross(d,u)
    t=max(.025,r*.22)
    for o in (-t,t):
        c=add(p,mul(d,o));m.tube('steel',add(c,mul(d,-t*.42)),add(c,mul(d,t*.42)),r*1.30,24)
    for j in range(6):
        th=j*math.pi/3;c=add(p,add(mul(u,r*1.15*math.cos(th)),mul(v,r*1.15*math.sin(th))))
        m.tube('dark',add(c,mul(d,-t*1.7)),add(c,mul(d,t*1.7)),max(.006,r*.075),6)
# Map true geometric junctions including interior intersections, not just adjacent route list records.
nodes=collections.defaultdict(list)
for i,q in enumerate(segments):
    if q.get('road_reservation') or q['length_m']<.04:continue
    for a,b in ((q['a'],q['b']),(q['b'],q['a'])):nodes[(q['network'],key(a))].append((i,unit(sub(b,a)),q['diameter_m']/2,q['length_m']))
for (net,pt),links in list(nodes.items()):
    p=list(pt)
    for i,q in enumerate(segments):
        if q['network']!=net or q.get('road_reservation'):continue
        a,b=q['a'],q['b'];v=sub(b,a);ll=dot(v,v)
        if ll<1e-8:continue
        t=dot(sub(p,a),v)/ll
        if .00001<t<.99999 and math.dist(p,add(a,mul(v,t)))<.0001:
            d=unit(v);r=q['diameter_m']/2
            links.extend([(i,d,r,(1-t)*math.sqrt(ll)),(i,mul(d,-1),r,t*math.sqrt(ll))])
# Retain a conservative bounding box for already accepted shared frames.
for i,q in enumerate(prior.get('rack_candidates',[])):
    axis=q['axis'];t=q['station'];c=q['side_center'];w=q['span_m']/2;y=q['height_m']
    for side in (c-w,c+w):
        x,z=(t,side) if axis==0 else (side,t)
        obstacles.append(('rackpost:'+str(i),[x-.09,0,z-.09],[x+.09,y,z+.09]))
    a,b=([t-.08,y-.08,c-w],[t+.08,y,c+w]) if axis==0 else ([c-w,y-.08,t-.08],[c+w,y,t+.08])
    obstacles.append(('rackbeam:'+str(i),a,b))
# Junction sleeves at bends and tees, with actual orientation from adjacent centreline directions.
for (net,pt),links in sorted(nodes.items()):
    p=list(pt);dirs=[]
    for v in links:
        if not any(dot(v[1],u[1])>.999 for u in dirs):dirs.append(v)
    if len(dirs)<2 or road(p[0],p[2],.2) or inside_building(p):continue
    if len(dirs)==2 and dot(dirs[0][1],dirs[1][1])<-.99:continue
    if len(dirs)>4:rejected['complex_junction']+=1;continue
    r=min(v[2] for v in dirs);length=max(.04,r*.65)
    if min(v[3] for v in dirs)<length:rejected['short_junction']+=1;continue
    ignore=tuple('pipe:'+str(v[0]) for v in links)
    # Conservative local envelope: only incident pipe segments exempt.
    if not clear(p,p,r*1.18+length,ignore):rejected['junction_clearance']+=1;continue
    for _,d,rr,_ in dirs:detail.tube('steel',p,add(p,mul(d,length)),rr*1.10,20)
    mark('tee_sleeve' if len(dirs)>=3 else 'bend_sleeve',p,net,branch_count=len(dirs))
# Bolted flange and generic isolation valve envelope on eligible straight near-equipment runs.
# Valve type is deliberately not selected; no pressure class or operability implied.
for i,q in enumerate(segments):
    if q.get('road_reservation') or q['length_m']<1.1:continue
    pid=q.get('port_id');port=by.get(pid)
    if not port:continue
    a,b=q['a'],q['b'];d=unit(sub(b,a));r=q['diameter_m']/2
    if abs(d[1])>.1 or r>.19:continue
    ep=port['site_local_xyz_m'];dist=min(math.dist(a,ep),math.dist(b,ep))
    if dist>3:continue
    p=mul(add(a,b),.5)
    token=(q['network'],pid)
    if token in seen or road(p[0],p[2],.3) or inside_building(p):continue
    half=max(.13,r*1.5);u=add(p,mul(d,-half));v=add(p,mul(d,half))
    # Check handwheel envelope against non-host geometry.
    top=add(p,[0,max(.28,r*3),0])
    if not clear(u,v,r*1.55,('pipe:'+str(i),)) or not clear(p,top,max(.12,r*1.05),('pipe:'+str(i),)):
        rejected['valve_clearance']+=1;continue
    detail.tube('dark',u,v,r*1.32,24);flange(detail,u,d,r);flange(detail,v,d,r)
    detail.tube('steel',p,top,max(.018,r*.17),12)
    detail.rings('dark',[(top[1]-.014,max(.10,r*.85)),(top[1]+.014,max(.10,r*.85))],20,x=top[0],z=top[2])
    seen.add(token);mark('isolation_valve_envelope',p,q['network'],port_id=pid,host_segment=i)
    lo,hi=envelope(u,v,r*1.55);obstacles.append(('newvalve:'+str(i),lo,hi))
# New low supports only in free space, no tall pedestal or roadway obstruction.
# Do not place on reserve footprints; existing supports and shared racks are retained.
existing=[h['point'] for h in prior.get('supports',[])]
for i,q in enumerate(segments):
    a,b=q['a'],q['b'];r=q['diameter_m']/2
    if q.get('road_reservation') or q['length_m']<5.5 or abs(a[1]-b[1])>.025 or not .40<a[1]<2.5:continue
    for j in range(1,math.ceil(q['length_m']/5)):
        p=add(a,mul(sub(b,a),j/math.ceil(q['length_m']/5)))
        if any(math.dist(p,h)<2.5 for h in existing) or road(p[0],p[2],.3) or inside_building(p):continue
        if any(contains(e['reserve'],p[0],p[2],.2) for e in layout['placements']):continue
        x,y,z=p;top=y-r-.02
        if top<.15:continue
        lo=[x-.14,0,z-.14];hi=[x+.14,top,z+.14]
        if not box_clear(lo,hi,('pipe:'+str(i),)):rejected['support_clearance']+=1;continue
        supports.box('concrete',x,0,z,.28,.12,.28)
        supports.box('dark',x,.12,z,.12,top-.12,.12)
        supports.box('steel',x,top,z,.23,.02,.23)
        existing.append(p);obstacles.append(('newpost:'+str(len(existing)),lo,hi))
        mark('support_with_cap',p,q['network'],host_segment=i)
for k,m in [('fittingdetail',detail),('supportdetail',supports)]:
    if not m.parts:continue
    i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.3 '+k,mesh=m.emit('V2.3.3 '+k),translation=[ox,0,oz],extras={'kind':'concept_pipe_layer','layer':k}))
    scene.append(i);g['extras']['civil_layers'][k]=[i]
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.3 conceptual fitting details'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4);buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg','rack-plan.svg'):(root/n).write_bytes((base/n).read_bytes())
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('routes.json',{**prior,'version':'2.3.3','mechanical_detail_candidates':items})
qa=dict(version='2.3.3',connected=oldqa['connected'],requested=oldqa['requested'],process_length_m=oldqa['process_length_m'],previous_nodes_and_routes_unchanged=True,detail_counts=dict(collections.Counter(q['kind'] for q in items)),screened_out=dict(rejected),unresolved=prior['unresolved'],limitations=['Concept overlay only; prior square elbows remain, no true swept elbow or replacement of prior hardware.','Generic valve envelopes are not selected valve types, rating, control or operability design.','Bolted collars are decorative geometry; no flange standard claimed.','Obstacle screening uses pipe/equipment/support bounding boxes; not full fitting-to-fitting or access certification.','No changes to process connections or road reservations.'])
save('qa.json',qa);print('V2.3.3 QA',json.dumps(qa,ensure_ascii=False))
