#!/usr/bin/env python3
"""V2.3.5 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.4d'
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
 'gaspipe':('#D8AA32',.35,.54),'feedpipe':('#A68A52',.25,.56),'digestpipe':('#9A6745',.25,.56),'liquidpipe':('#4A89BB',.3,.55),'recyclepipe':('#367B9B',.3,.55),'hotpipe':('#C76550',.3,.55),'returnpipe':('#BD967F',.3,.55),'coolpipe':('#63B8BF',.3,.55),'coolreturn':('#478F9A',.3,.55),'qa_high':('#C65343',.05,.65),'qa_medium':('#D69C45',.05,.65),'bridgepreview':('#7195AE',.15,.55),'flowmark':('#F7F6EE',.05,.65),'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.5 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Presentation-only release. Retain all prior geometry and engineering data.
import copy,heapq,shutil
prior=json.loads((base/'routes.json').read_text());qa=json.loads((base/'qa.json').read_text())
ports=json.loads((base/'ports.json').read_text())['ports'];by={p['port_id']:p for p in ports}
ox,oz=layout['coordinate_system']['origin_world_xz'];original=copy.deepcopy(g['nodes'])
scene=g['scenes'][g.get('scene',0)]['nodes'];arrows=Mesh();flow=[]
def key(p):return tuple(round(x,5) for x in p)
def sub(a,b):return [a[j]-b[j] for j in range(3)]
def at(a,b,t):return [a[j]+(b[j]-a[j])*t for j in range(3)]
def dot(a,b):return sum(a[j]*b[j] for j in range(3))
# Direction only for explicit concept point-to-point networks, not the unknown multi-source headers.
pairs=[]
for i in range(1,4):
    pairs.extend([(f'coarse_to_dryer_{i}',f'C02-{i}:gas_out',f'C04-{i}:gas_in'),(f'dryer_to_polisher_{i}',f'C04-{i}:gas_out',f'C03-{i}:gas_in'),(f'polisher_to_booster_{i}',f'C03-{i}:gas_out',f'C05-{i}:gas_in')])
for i in range(1,5):
    pairs.extend([(f'chp_coolant_supply_{i}',f'D01-{i}:coolant_supply',f'D04-{i}:coolant_in'),(f'chp_coolant_return_{i}',f'D04-{i}:coolant_out',f'D01-{i}:coolant_return')])
networks={n['id']:n for n in prior['networks']}
for net,src,dst in pairs:
    n=networks.get(net,{})
    if not all(p in by and p in n.get('connected_ports',[]) for p in (src,dst)):continue
    segs=[q for q in prior['segments'] if q['network']==net]
    points=set(key(p) for q in segs for p in (q['a'],q['b']))
    start,end=key(by[src]['site_local_xyz_m']),key(by[dst]['site_local_xyz_m'])
    points.update((start,end));adj=collections.defaultdict(list)
    for q in segs:
        a,b=q['a'],q['b'];v=sub(b,a);ll=dot(v,v)
        if ll<1e-9:continue
        hits=[]
        for p in points:
            t=dot(sub(p,a),v)/ll
            if -1e-6<=t<=1+1e-6 and math.dist(p,at(a,b,t))<.00005:hits.append((t,p))
        for (_,u),(_,w) in zip(sorted(hits),sorted(hits)[1:]):
            if u==w:continue
            L=math.dist(u,w);adj[u].append((w,L,q));adj[w].append((u,L,q))
    queue=[(0,start)];ds={start:0};prev={}
    while queue:
        d,u=heapq.heappop(queue)
        if d!=ds[u]:continue
        if u==end:break
        for v,L,q in adj[u]:
            if d+L<ds.get(v,1e30):ds[v]=d+L;prev[v]=(u,q);heapq.heappush(queue,(d+L,v))
    if end not in ds:continue
    path=[];u=end
    while u!=start:
        v,q=prev[u];path.append((v,u,q));u=v
    count=0
    for a,b,q in path[::-1]:
        L=math.dist(a,b);r=q['diameter_m']/2
        if q.get('road_reservation') or abs(a[1]-b[1])>.02 or L<1.4:continue
        d=[(b[j]-a[j])/L for j in range(3)];side=[-d[2],0,d[0]]
        for j in range(max(1,math.floor(L/8))):
            p=at(a,b,(j+.5)/max(1,math.floor(L/8)));p[1]+=r+.045
            def v(t,w):return [p[k]+d[k]*t+side[k]*w for k in range(3)]
            size=min(.42,L*.25)
            arrows.tri('flowmark',v(size,0),v(-size*.4,size*.42),v(-size*.4,-size*.42))
            arrows.quad('flowmark',v(-size*.4,-size*.12),v(-size*.4,size*.12),v(-size,size*.12),v(-size,-size*.12))
            count+=1
    flow.append(dict(network=net,source=src,destination=dst,arrows=count,route_length_m=round(ds[end],2),status='concept flow direction from named equipment interfaces; not operating data'))
if arrows.parts:
    i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.5 direction arrows',mesh=arrows.emit('V2.3.5 concept flow arrows'),translation=[ox,0,oz],extras={'kind':'visual_annotation','layer':'flowarrows'}));scene.append(i);g['extras']['civil_layers']['flowarrows']=[i]
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.5 presentation'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4);buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg','rack-plan.svg','qa-plan.svg','issues.json','routes.json','support-bridge-report.json') :shutil.copyfile(base/n,root/n)
schedule={q['tag']:q for q in json.loads((root.parent/'biogas-study-v1.6/equipment-schedule.json').read_text())['standalone']}
equipment=[]
for p in layout['placements']:
    q=p['body'];sch=schedule.get(p['tag'],{})
    position=[ox+q['x']+q['w']/2,q['h']+.65,oz+q['z']+q['d']/2]
    equipment.append(dict(id=p['id'],tag=p['tag'],name=p['name'],zone=p['zone'],position=position,target=[position[0],q['h']/2,position[2]],size_m=[q['w'],q['d'],q['h']],operation=sch.get('operation_note',''),ports=sum(v['equipment_id']==p['id'] for v in ports),major=p['tag'] in ('A01','B01','C01','C02','C03','C04','C05','C07','D01','D04','D05','E01','E02','E03','F01','F03','F04','H01','H02') and p['number']==1))
assert len(equipment)==98 and len(ports)==408
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('visual-data.json',dict(version='2.3.5',equipment=equipment,origin_world_xz=[ox,oz],flow=flow,qa=qa,issues=json.loads((base/'issues.json').read_text())['issues']))
save('qa.json',dict(**{**qa,'version':'2.3.5'},engineering_geometry_unchanged=True,engineering_data_unchanged=True,equipment_labels=len(equipment),direction_networks=len(flow),direction_arrows=sum(q['arrows'] for q in flow),direction_scope='named point-to-point concept networks only; not verified operating flow'))
print('V2.3.5 QA',json.dumps(dict(equipment_labels=len(equipment),direction_networks=len(flow),direction_arrows=sum(q['arrows'] for q in flow),engineering_geometry_unchanged=True),ensure_ascii=False))
