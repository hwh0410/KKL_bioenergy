#!/usr/bin/env python3
"""V2.3.1 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.2.3'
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
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.1 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Concept routing: axis-aligned grid at low elevation, with explicit exclusions.
import heapq, itertools, copy
P={p['id']:p for p in layout['placements']}
ports=json.loads((base/'ports.json').read_text())['ports']
assert len(ports)==408
by={p['port_id']:p for p in ports}
ox,oz=layout['coordinate_system']['origin_world_xz']
scene=g['scenes'][g.get('scene',0)]['nodes']
original=copy.deepcopy(g['nodes'])
buildings=json.loads((root.parent/'biogas-study-v2.1.1/buildings.json').read_text())['buildings']
# Conservative rectangular world bounds from actual mesh accessors (not nominal bodies).
obstacles=[]
def rotate(v,q):
    x,y,z,w=q;u=(x,y,z)
    cross=lambda a,b:(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    a=cross(u,v);b=cross(u,a)
    return [v[i]+2*(w*a[i]+b[i]) for i in range(3)]
for n in original:
    e=n.get('extras',{})
    if e.get('kind')!='body':continue
    vv=[]
    for prim in g['meshes'][n['mesh']]['primitives']:
        a=g['accessors'][prim['attributes']['POSITION']]
        for v in itertools.product(*zip(a['min'],a['max'])):
            v=rotate([v[i]*n.get('scale',[1,1,1])[i] for i in range(3)],n.get('rotation',[0,0,0,1]))
            vv.append([v[i]+n['translation'][i]-([ox,0,oz][i]) for i in range(3)])
    obstacles.append((e['id'],[min(v[i] for v in vv) for i in range(3)],[max(v[i] for v in vv) for i in range(3)]))
for f in buildings:
    for i,c in enumerate(f['columns']):
        x,z,w=c['x'],c['z'],c['w']
        obstacles.append((f['id']+':column:'+str(i),[x-w/2,0,z-w/2],[x+w/2,f['eave'],z+w/2]))
# Spatial index of accepted earlier networks; clearance includes a provisional 50 mm allowance.
pipe_obstacles=collections.defaultdict(list)
current_network=None
def register_pipe(seg):
    a,b=seg['a'],seg['b'];r=seg['diameter_m']/2+.05
    lo=[min(a[i],b[i])-r for i in range(3)];hi=[max(a[i],b[i])+r for i in range(3)]
    item=(seg['network'],lo,hi)
    for x in range(math.floor(lo[0]/2),math.floor(hi[0]/2)+1):
        for z in range(math.floor(lo[2]/2),math.floor(hi[2]/2)+1):pipe_obstacles[x,z].append(item)
def nearby(a,b,r):
    for x in range(math.floor((min(a[0],b[0])-r)/2),math.floor((max(a[0],b[0])+r)/2)+1):
        for z in range(math.floor((min(a[2],b[2])-r)/2),math.floor((max(a[2],b[2])+r)/2)+1):
            for o in pipe_obstacles[x,z]:
                if o[0]!=current_network:yield o
def collide(a,b,r,ignore=(),pipes=True):
    # Segment-vs-inflated box; continuous check, not just sampled grid points.
    for ident,lo,hi in itertools.chain(obstacles,nearby(a,b,r) if pipes else ()):
        if ident in ignore:continue
        t0,t1=0.,1.
        for i in range(3):
            d=b[i]-a[i];L=lo[i]-r;H=hi[i]+r
            if abs(d)<1e-10:
                if a[i]<L or a[i]>H:t0=2;break
            else:
                u,v=sorted(((L-a[i])/d,(H-a[i])/d))
                t0=max(t0,u);t1=min(t1,v)
                if t0>t1:break
        if t0<=t1:return ident
    return None
# Route within site; roads kept as penalized crossing reservations, not built pipe bridges.
roads=layout['roads']
def road(x,z):
    return any(q['x']<=x<=q['x']+q['w'] and q['z']<=z<=q['z']+q['d'] for q in roads)
# Each grid cell represents one metre. Build shared tree for each process header.
networks=[];unresolved=[];segments=[];layer_nodes={};used=[]
def ids(tag):return sorted([k for k in P if P[k]['tag']==tag],key=lambda k:int(k.rsplit('-',1)[1]))
def names(tag,name):return [k+':'+name for k in ids(tag)]
def point(k):
    return tuple(by[k]['site_local_xyz_m'])
def clearance(k,y,r):
    p=by[k];a=point(k);n=p['world_outward'];ident=p['equipment_id']
    # Depart along flange normal. If top port, go above equipment then out horizontally before descending.
    own=next((o for o in obstacles if o[0]==ident),None)
    if not own:return []
    _,lo,hi=own
    opts=[]
    if abs(n[1])>.5:
        if n[1]<0:return []
        top=max(a[1]+.4,hi[1]+r+.12)
        # Top endpoint might be inside an approximate bounding box; only its own equipment exempted.
        q=(a[0],top,a[2])
        for axis,sign in ((0,1),(0,-1),(2,1),(2,-1)):
            e=list(q);e[axis]=(hi[axis]+r+.25 if sign>0 else lo[axis]-r-.25);e=tuple(e)
            opts.append([a,q,e,(e[0],y,e[2])])
    else:
        axis=0 if abs(n[0])>.5 else 2;sign=1 if n[axis]>0 else -1
        e=list(a);e[axis]=max(a[axis]+.25,hi[axis]+r+.14) if sign>0 else min(a[axis]-.25,lo[axis]-r-.14)
        e=tuple(e);opts.append([a,e,(e[0],y,e[2])])
    out=[]
    for seq in opts:
        if any(not (0<=q[0]<=140 and 0<=q[2]<=100) for q in seq):continue
        if any(collide(a,b,r,(ident,) if i==0 else ()) for i,(a,b) in enumerate(zip(seq,seq[1:]))):continue
        end=seq[-1]
        for dx,dz in itertools.product(range(-2,3),repeat=2):
            x=round(end[0])+dx;z=round(end[2])+dz
            if not (0<=x<=140 and 0<=z<=100):continue
            mid=(x,y,end[2]);last=(x,y,z)
            if collide(end,mid,r) or collide(mid,last,r):continue
            out.append((abs(x-end[0])+abs(z-end[2]),(x,z),seq+[mid,last]))
    return sorted(out,key=lambda v:v[0])[:8]
def routing_grid(y,r):
    blocked=set()
    for _,lo,hi in obstacles:
        if lo[1]-r<=y<=hi[1]+r:
            for x in range(max(0,math.ceil(lo[0]-r)),min(140,math.floor(hi[0]+r))+1):
                for z in range(max(0,math.ceil(lo[2]-r)),min(100,math.floor(hi[2]+r))+1):blocked.add((x,z))
    return blocked
# Corridor axes occupy gaps between tank rows/columns; crossing gates are preferred, not compulsory.
corridor_x=[31,38,53,68,83,98,113,132]
corridor_z=[27,34,49,64,79,93]
crossing_gates=[(35,26),(35,52),(35,90),(111,31),(132,31)]
def corridor_cost(x,z):
    return .20 if min(min(abs(x-v) for v in corridor_x),min(abs(z-v) for v in corridor_z))<=1 else .65
def road_cost(x,z):
    if not road(x,z):return 0
    return 2+min(12,min(abs(x-a)+abs(z-b) for a,b in crossing_gates)*.65)
def astar(start,targets,blocked,y,r):
    if not targets:return None
    if start in targets:return [start]
    tx=[v[0] for v in targets];tz=[v[1] for v in targets];xmin,xmax=min(tx),max(tx);zmin,zmax=min(tz),max(tz)
    def h(p):return max(xmin-p[0],0,p[0]-xmax)+max(zmin-p[1],0,p[1]-zmax)
    initial=(start,0,0);heap=[(h(start),0,initial)];cost={initial:0};parent={};edge_cache={}
    while heap:
        _,c,state=heapq.heappop(heap)
        if c!=cost[state]:continue
        p,px,pz=state
        if p in targets:
            path=[p]
            while state in parent:state=parent[state];path.append(state[0])
            return path[::-1]
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            q=(p[0]+dx,p[1]+dz)
            if not (0<=q[0]<=140 and 0<=q[1]<=100) or q in blocked:continue
            ek=tuple(sorted((p,q)))
            if ek not in edge_cache:edge_cache[ek]=collide((p[0],y,p[1]),(q[0],y,q[1]),r)
            if edge_cache[ek]:continue
            ns=(q,dx,dz)
            nc=c+1+corridor_cost(*q)+road_cost(*q)+(1.8 if (px,pz)!=(0,0) and (px,pz)!=(dx,dz) else 0)
            if nc<cost.get(ns,1e30):cost[ns]=nc;parent[ns]=state;heapq.heappush(heap,(nc+h(q),nc,ns))
    return None
def unique(seq):
    o=[]
    for v in seq:
        if not o or math.dist(o[-1],v)>1e-7:o.append(v)
    return o
# Merge collinear segments except at road boundaries; maintain branch topology in raw grid.
def compact(seq):
    result=[]
    for p in unique(seq):
        if len(result)>=2:
            a,b=result[-2:];u=[b[i]-a[i] for i in range(3)];v=[p[i]-b[i] for i in range(3)]
            lu,lv=math.sqrt(sum(x*x for x in u)),math.sqrt(sum(x*x for x in v))
            if lu*lv>0 and sum(u[i]*v[i] for i in range(3))>lu*lv*(1-1e-8) and road(a[0],a[2])==road(b[0],b[2])==road(p[0],p[2]):
                result[-1]=p;continue
        result.append(p)
    return result
fittings=[];supports=[];condensate=[];grid_trees={};network_mats={};recovery=[]
def render_route(net,k,seq,r,mat):
    seq=compact(seq)
    if len(seq)<2:return
    for a,b in zip(seq,seq[1:]):
        # Detect road occupation and route crossings; road segments are dashed concept reservations.
        horizontal=abs(a[1]-b[1])<1e-6
        across=horizontal and (road((a[0]+b[0])/2,(a[2]+b[2])/2) or road(a[0],a[2]) or road(b[0],b[2]))
        route=dict(network=net,port_id=k,a=list(a),b=list(b),diameter_m=2*r,length_m=math.dist(a,b),road_reservation=across,status='road crossing concept only' if across else 'concept pipe')
        segments.append(route)
        register_pipe(route)
        m=meshes[mat]
        if across:
            # Dashed low-level route illustrates crossing reservation, not a physical obstruction.
            length=math.dist(a,b);N=max(1,math.ceil(length/.6))
            for i in range(N):
                u=i/N;v=min(1,(i+.55)/N)
                m.tube(mat,tuple(a[j]+(b[j]-a[j])*u for j in range(3)),tuple(a[j]+(b[j]-a[j])*v for j in range(3)),r,12)
        else:m.tube(mat,a,b,r,16)
def network(net,keys,y,r,mat):
    global current_network
    current_network=net
    assert len(keys)==len(set(keys)),net
    assert all(k in by for k in keys),(net,[k for k in keys if k not in by])
    blocked=routing_grid(y,r);tree=set();connected=[];failed=[]
    for k in keys:
        opts=clearance(k,y,r)
        best=None
        for _,start,stub in opts:
            if start in blocked:continue
            path=astar(start,tree,blocked,y,r) if tree else [start]
            if path is None:continue
            score=len(path)+sum(math.dist(a,b) for a,b in zip(stub,stub[1:]))
            if best is None or score<best[0]:best=(score,path,stub)
            # First viable is enough for reproducible bounded runtime.
            break
        if best is None:
            failed.append(k);unresolved.append(dict(network=net,port_id=k,reason='no collision-free conservative endpoint/grid route'));continue
        _,path,stub=best;tree.update(path);connected.append(k)
        seq=unique(stub+[(x,y,z) for x,z in path])
        # Keep route topology before rendering and track fittings for later checks.
        render_route(net,k,seq,r,mat)
        if len(seq)>1:
            fittings.append(dict(kind='flange',network=net,point=list(seq[0]),direction=list(by[k]['world_outward']),radius=r,port_id=k))
        cseq=compact(seq)
        for a,b,c in zip(cseq,cseq[1:],cseq[2:]):
            u=[b[i]-a[i] for i in range(3)];v=[c[i]-b[i] for i in range(3)]
            if abs(sum(u[i]*v[i] for i in range(3)))<1e-6:
                fittings.append(dict(kind='elbow',network=net,point=list(b),radius=r,port_id=k))
        if len(connected)>1 and path:
            fittings.append(dict(kind='tee_candidate',network=net,point=[path[-1][0],y,path[-1][1]],radius=r,port_id=k))
    grid_trees[net]=tree;network_mats[net]=mat
    networks.append(dict(id=net,requested_ports=keys,connected_ports=connected,unresolved_ports=failed,concept_elevation_m=y,concept_diameter_m=r*2,status='concept shared header; no hydraulic/pressure design'))
meshes={k:Mesh() for k in ('gaspipe','feedpipe','digestpipe')}
# Preserve every previous scene node, route, and hardware mesh.
prior=json.loads((base/'routes.json').read_text())
priorqa=json.loads((base/'qa.json').read_text())
segments=copy.deepcopy(prior['segments'])
old_count=len(segments)
networks=copy.deepcopy(prior['networks'])
old_network_count=len(networks)
unresolved=copy.deepcopy(prior['unresolved'])
for q in segments:register_pipe(q)
# Prior hardware represented conservatively as obstacles. No new pipe may pass through existing support posts or drain pots.
for i,h in enumerate(prior.get('supports',[])):
    x,y,z=h['point']
    obstacles.append(('prior_support:'+str(i),[x-.14,0,z-.14],[x+.14,max(0,y-.10),z+.14]))
for i,h in enumerate(prior.get('condensate_reservations',[])):
    if 'collector_point' not in h:continue
    x,y,z=h['collector_point'];top=h['point'][1]
    obstacles.append(('prior_condensate:'+str(i),[x-.12,y-.14,z-.12],[x+.12,top,z+.12]))
for i,h in enumerate(prior.get('shared_racks',[])):
    a,b=h['a'],h['b'];obstacles.append(('prior_crossbar:'+str(i),[min(a[j],b[j])-.06 for j in range(3)],[max(a[j],b[j])+.06 for j in range(3)]))
def alt_clearance(k,y,r):
    p=by[k];a=point(k);n=p['world_outward'];ident=p['equipment_id']
    _,lo,hi=next(o for o in obstacles if o[0]==ident)
    out=[]
    candidates=[]
    if abs(n[1])>.5:
        if n[1]<0:return []
        for top in (max(a[1]+.4,hi[1]+r+.12),max(a[1]+.8,hi[1]+r+.6)):
            q=(a[0],top,a[2])
            for axis,sign in ((0,1),(0,-1),(2,1),(2,-1)):
                for extra in (.25,.65,1.2,1.8,2.5,3.5):
                    e=list(q);e[axis]=hi[axis]+r+extra if sign>0 else lo[axis]-r-extra;e=tuple(e)
                    candidates.append([a,q,e,(e[0],y,e[2])])
    else:
        axis=0 if abs(n[0])>.5 else 2;sign=1 if n[axis]>0 else -1
        for extra in (.14,.4,.75,1.15,1.75,2.5,3.5,4.5):
            e=list(a);e[axis]=max(a[axis]+.25,hi[axis]+r+extra) if sign>0 else min(a[axis]-.25,lo[axis]-r-extra);e=tuple(e)
            candidates.append([a,e,(e[0],y,e[2])])
            other=2 if axis==0 else 0
            for d in (-1.5,-.75,.75,1.5):
                f=list(e);f[other]+=d;f=tuple(f)
                candidates.append([a,e,f,(f[0],y,f[2])])
    for seq in candidates:
        if any(not(0<=q[0]<=140 and 0<=q[2]<=100) for q in seq):continue
        if any(collide(u,v,r,(ident,) if i==0 else ()) for i,(u,v) in enumerate(zip(seq,seq[1:]))):continue
        end=seq[-1]
        for dx,dz in itertools.product(range(-1,2),repeat=2):
            x=round(end[0])+dx;z=round(end[2])+dz
            if not(0<=x<=140 and 0<=z<=100):continue
            mid=(x,y,end[2]);last=(x,y,z)
            if collide(end,mid,r) or collide(mid,last,r):continue
            out.append((sum(math.dist(u,v) for u,v in zip(seq,seq[1:]))+math.dist(end,mid)+math.dist(mid,last),(x,z),seq+[mid,last]))
    seen=set();result=[]
    for item in sorted(out,key=lambda v:v[0]):
        if item[1] in seen:continue
        seen.add(item[1]);result.append(item)
    return result[:12]
# Preserve the full prior model and route segments; recover only failed connections.
# Reconstruct tie-in locations on actual existing pipe segments, not fictitious grid trees.
by.update({p['port_id']:p for p in prior.get('odor_collection_interfaces',[])})
meshes={k:Mesh() for k in ('hotpipe','returnpipe','coolpipe','coolreturn','gaspipe','digestpipe')}
def mat_for(net):
    if net.startswith('chp_coolant_supply'):return 'coolpipe'
    if net.startswith('chp_coolant_return'):return 'coolreturn'
    if net=='process_heat_return':return 'returnpipe'
    if net in ('heat_recovery_to_buffer','process_heat_supply'):return 'hotpipe'
    if net=='clean_gas_storage':return 'gaspipe'
    return 'digestpipe'
# Existing compacted straight segments are sampled at integer X/Z stations.
def targets_for(net,y,r):
    out={}
    for q in segments:
        if q['network']!=net or q.get('road_reservation'):continue
        a,b=q['a'],q['b']
        if abs(a[1]-b[1])>1e-7:continue
        axis=0 if abs(a[0]-b[0])>1e-7 else 2
        other=2 if axis==0 else 0
        if abs(a[other]-round(a[other]))>1e-6:continue
        for v in range(math.ceil(min(a[axis],b[axis])),math.floor(max(a[axis],b[axis]))+1):
            p=list(a);p[axis]=v
            t=(round(p[0]),round(p[2]))
            if not collide((t[0],y,t[1]),p,r):out[t]=p
    return out
def extra_escape(k,y,r):
    # Try a short nozzle-normal departure, then shift horizontally or vertically outside the body.
    p=by[k];a=point(k);n=p['world_outward'];eid=p['equipment_id']
    own=next((o for o in obstacles if o[0]==eid),None)
    if not own or abs(n[1])>.5:return []
    _,lo,hi=own;axis=0 if abs(n[0])>.5 else 2;other=2 if axis==0 else 0;sign=1 if n[axis]>0 else -1
    result=[]
    for ext in (.14,.28,.5,.8,1.25,2.,3.):
        e=list(a);e[axis]=max(a[axis]+.12,hi[axis]+r+ext) if sign>0 else min(a[axis]-.12,lo[axis]-r-ext)
        if collide(a,e,r,(eid,)):continue
        for side in (0,.35,-.35,.7,-.7,1.2,-1.2,2.,-2.):
            f=list(e);f[other]+=side
            for mode in (0,1):
                v=list(e);v[1]=y;w=list(f);w[1]=y
                seq=[a,e,f,w] if mode==0 else [a,e,v,w]
                if any(not(0<=q[0]<=140 and 0<=q[2]<=100) for q in seq):continue
                if any(collide(u,v,r,(eid,) if i==0 else ()) for i,(u,v) in enumerate(zip(seq,seq[1:]))):continue
                x,z=round(w[0]),round(w[2]);m=(x,y,w[2]);t=(x,y,z)
                if not(0<=x<=140 and 0<=z<=100) or collide(w,m,r) or collide(m,t,r):continue
                result.append((sum(math.dist(u,v) for u,v in zip(seq,seq[1:])),(x,z),seq+[m,t]))
    return sorted(result,key=lambda v:v[0])[:20]
# Existing port coordinates are retained. No invented secondary loop or nozzle relocation.
before=sum(len(n['connected_ports']) for n in networks)
for nn in networks:
    net=nn['id'];current_network=net;r=nn['concept_diameter_m']/2;y=nn['concept_elevation_m'];mat=mat_for(net)
    for k in list(nn['unresolved_ports']):
        if k not in by:continue
        best=None;attempts=0
        for yy in list(dict.fromkeys([y,max(.35,y-.45),y+.45,max(.35,y-.9),y+.9,y+1.35,y+1.8,4.5,5.5])):
            if yy>5.5:continue
            targets=targets_for(net,yy,r)
            if not targets:continue
            blocked=routing_grid(yy,r)
            targets={t:p for t,p in targets.items() if t not in blocked}
            if not targets:continue
            opts=alt_clearance(k,yy,r)+extra_escape(k,yy,r)
            seen=set()
            for _,start,stub in opts:
                if start in seen or start in blocked:continue
                seen.add(start);attempts+=1
                path=astar(start,set(targets),blocked,yy,r)
                if path is None:continue
                seq=compact(unique(stub+[(x,yy,z) for x,z in path]+[targets[path[-1]]]))
                if any(collide(a,b,r,(by[k]['equipment_id'],) if i==0 else ()) for i,(a,b) in enumerate(zip(seq,seq[1:]))):continue
                best=(yy,seq);break
            if best:break
        if not best:
            recovery.append(dict(network=net,port_id=k,status='unresolved',attempts=attempts));continue
        yy,seq=best
        render_route(net,k,seq,r,mat)
        nn['connected_ports'].append(k);nn['unresolved_ports'].remove(k)
        unresolved[:]=[u for u in unresolved if not(u['network']==net and u['port_id']==k)]
        recovery.append(dict(network=net,port_id=k,status='recovered',elevation_m=yy,length_m=sum(math.dist(a,b) for a,b in zip(seq,seq[1:])),tie_in=seq[-1]))
new_segments=segments[old_count:]
assert segments[:old_count]==prior['segments']
for q in new_segments:
    current_network=q['network'];a,b=q['a'],q['b'];r=q['diameter_m']/2
    ignore=(by[q['port_id']]['equipment_id'],) if math.dist(a,point(q['port_id']))<1e-6 else ()
    assert not collide(a,b,r,ignore),(q,collide(a,b,r,ignore))
def overlap3(a,b):
    rr=(a['diameter_m']+b['diameter_m'])/2
    return all(max(min(a['a'][i],a['b'][i]),min(b['a'][i],b['b'][i]))<=min(max(a['a'][i],a['b'][i]),max(b['a'][i],b['b'][i]))+rr for i in range(3))
crossings=[]
for j in range(old_count,len(segments)):
    for i,a in enumerate(segments[:j]):
        b=segments[j]
        if a['network']!=b['network'] and overlap3(a,b):crossings.append([i,j])
assert not crossings,crossings
for k,m in meshes.items():
    if not m.parts:continue
    idx=len(g['nodes']);g['nodes'].append(dict(name='V2.3.1 recovery '+k,mesh=m.emit('V2.3.1 recovery '+k),translation=[ox,0,oz],extras={'kind':'concept_pipe_layer','layer':k}))
    scene.append(idx);g['extras']['civil_layers'].setdefault(k,[]).append(idx)
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.1 connectivity recovery'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4);buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg'):(root/n).write_bytes((base/n).read_bytes())
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('routes.json',{**prior,'version':'2.3.1','networks':networks,'segments':segments,'unresolved':unresolved,'integration_recovery':recovery})
after=sum(len(n['connected_ports']) for n in networks)
qa=dict(version='2.3.1',before_connected=before,after_connected=after,requested=sum(len(n['requested_ports']) for n in networks),recovered=after-before,added_length_m=round(sum(q['length_m'] for q in new_segments),2),total_process_length_m=round(sum(q['length_m'] for q in segments),2),new_cross_network_candidates=len(crossings),previous_nodes_and_routes_unchanged=True,underground_unchanged=True,recovery=recovery,unresolved=unresolved,thermal_deferred=prior.get('thermal_deferred',[]),limitations=['Concept recovery only, no relocated nozzles or invented secondary loop.','New supports, fittings, wall/roof clearance and maintenance access not certified.','Existing roads are dashed reservations, not physical crossing designs.'])
save('qa.json',qa);print('V2.3.1 QA',json.dumps(qa,ensure_ascii=False))
