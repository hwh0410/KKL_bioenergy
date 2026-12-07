#!/usr/bin/env python3
"""V2.3.4a appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.4'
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
 'gaspipe':('#D8AA32',.35,.54),'feedpipe':('#A68A52',.25,.56),'digestpipe':('#9A6745',.25,.56),'liquidpipe':('#4A89BB',.3,.55),'recyclepipe':('#367B9B',.3,.55),'hotpipe':('#C76550',.3,.55),'returnpipe':('#BD967F',.3,.55),'coolpipe':('#63B8BF',.3,.55),'coolreturn':('#478F9A',.3,.55),'qa_high':('#C65343',.05,.65),'qa_medium':('#D69C45',.05,.65),'bridge_candidate':('#7E96AC',.1,.55),'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.4a '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# First repair pass, based on the exact prior audit file. Keep the same QA thresholds.
baseline=json.loads((base/'issues.json').read_text())['issues']
assert len(baseline)==sum(oldqa['issue_counts'].values())
repair=[];road_alternatives=[];port_diagnostics=[];new_supports=[];support_mesh=Mesh();bridge_mesh=Mesh()
# Add existing rack and valve envelopes for new support/alternative geometry screening.
for i,q in enumerate(prior.get('rack_candidates',[])):
    axis=q['axis'];t=q['station'];c=q['side_center'];w=q['span_m']/2;y=q['height_m']
    for side in (c-w,c+w):
        x,z=(t,side) if axis==0 else (side,t)
        obstacles.append(('rackpost:'+str(i),[x-.09,0,z-.09],[x+.09,y,z+.09]))
    l,h=([t-.08,y-.08,c-w],[t+.08,y,c+w]) if axis==0 else ([c-w,y-.08,t-.08],[c+w,y,t+.08])
    obstacles.append(('rackbeam:'+str(i),l,h))
for i,q in enumerate(prior.get('mechanical_detail_candidates',[])):
    p=q['point']
    if q['kind']=='isolation_valve_envelope':
        host=segments[q['host_segment']];r=host['diameter_m']/2;half=max(.13,r*1.5)
        obstacles.append(('valve:'+str(i),[p[0]-half-r*1.55,p[1]-r*1.55,p[2]-half-r*1.55],[p[0]+half+r*1.55,p[1]+max(.28,r*3)+.12,p[2]+half+r*1.55]))
    elif q['kind'] in ('bend_sleeve','tee_sleeve'):
        # Conservative bound for unrecorded sleeve dimensions.
        obstacles.append(('sleeve:'+str(i),[p[0]-.35,p[1]-.35,p[2]-.35],[p[0]+.35,p[1]+.35,p[2]+.35]))
def building_at(x,z,pad=.2):return any(contains(f,x,z,pad) for f in buildings)
def free_foot(x,z):
    return .4<x<139.6 and .4<z<99.6 and not road(x,z,.4) and not building_at(x,z) and not any(contains(e['reserve'],x,z,.22) for e in layout['placements'])
def axispoint(a,b,t):return midpoint(a,b,t)
def support_stations(q):
    a,b=q['a'],q['b'];L=math.dist(a,b);v=[b[j]-a[j] for j in range(3)];out=[0,L]
    for h in prior.get('supports',[])+new_supports:
        if h['network']!=q['network']:continue
        p=h['point'];t=sum((p[j]-a[j])*v[j] for j in range(3))/(L*L)
        if 0<t<1 and math.dist(p,midpoint(a,b,t))<.25:out.append(t*L)
    for h in prior.get('rack_candidates',[]):
        axis=h['axis']
        if q['network'] not in h['networks'] or abs(v[axis])<1e-8:continue
        t=(h['station']-a[axis])/v[axis]
        if 0<t<1 and abs(midpoint(a,b,t)[2 if axis==0 else 0]-h['side_center'])<=h['span_m']/2:out.append(t*L)
    return sorted(set(out))
# Try real support geometry at alternative stations rather than simply deleting gap flags.
# No new pedestal within a reserve or road, no attachment to unverified building steel.
for i in sorted(set(q['segment'] for q in baseline if q['kind']=='support_spacing_candidate')):
    q=segments[i];a,b=q['a'],q['b'];L=math.dist(a,b);r=q['diameter_m']/2
    for iteration in range(16):
        st=support_stations(q);gaps=[(h-l,l,h) for l,h in zip(st,st[1:]) if h-l>5.000001]
        if not gaps:break
        changed=False
        for gap,l,h in sorted(gaps,reverse=True):
            center=(l+h)/2
            for delta in (0,.25,-.25,.5,-.5,.75,-.75,1,-1,1.5,-1.5,2,-2):
                t=center+delta
                if not l+.65<t<h-.65:continue
                p=midpoint(a,b,t/L);x,y,z=p;top=y-r
                if not .25<=top<=2.5 or not free_foot(x,z):continue
                # Pad, column and seat checked separately. Host pipe exempt only for seat contact.
                boxes=[([x-.14,0,z-.14],[x+.14,.12,z+.14]),([x-.06,.12,z-.06],[x+.06,top-.025,z+.06]),([x-.115,top-.025,z-.115],[x+.115,top,z+.115])]
                if not all(box_clear(lo,hi,('pipe:'+str(i),) if j==2 else ()) for j,(lo,hi) in enumerate(boxes)):continue
                for j,(lo,hi) in enumerate(boxes):
                    support_mesh.box(('concrete','dark','steel')[j],x,lo[1],z,hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2])
                    obstacles.append(('repair_support:'+str(len(new_supports)),lo,hi))
                new_supports.append(dict(network=q['network'],point=p,host_segment=i,status='concept added support, structural verification pending'))
                changed=True;break
            if changed:break
        if not changed:break
# Actual geometry-derived road alternative study; only a fully covered continuous straight corridor
# may be used as a conceptual raised bypass. Existing road reservations remain flagged.
def line_cover(net,axis,side,y,lo,hi):
    other=2 if axis==0 else 0;intervals=[]
    for q in segments:
        if q['network']!=net:continue
        a,b=q['a'],q['b']
        if max(abs(a[other]-side),abs(b[other]-side),abs(a[1]-y),abs(b[1]-y))>1e-5:continue
        intervals.append(sorted((a[axis],b[axis])))
    cursor=lo
    for l,h in sorted(intervals):
        if h<cursor:continue
        if l>cursor+1e-5:break
        cursor=max(cursor,h)
        if cursor>=hi-1e-5:return True
    return False
for item in baseline:
    if item['kind']!='road_clearance_reservation':continue
    i=item['segment'];q=segments[i];rd=roads[item['road']];a,b=q['a'],q['b'];r=q['diameter_m']/2
    ans=dict(baseline_id=item['id'],segment=i,network=q['network'],road=item['road'],status='pending',reason='no checked continuous perpendicular crossing with clear risers')
    if abs(a[1]-b[1])<1e-6:
        axis=0 if rd['d']>=rd['w'] else 2;other=2 if axis==0 else 0
        if abs(a[other]-b[other])<1e-6 and abs(a[axis]-b[axis])>1e-6:
            low=rd['x'] if axis==0 else rd['z'];high=low+(rd['w'] if axis==0 else rd['d']);side=a[other];y=a[1]
            for offset in (.6,1.,1.5,2.):
                u,v=low-offset,high+offset
                if not line_cover(q['network'],axis,side,y,u,v):continue
                p=list(a);p[axis]=u;z=list(a);z[axis]=v
                if not free_foot(p[0],p[2]) or not free_foot(z[0],z[2]):continue
                raised=4.5+r+.20;c=list(p);d=list(z);c[1]=d[1]=raised
                # Reject routes through any equipment/columns or other networks; same network ignored only
                # for preview since original route retained. Reject closed building footprint throughout.
                seq=[p,c,d,z]
                if any(building_at(midpoint(c,d,t/20)[0],midpoint(c,d,t/20)[2]) for t in range(21)):continue
                ignores=tuple('pipe:'+str(j) for j,k in enumerate(segments) if k['network']==q['network'])
                if not all(box_clear(*bbox(a1,b1,r+.05),ignores) for a1,b1 in zip(seq,seq[1:])):continue
                ans.update(status='geometric alternative only',reason='raised crossing concept; supports and hydraulic/condensate effects pending',points=seq,clearance_m=round(raised-r,2))
                for a1,b1 in zip(seq,seq[1:]):
                    n=max(1,math.ceil(math.dist(a1,b1)/.7))
                    for j in range(n):bridge_mesh.tube('bridge_candidate',midpoint(a1,b1,j/n),midpoint(a1,b1,(j+.5)/n),r*.65,12)
                break
    road_alternatives.append(ans)
# Diagnose unresolved endpoint departures, without moving unverified equipment nozzles.
for u in prior['unresolved']:
    p=by.get(u['port_id'])
    if not p:continue
    a=p['site_local_xyz_m'];n=p.get('world_outward',[0,0,0]);own=p['equipment_id']
    nn=next((v for v in prior['networks'] if v['id']==u['network']),None)
    r=nn['concept_diameter_m']/2 if nn else .075
    hit=[]
    ownbox=next((o for o in obstacles if o[0]==own),None)
    b=[a[j]+n[j]*.6 for j in range(3)]
    if ownbox:
        _,lo,hi=ownbox
        axis=max(range(3),key=lambda j:abs(n[j]))
        if abs(n[axis])>.5:b[axis]=max(b[axis],hi[axis]+r+.15) if n[axis]>0 else min(b[axis],lo[axis]-r-.15)
    for k,l,h in obstacles:
        if k==own:continue
        if k.startswith('pipe:') and segments[int(k.split(':')[1])]['network']==u['network']:continue
        t=clip(a,b,[x-r for x in l],[x+r for x in h])
        if t:hit.append(dict(obstacle=k,point=midpoint(a,b,sum(t)/2)))
    port_diagnostics.append(dict(**u,first_departure=[a,b],blockers=hit,status='PFD confirmation' if nn is None else 'first departure blocked' if hit else 'requires branch routing / higher level study'))
# Add verified concept support candidates to the same support audit data.
prior['supports'].extend(new_supports)
# Remove previous QA marker roots only, so the updated layer does not double display obsolete flags.
oldmarkers=set(g.get('extras',{}).get('civil_layers',{}).get('qaflags',[]))
scene[:]=[i for i in scene if i not in oldmarkers]
g['extras']['civil_layers'].pop('qaflags',None)
for k,m in [('repair_supports',support_mesh),('crossing_options',bridge_mesh)]:
    if m.parts:
        i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.4a '+k,mesh=m.emit('V2.3.4a '+k),translation=[ox,0,oz],extras={'kind':'concept_pipe_layer','layer':k}));scene.append(i);g['extras']['civil_layers'][k]=[i]
# Exact continuous centreline-vs-expanded-box test. Own first nozzle departure exempt only.
bodyobs=[o for o in obstacles if not o[0].startswith(('pipe:','support:','drain:','rackpost:','rackbeam:','valve:','sleeve:','repair_support:'))]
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
    i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.4a QA markers',mesh=markers.emit('V2.3.4a QA markers'),translation=[ox,0,oz],extras={'kind':'qa_marker','layer':'qaflags'}));scene.append(i);g['extras']['civil_layers']['qaflags']=[i]
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.4a independent screening'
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
svg.append('<text x="0" y="-3" font-size="3" fill="#354f58">V2.3.4a QA screening / red: high, orange: medium</text></svg>')
(root/'qa-plan.svg').write_text(''.join(svg))
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('issues.json',dict(version='2.3.4a',issues=issues))
save('routes.json',{**prior,'version':'2.3.4a','qa_issue_file':'issues.json','repair_supports':new_supports,'road_alternatives':road_alternatives,'port_diagnostics':port_diagnostics})
qa=dict(version='2.3.4a',connected=oldqa['connected'],requested=oldqa['requested'],process_length_m=oldqa['process_length_m'],segments_checked=len(segments),issue_counts=dict(counts),priority_counts=dict(collections.Counter(q['priority'] for q in issues)),previous_geometry_unchanged=True,limitations=['Concept screening, not code or structural compliance.','4.5m road clearance, 2.2m maintenance height and 5m support spacing are provisional analysis thresholds.','One segment may trigger multiple flags; counts are not unique physical defects.','No full mesh-to-mesh fitting interference or swept path test; underground foundations and actual buried utilities unverified.','Support intervals use segment endpoints as assumed bounds, not verified supports.','No rerouting or construction approval.'])
before=oldqa['issue_counts'];after=dict(counts)
comparison={k:dict(before=before.get(k,0),after=after.get(k,0),delta=after.get(k,0)-before.get(k,0)) for k in sorted(set(before)|set(after))}
assert all(after.get(k,0)==v for k,v in before.items() if k!='support_spacing_candidate'),comparison
assert after.get('support_spacing_candidate',0)<=before.get('support_spacing_candidate',0),comparison
qa.update(comparison=comparison,new_supports=len(new_supports),road_alternatives_checked=len(road_alternatives),road_alternatives_feasible=sum(q['status']=='geometric alternative only' for q in road_alternatives),unresolved_port_diagnostics=len(port_diagnostics),blocked_first_departures=sum(q['status']=='first departure blocked' for q in port_diagnostics),baseline_total=len(baseline),after_total=len(issues),limitations=qa['limitations']+['Road alternatives are dashed previews only, no physical rerouting or approved clearance; all existing road flags retained.','Nozzle diagnostics identify first-departure obstacle candidates, not certified root causes.','New supports have conservative geometry screening only; prior QA geometry and existing equipment remain unchanged.'])
save('repair-report.json',dict(version='2.3.4a',comparison=comparison,new_supports=new_supports,road_alternatives=road_alternatives,port_diagnostics=port_diagnostics,baseline_issues=baseline))
save('qa.json',qa);print('V2.3.4a QA',json.dumps(qa,ensure_ascii=False))
