#!/usr/bin/env python3
"""V2.3.2 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.1'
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
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.2 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Find parallel overlapping horizontal spans on two separate pipe systems.
runs=[]
for i,q in enumerate(segments):
    a,b=q['a'],q['b'];d=[abs(b[j]-a[j]) for j in range(3)]
    if q.get('road_reservation') or d[1]>.02 or max(d[0],d[2])<4 or min(d[0],d[2])>.01:continue
    axis=0 if d[0]>d[2] else 2;other=2 if axis==0 else 0
    runs.append(dict(i=i,axis=axis,side=a[other],lo=min(a[axis],b[axis]),hi=max(a[axis],b[axis]),y=(a[1]+b[1])/2,r=q['diameter_m']/2,net=q['network']))
pairs=[]
for i,a in enumerate(runs):
    for b in runs[i+1:]:
        if a['axis']!=b['axis'] or a['net']==b['net']:continue
        sep=abs(a['side']-b['side']);lo=max(a['lo'],b['lo']);hi=min(a['hi'],b['hi'])
        if hi-lo<3 or sep>2.5 or abs(a['y']-b['y'])>1.1 or min(a['y'],b['y'])<.55 or max(a['y'],b['y'])>6.2:continue
        pairs.append((hi-lo,a,b,lo,hi))
pairs.sort(key=lambda p:-p[0])
rack=Mesh();racks=[];candidate_spans=[];used=set()
def xyz(axis,t,side,y):return [t,y,side] if axis==0 else [side,y,t]
def add_box(lo,hi):
    rack.box('dark',(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2,hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2])
for length,a,b,lo,hi in pairs:
    candidate_spans.append(dict(networks=[a['net'],b['net']],axis=a['axis'],start=lo,end=hi,offsets=[a['side'],b['side']],overlap_m=length))
    axis=a['axis'];side0=min(a['side'],b['side'])-.45;side1=max(a['side'],b['side'])+.45
    for t in range(math.ceil(lo+.4),math.floor(hi-.4)+1):
        if any(x['axis']==axis and abs(x['station']-t)<3.5 and abs(x['side_center']-(side0+side1)/2)<2.5 for x in racks):continue
        if len(racks)>=100:break
        # Frame underneath lowest pipe; individual saddles and actual load distribution deferred.
        y=min(a['y']-a['r'],b['y']-b['r'])-.10
        if y<.25:continue
        p=xyz(axis,t,side0,0);q=xyz(axis,t,side1,0)
        samples=[xyz(axis,t,side0+(side1-side0)*j/10,0) for j in range(11)]
        if any(road(v[0],v[2],.25) for v in samples):continue
        if any(contains(f,v[0],v[2],.3) for f in buildings for v in samples if all(k in f for k in ('x','z','w','d'))):continue
        # Reserve footprints are operation zones, not free space for columns.
        if any(contains(e['reserve'],v[0],v[2],.25) for e in layout['placements'] for v in (p,q)):continue
        boxes=[]
        for v in (p,q):
            boxes.append(([v[0]-.09,0,v[2]-.09],[v[0]+.09,y,v[2]+.09]))
        u=xyz(axis,t,side0,y-.08);v=xyz(axis,t,side1,y)
        boxes.append(([min(u[j],v[j])-(.075 if j!=1 else 0) for j in range(3)],[max(u[j],v[j])+(.075 if j!=1 else 0) for j in range(3)]))
        if not all(box_clear(l,h) for l,h in boxes):continue
        for l,h in boxes:add_box(l,h);obstacles.append(('rack:'+str(len(racks)),l,h))
        racks.append(dict(axis=axis,station=t,side_center=(side0+side1)/2,span_m=side1-side0,height_m=y,networks=[a['net'],b['net']],status='concept shared frame; pipe saddles/load design deferred'))
# Group actual road intersections by road and station, using geometric clipping in XZ.
crossings=[]
for ri,rd in enumerate(roads):
    hits=[]
    for i,q in enumerate(segments):
        if not q.get('road_reservation'):continue
        a,b=q['a'],q['b'];u,v=0.,1.
        for j,key,w in ((0,'x','w'),(2,'z','d')):
            delta=b[j]-a[j];l,h=rd[key],rd[key]+rd[w]
            if abs(delta)<1e-9:
                if not l<=a[j]<=h:u=2;break
            else:
                c,d=sorted(((l-a[j])/delta,(h-a[j])/delta));u=max(u,c);v=min(v,d)
        if v-u<=1e-7:continue
        mid=[a[j]+(b[j]-a[j])*(u+v)/2 for j in range(3)]
        station=mid[2] if rd['d']>=rd['w'] else mid[0]
        hits.append(dict(segment=i,network=q['network'],station=station,mid=mid))
    groups=[]
    for hit in sorted(hits,key=lambda h:h['station']):
        if not groups or hit['station']-groups[-1][-1]['station']>3:groups.append([])
        groups[-1].append(hit)
    for group in groups:
        crossings.append(dict(road_index=ri,station_min=min(h['station'] for h in group),station_max=max(h['station'] for h in group),networks=sorted(set(h['network'] for h in group)),segments=[h['segment'] for h in group],status='grouped existing reservations; relocation and crossing construction deferred'))
if rack.parts:
    idx=len(g['nodes']);g['nodes'].append(dict(name='V2.3.2 common rack candidates',mesh=rack.emit('V2.3.2 common rack candidates'),translation=[ox,0,oz],extras={'kind':'concept_pipe_layer','layer':'sharedrack'}));scene.append(idx);g['extras']['civil_layers']['sharedrack']=[idx]
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.2 common rack and crossing grouping'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4);buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg'):(root/n).write_bytes((base/n).read_bytes())
# Plan generated from actual route and rack coordinates.
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -8 148 116">','<rect width="140" height="100" fill="#f1f4ef" stroke="#9ba99e"/>']
for q in roads:svg.append(f'<rect x="{q["x"]}" y="{q["z"]}" width="{q["w"]}" height="{q["d"]}" fill="#d3dcde"/>')
for p in layout['placements']:
    q=p['reserve'];svg.append(f'<rect x="{q["x"]}" y="{q["z"]}" width="{q["w"]}" height="{q["d"]}" fill="#e1e6dc" stroke="#bcc8be" stroke-width=".15"/>')
for q in segments:
    a,b=q['a'],q['b'];color='#c78942' if q.get('road_reservation') else '#9ba9a6'
    svg.append(f'<path d="M{a[0]} {a[2]} L{b[0]} {b[2]}" stroke="{color}" stroke-width=".25" fill="none"/>')
for q in racks:
    a=xyz(q['axis'],q['station'],q['side_center']-q['span_m']/2,0);b=xyz(q['axis'],q['station'],q['side_center']+q['span_m']/2,0)
    svg.append(f'<path d="M{a[0]} {a[2]} L{b[0]} {b[2]}" stroke="#30586a" stroke-width=".8"/>')
for i,c in enumerate(crossings):
    rd=roads[c['road_index']];st=(c['station_min']+c['station_max'])/2
    x,z=(rd['x']+rd['w']/2,st) if rd['d']>=rd['w'] else (st,rd['z']+rd['d']/2)
    svg.append(f'<circle cx="{x}" cy="{z}" r="1.1" fill="none" stroke="#c06b30" stroke-width=".5"/><text x="{x+1.3}" y="{z}" font-size="1.8" fill="#80512a">{i+1}</text>')
svg.append('<text x="0" y="-3" font-size="3" fill="#354f58">V2.3.2 共架候選及道路穿越群組</text></svg>')
(root/'rack-plan.svg').write_text(''.join(svg))
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('routes.json',{**prior,'version':'2.3.2','rack_candidates':racks,'parallel_span_candidates':candidate_spans,'road_crossing_groups':crossings})
qa=dict(version='2.3.2',previous_nodes_and_routes_unchanged=True,connected=oldqa['after_connected'],requested=oldqa['requested'],process_length_m=oldqa['total_process_length_m'],parallel_span_candidates=len(candidate_spans),new_shared_frame_candidates=len(racks),road_reserved_segments=sum(q.get('road_reservation',False) for q in segments),road_crossing_groups=len(crossings),unresolved=prior['unresolved'],limitations=['Existing pipes not relocated; crossing groups are analytical, not physical bridges.','Frames are concept supports with conservative obstacle screening, not structural design; existing supports retained.','Saddles, foundations, wall and maintenance clearance not certified.','No new process connections.'])
save('qa.json',qa);print('V2.3.2 QA',json.dumps(qa,ensure_ascii=False))
