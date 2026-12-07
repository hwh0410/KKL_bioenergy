#!/usr/bin/env python3
"""V2.3.4c appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.4b'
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
 'gaspipe':('#D8AA32',.35,.54),'feedpipe':('#A68A52',.25,.56),'digestpipe':('#9A6745',.25,.56),'liquidpipe':('#4A89BB',.3,.55),'recyclepipe':('#367B9B',.3,.55),'hotpipe':('#C76550',.3,.55),'returnpipe':('#BD967F',.3,.55),'coolpipe':('#63B8BF',.3,.55),'coolreturn':('#478F9A',.3,.55),'qa_high':('#C65343',.05,.65),'qa_medium':('#D69C45',.05,.65),'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.4c '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Selectively replace low-level straight thermal and liquid spans, preserving terminal
# geometry, all equipment ports, and all other network connectivity.
baseline=json.loads((base/'issues.json').read_text())['issues']
ports=json.loads((base/'ports.json').read_text())['ports'];by={p['port_id']:p for p in ports}
by.update({p['port_id']:p for p in prior.get('odor_collection_interfaces',[])})
segments=copy.deepcopy(segments);old_segments=copy.deepcopy(segments)
def mat_for(net):
    if net.startswith('chp_coolant_supply'):return 'coolpipe'
    if net.startswith('chp_coolant_return'):return 'coolreturn'
    if net in ('process_heat_supply','heat_recovery_to_buffer'):return 'hotpipe'
    if net=='process_heat_return':return 'returnpipe'
    if net in ('filtrate_collection','liquid_pump_suction'):return 'liquidpipe'
    if net in ('recycle_transfer','dilution_distribution'):return 'recyclepipe'
    return None
def at(a,b,t):return [a[j]+(b[j]-a[j])*t for j in range(3)]
def bb(a,b,r):return [min(a[j],b[j])-r for j in range(3)],[max(a[j],b[j])+r for j in range(3)]
def intersects(l,h,ll,hh,pad=0):return all(l[j]<hh[j]+pad and h[j]>ll[j]-pad for j in range(3))
def slab(a,b,l,h):
    u,v=0.,1.
    for j in range(3):
        d=b[j]-a[j]
        if abs(d)<1e-10:
            if not l[j]<=a[j]<=h[j]:return None
        else:
            x,y=sorted(((l[j]-a[j])/d,(h[j]-a[j])/d));u=max(u,x);v=min(v,y)
            if u>v:return None
    return u,v
def dist_to(p,a,b):
    v=[b[j]-a[j] for j in range(3)];d=sum(x*x for x in v)
    if d<1e-12:return math.dist(p,a),0
    t=max(0,min(1,sum((p[j]-a[j])*v[j] for j in range(3))/d))
    return math.dist(p,at(a,b,t)),t
def reserve_score(seq,r,own):
    # Continuous overlap length, not merely flag count. Same thresholds as independent audit.
    n=0;length=0.
    for a,b in zip(seq,seq[1:]):
        for e in layout['placements']:
            if e['id']==own:continue
            q=e['reserve'];t=slab(a,b,[q['x']-r,0,q['z']-r],[q['x']+q['w']+r,2.2+r,q['z']+q['d']+r])
            if t:
                v=math.dist(a,b)*(t[1]-t[0]);length+=v;n+=int(v>.25)
    return n,length
def building_signature(p):
    return tuple(f['id'] for f in buildings if contains(f,p[0],p[2]))
def valid_zone(seq,r,sig):
    for a,b in zip(seq,seq[1:]):
        # No newly routed section on/over a road, nor new wall crossings. Reject edge-hugging
        # candidates using continuous footprint intersection, not sample-only checks.
        for q in roads:
            if slab(a,b,[q['x']-r,-100,q['z']-r],[q['x']+q['w']+r,100,q['z']+q['d']+r]):return False
        for f in buildings:
            box=([f['x']-r,-100,f['z']-r],[f['x']+f['w']+r,100,f['z']+f['d']+r])
            if f['id'] in sig:
                if any(not(f['x']+r<p[0]<f['x']+f['w']-r and f['z']+r<p[2]<f['z']+f['d']-r and p[1]+r<f['eave']-.3) for p in (a,b)):return False
            elif slab(a,b,*box):return False
    return True
# Original obstacles include equipment, columns, support posts and collector pots.
static=[o for o in obstacles if not o[0].startswith('pipe:')]
for i,h in enumerate(prior.get('rack_candidates',[])):
    ax=h['axis'];t=h['station'];c=h['side_center'];w=h['span_m']/2;y=h['height_m']
    for side in (c-w,c+w):
        x,z=(t,side) if ax==0 else (side,t)
        static.append(('rackpost:'+str(i),[x-.09,0,z-.09],[x+.09,y,z+.09]))
    l,h1=([t-.08,y-.08,c-w],[t+.08,y,c+w]) if ax==0 else ([c-w,y-.08,t-.08],[c+w,y,t+.08])
    static.append(('rackbeam:'+str(i),l,h1))
protected=[]
for h in prior.get('fittings',[])+prior.get('mechanical_detail_candidates',[])+prior.get('supports',[]):
    if 'point' in h:protected.append((h.get('network'),h['point'],h.get('host_segment')))
for i,h in enumerate(prior.get('mechanical_detail_candidates',[])):
    p=h['point'];rr=.35
    if h['kind']=='isolation_valve_envelope':
        r=segments[h['host_segment']]['diameter_m']/2;rr=max(.13,r*1.5)+r*1.55
        static.append(('valve:'+str(i),[p[0]-rr,p[1]-r*1.55,p[2]-rr],[p[0]+rr,p[1]+max(.28,r*3)+.12,p[2]+rr]))
    elif h['kind'] in ('bend_sleeve','tee_sleeve'):
        static.append(('sleeve:'+str(i),[v-rr for v in p],[v+rr for v in p]))
# Keep exact terminal leads; only altered middle span checked against every other existing pipe.
def safe_middle(seq,i,r,net,a,b):
    for u,v in zip(seq,seq[1:]):
        lo,hi=bb(u,v,r)
        for k,l,h in static:
            if intersects(lo,hi,l,h,.025):return False
        for j,q in enumerate(segments):
            if j==i:continue
            l,h=bb(q['a'],q['b'],q['diameter_m']/2)
            if intersects(lo,hi,l,h,.025):return False
    return True
flags=collections.Counter(q['segment'] for q in baseline if q['kind']=='maintenance_reserve_encroachment')
changes=[];trials=[];changed_layers=set();new_support_requirements=[]
for i,_ in flags.most_common():
    q=segments[i];a,b=q['a'],q['b'];L=math.dist(a,b);r=q['diameter_m']/2;net=q['network'];mat=mat_for(net)
    rec=dict(segment=i,network=net,status='not changed')
    trials.append(rec)
    if not mat or q.get('road_reservation') or L<3.0 or abs(a[1]-b[1])>1e-6:
        rec['reason']='excluded gravity/gas/solid/road/short or nonhorizontal segment';continue
    axis=0 if abs(a[0]-b[0])>abs(a[2]-b[2]) else 2;other=2 if axis==0 else 0
    if abs(a[other]-b[other])>1e-6:rec['reason']='nonorthogonal';continue
    # Any interior junction, supported span, or valve is protected. Preserve same-network topology.
    junction=False
    for j,otherq in enumerate(segments):
        if j==i or otherq['network']!=net:continue
        for p in (otherq['a'],otherq['b']):
            d,t=dist_to(p,a,b)
            if d<1e-4 and 1e-5<t<1-1e-5:junction=True
        # Also protect intersecting interior segments conservatively.
        l,h=bb(otherq['a'],otherq['b'],otherq['diameter_m']/2)
        m,n=bb(at(a,b,.5/L),at(a,b,1-.5/L),r)
        if intersects(l,h,m,n,.01):junction=True
    if junction or any((host==i or (nn==net and (lambda dt:dt[0]<.40 and .45<dt[1]*L<L-.45)(dist_to(p,a,b)))) for nn,p,host in protected):
        rec['reason']='existing junction or hardware protected';continue
    # Preserve any existing rack crossing of this span (including the frame's unverified saddle).
    if any(net in h['networks'] and h['axis']==axis and min(a[axis],b[axis])<h['station']<max(a[axis],b[axis]) and abs(a[other]-h['side_center'])<h['span_m']/2+.1 for h in prior.get('rack_candidates',[])):
        rec['reason']='existing shared rack protected';continue
    sig=building_signature(a)
    if building_signature(b)!=sig or not valid_zone([a,b],r,sig):rec['reason']='road or building boundary protected';continue
    own=by.get(q.get('port_id'),{}).get('equipment_id');before=reserve_score([a,b],r,own)
    best=None
    # Move the interior laterally or lift above the provisional maintenance envelope.
    for lead in (.55,.8,1.15):
        if 2*lead+.8>L:continue
        p=at(a,b,lead/L);z=at(a,b,1-lead/L)
        for dy,offset in [(0,d) for d in (.5,-.5,1,-1,1.5,-1.5,2,-2,2.5,-2.5,3,-3)]+[(max(0,2.2+r+.15-a[1])+d,0) for d in (0,.4,.8)]:
            if abs(dy)+abs(offset)<.1:continue
            c=p.copy();d=z.copy();c[1]+=dy;d[1]+=dy;c[other]+=offset;d[other]+=offset
            middle=[p,c,d,z];seq=[a]+middle+[b]
            if any(not(.2<=v[0]<=139.8 and .2<=v[2]<=99.8 and .25<=v[1]<=5.5) for v in middle):continue
            if not valid_zone(seq,r,sig) or not safe_middle(middle,i,r,net,a,b):continue
            after=reserve_score(seq,r,own);length=sum(math.dist(u,v) for u,v in zip(seq,seq[1:]))
            # Improvement must reduce aggregate intrusion length and count; bound added pipe length.
            if after[0]>=before[0] or after[1]>=before[1]-.5 or length>L+min(6.,L*.6):continue
            score=(after[0],after[1],length)
            if best is None or score<best[0]:best=(score,seq,after,length,dy,offset)
    if not best:rec['reason']='no safe, strictly improving local detour';continue
    _,seq,after,length,dy,offset=best
    repl=[]
    for u,v in zip(seq,seq[1:]):
        if math.dist(u,v)<1e-7:continue
        repl.append(dict(q,a=u,b=v,length_m=math.dist(u,v),road_reservation=False,status='V2.3.4c local concept reroute'))
    # Keep original index for unchanged segment references; additional pieces appended.
    segments[i]=repl[0];segments.extend(repl[1:]);changed_layers.add(mat)
    change=dict(segment=i,network=net,old=[a,b],new=seq,old_length_m=L,new_length_m=length,old_reserve_count=before[0],new_reserve_count=after[0],old_overlap_m=before[1],new_overlap_m=after[1],lift_m=dy,lateral_offset_m=offset)
    changes.append(change);rec.update(status='accepted concept reroute',reason='strictly reduced reserve intrusion with retained terminal leads',change=change)
    new_support_requirements.append(dict(segment=i,network=net,points=seq,status='support and elbow/thermal expansion design pending'))
# Rebuild only altered fluid layer meshes from actual route data. No ghost old pipes.
layers=g['extras']['civil_layers']
for mat in changed_layers:
    remove=set(layers.get(mat,[]));scene[:]=[j for j in scene if j not in remove]
    mesh=Mesh()
    for q in segments:
        if mat_for(q['network'])!=mat:continue
        a,b=q['a'],q['b'];r=q['diameter_m']/2
        if q.get('road_reservation'):
            n=max(1,math.ceil(math.dist(a,b)/.6))
            for i in range(n):mesh.tube(mat,at(a,b,i/n),at(a,b,min(1,(i+.55)/n)),r,12)
        else:mesh.tube(mat,a,b,r,16)
    idx=len(g['nodes']);g['nodes'].append(dict(name='V2.3.4c rerouted '+mat,mesh=mesh.emit('V2.3.4c rerouted '+mat),translation=[ox,0,oz],extras={'kind':'concept_pipe_layer','layer':mat}));scene.append(idx);layers[mat]=[idx]
oldmarkers=set(layers.pop('qaflags',[]));scene[:]=[i for i in scene if i not in oldmarkers]
# No changes to equipment or ports. Preserve all unmodified networks and underground.
prior['segments']=segments
# Independent read-only geometry audit. No engineering acceptance implied.
import html
ports=json.loads((base/'ports.json').read_text())['ports']
by={p['port_id']:p for p in ports};by.update({p['port_id']:p for p in prior.get('odor_collection_interfaces',[])})
issues=[];counts=collections.Counter()
def issue(kind,p,priority,**data):
    counts[kind]+=1;issues.append(dict(id='QA-%04d'%(len(issues)+1),kind=kind,point=list(p),priority=priority,**data))
def midpoint(a,b,t=.5):return [a[j]+(b[j]-a[j])*t for j in range(3)]
def clip(a,b,lo,hi):
    u,v=0.,1.
    for j in range(3):
        d=b[j]-a[j]
        if abs(d)<1e-10:
            if not lo[j]<=a[j]<=hi[j]:return None
        else:
            x,y=sorted(((lo[j]-a[j])/d,(hi[j]-a[j])/d));u=max(u,x);v=min(v,y)
            if u>v:return None
    return u,v
def overlap(lo,hi,l,h):return all(lo[j]<h[j] and hi[j]>l[j] for j in range(3))
def bbox(a,b,r):return [min(a[j],b[j])-r for j in range(3)],[max(a[j],b[j])+r for j in range(3)]
# Exact continuous centreline-vs-expanded-box test. Own first nozzle departure exempt only.
bodyobs=[o for o in obstacles if not o[0].startswith(('pipe:','support:','drain:'))]
for i,q in enumerate(segments):
    a,b=q['a'],q['b'];r=q['diameter_m']/2;port=by.get(q.get('port_id'),{});own=port.get('equipment_id')
    for k,l,h in bodyobs:
        if k==own and math.dist(a,port['site_local_xyz_m'])<1e-5:continue
        t=clip(a,b,[v-r for v in l],[v+r for v in h])
        if t:issue('equipment_or_column_envelope',midpoint(a,b,sum(t)/2),'high',segment=i,network=q['network'],obstacle=k)
    # Road clearance: provisional 4.5m clear height screen, NOT local-code compliance.
    for ri,rd in enumerate(roads):
        t=clip(a,b,[rd['x'],-100,rd['z']],[rd['x']+rd['w'],100,rd['z']+rd['d']])
        if t and t[1]-t[0]>1e-6:
            low=min(midpoint(a,b,t[0])[1],midpoint(a,b,t[1])[1])-r
            if low<4.5:issue('road_clearance_reservation' if q.get('road_reservation') else 'road_clearance_physical_candidate',midpoint(a,b,sum(t)/2),'high',segment=i,network=q['network'],road=ri,bottom_m=round(low,3),screen_height_m=4.5)
    # Closed wall crossing / eave envelope. A doorway is not necessarily approved for routing.
    for f in buildings:
        if not f.get('closed'):continue
        for side,axis,wall in [('west',0,f['x']),('east',0,f['x']+f['w']),('north',2,f['z']),('south',2,f['z']+f['d'])]:
            if abs(b[axis]-a[axis])<1e-9:continue
            t=(wall-a[axis])/(b[axis]-a[axis])
            if not 0<t<1:continue
            p=midpoint(a,b,t);other=2 if axis==0 else 0;start=f['z'] if axis==0 else f['x'];width=f['d'] if axis==0 else f['w']
            if not start-r<=p[other]<=start+width+r or not -r<=p[1]<=f['eave']+r:continue
            door=any(d['side']==side and d['from']<=p[other]-r and p[other]+r<=d['to'] and p[1]+r<=d['h'] for d in f.get('doors',[]))
            issue('doorway_pipe_candidate' if door else 'wall_penetration_pending',p,'high' if door else 'medium',segment=i,network=q['network'],building=f['id'],side=side)
    # Maintenance reserve intersections are deliberately a screening proxy, not proven access blockage.
    for e in layout['placements']:
        if e['id']==own:continue
        rr=e['reserve']
        t=clip(a,b,[rr['x']-r,0,rr['z']-r],[rr['x']+rr['w']+r,2.2+r,rr['z']+rr['d']+r])
        if t and t[1]-t[0]>1e-6 and math.dist(a,b)*(t[1]-t[0])>.25:
            issue('maintenance_reserve_encroachment',midpoint(a,b,sum(t)/2),'medium',segment=i,network=q['network'],equipment=e['id'],overlap_length_m=round(math.dist(a,b)*(t[1]-t[0]),2))
# Independent cross-network envelope check.
boxes=[bbox(q['a'],q['b'],q['diameter_m']/2) for q in segments]
for i,a in enumerate(segments):
    for j in range(i+1,len(segments)):
        b=segments[j]
        if a['network']==b['network'] or not overlap(*boxes[i],*boxes[j]):continue
        p=[(max(boxes[i][0][k],boxes[j][0][k])+min(boxes[i][1][k],boxes[j][1][k]))/2 for k in range(3)]
        issue('cross_network_aabb_candidate',p,'high',segments=[i,j],networks=[a['network'],b['network']])
# Support coverage: distance between projected support stations, with endpoints only as assumed bounds.
# Individual and shared-frame candidates are not structurally verified supports.
supp=[(h['network'],h['point']) for h in prior.get('supports',[])]
supp.extend((h['network'],h['point']) for h in prior.get('mechanical_detail_candidates',[]) if h['kind']=='support_with_cap')
for i,q in enumerate(segments):
    a,b=q['a'],q['b'];v=[b[j]-a[j] for j in range(3)];L=math.dist(a,b)
    if q.get('road_reservation') or L<5 or abs(v[1])>max(.05,.01*L):continue
    stations=[0,L]
    for net,p in supp:
        if net!=q['network']:continue
        t=sum((p[j]-a[j])*v[j] for j in range(3))/(L*L)
        if 0<t<1 and math.dist(p,midpoint(a,b,t))<.25:stations.append(t*L)
    for rack in prior.get('rack_candidates',[]):
        if q['network'] not in rack['networks']:continue
        axis=rack['axis']
        if abs(v[axis])<1e-8:continue
        t=(rack['station']-a[axis])/v[axis]
        if 0<t<1:
            p=midpoint(a,b,t);other=2 if axis==0 else 0
            if abs(p[other]-rack['side_center'])<=rack['span_m']/2:stations.append(t*L)
    st=sorted(set(stations))
    for l,h in zip(st,st[1:]):
        if h-l>5:issue('support_spacing_candidate',midpoint(a,b,(l+h)/(2*L)),'medium',segment=i,network=q['network'],gap_m=round(h-l,2),screen_gap_m=5)
# Review missing endpoints, separately flag topology-dependent ports.
for u in prior.get('unresolved',[]):
    p=by.get(u['port_id'])
    if p:issue('unresolved_port',p['site_local_xyz_m'],'high',**u)
# Distinguish high-priority audit flags from engineering-confirmed defects.
colors={'high':'#C65343','medium':'#D69C45'}
markers=Mesh()
for q in issues:
    p=q['point'];r=.20 if q['priority']=='high' else .13
    markers.rings('qa_medium' if q['priority']=='medium' else 'qa_high',[(p[1]+.12,0),(p[1]+.12,r),(p[1]+.12+r*1.5,0)],8,x=p[0],z=p[2])
# Preserve all previous geometry; a single optional QA marker layer.
if markers.parts:
    i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.4c QA markers',mesh=markers.emit('V2.3.4c QA markers'),translation=[ox,0,oz],extras={'kind':'qa_marker','layer':'qaflags'}));scene.append(i);g['extras']['civil_layers']['qaflags']=[i]
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.4c independent screening'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4);buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg','underground-plan.svg','rack-plan.svg'):(root/n).write_bytes((base/n).read_bytes())
# Actual coordinate-based audit map, with per-marker tooltips.
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -8 148 116">','<rect width="140" height="100" fill="#f1f4ef" stroke="#9ba99e"/>']
for rd in roads:svg.append(f'<rect x="{rd["x"]}" y="{rd["z"]}" width="{rd["w"]}" height="{rd["d"]}" fill="#d3dcde"/>')
for e in layout['placements']:
    q=e['reserve'];svg.append(f'<rect x="{q["x"]}" y="{q["z"]}" width="{q["w"]}" height="{q["d"]}" fill="#e1e6dc" stroke="#bcc8be" stroke-width=".15"/>')
for q in segments:
    a,b=q['a'],q['b'];svg.append(f'<path d="M{a[0]} {a[2]} L{b[0]} {b[2]}" stroke="#a2aaa4" stroke-width=".18" fill="none"/>')
for q in sorted(issues,key=lambda q:q['priority']!='high',reverse=True):
    x,y,z=q['point'];c=colors[q['priority']]
    svg.append(f'<circle cx="{x}" cy="{z}" r="{.65 if q["priority"]=="high" else .35}" fill="{c}" opacity=".82"><title>{html.escape(q["id"]+" "+q["kind"]+" "+str(q.get("network","")))}</title></circle>')
svg.append('<text x="0" y="-3" font-size="3" fill="#354f58">V2.3.4c QA screening / red: high, orange: medium</text></svg>')
(root/'qa-plan.svg').write_text(''.join(svg))
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('issues.json',dict(version='2.3.4c',issues=issues))
save('routes.json',{**prior,'version':'2.3.4c','qa_issue_file':'issues.json','maintenance_reroutes':changes,'maintenance_reroute_support_requirements':new_support_requirements})
before=oldqa['issue_counts'];after=dict(counts)
comparison={k:dict(before=before.get(k,0),after=after.get(k,0),delta=after.get(k,0)-before.get(k,0)) for k in sorted(set(before)|set(after))}
for k in ('equipment_or_column_envelope','cross_network_aabb_candidate','road_clearance_physical_candidate','road_clearance_reservation','wall_penetration_pending','doorway_pipe_candidate','unresolved_port','maintenance_reserve_encroachment'):
    assert after.get(k,0)<=before.get(k,0),(k,comparison)
qa=dict(version='2.3.4c',connected=oldqa['connected'],requested=oldqa['requested'],process_length_m=round(sum(q['length_m'] for q in segments),2),before_length_m=oldqa['process_length_m'],segments_checked=len(segments),issue_counts=after,comparison=comparison,priority_counts=dict(collections.Counter(q['priority'] for q in issues)),candidate_segments=len(trials),rerouted_segments=len(changes),changed_layers=sorted(changed_layers),overlap_length_reduction_m=round(sum(q['old_overlap_m']-q['new_overlap_m'] for q in changes),2),added_length_m=round(sum(q['new_length_m']-q['old_length_m'] for q in changes),2),rejection_reasons=dict(collections.Counter(q['reason'] for q in trials if q['status']!='accepted concept reroute')),limitations=['Only selected liquid and thermal spans eligible; gravity, gas and solids excluded. Original terminal leads, ports and existing hardware protected.','No formal support, expansion, hydraulic, wall/roof or maintenance swept-path design. New detour support needs retained separately; endpoint-based gap metric may undercount unsupported runs.','Audit flags are screening proxies, not confirmed physical defects. No road or equipment relocation.'])
save('qa.json',qa);save('maintenance-repair-report.json',dict(version='2.3.4c',comparison=comparison,changes=changes,trials=trials,new_support_requirements=new_support_requirements));print('V2.3.4c QA',json.dumps(qa,ensure_ascii=False))
