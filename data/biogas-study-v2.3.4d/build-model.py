#!/usr/bin/env python3
"""V2.3.4d appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.3.4c'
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
 'gaspipe':('#D8AA32',.35,.54),'feedpipe':('#A68A52',.25,.56),'digestpipe':('#9A6745',.25,.56),'liquidpipe':('#4A89BB',.3,.55),'recyclepipe':('#367B9B',.3,.55),'hotpipe':('#C76550',.3,.55),'returnpipe':('#BD967F',.3,.55),'coolpipe':('#63B8BF',.3,.55),'coolreturn':('#478F9A',.3,.55),'qa_high':('#C65343',.05,.65),'qa_medium':('#D69C45',.05,.65),'bridgepreview':('#7195AE',.15,.55),'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.3.4d '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Actual support geometry candidates and separate portal-frame previews.
# No road reservation can be closed by placing an unconnected bridge frame.
baseline=json.loads((base/'issues.json').read_text())['issues']
assert len(baseline)==sum(oldqa['issue_counts'].values())
new_supports=[];support_trials=[];bridge_options=[];supportmesh=Mesh();bridgemesh=Mesh()
def pt(a,b,t):return [a[j]+(b[j]-a[j])*t for j in range(3)]
def bb(a,b,r):return [min(a[j],b[j])-r for j in range(3)],[max(a[j],b[j])+r for j in range(3)]
def intersects(a,b,l,h,pad=0):return all(a[j]<h[j]+pad and b[j]>l[j]-pad for j in range(3))
def foot_ok(x,z,pad=.35):
    return pad<x<140-pad and pad<z<100-pad and not road(x,z,pad) and not any(contains(f,x,z,pad) for f in buildings) and not any(contains(e['reserve'],x,z,pad) for e in layout['placements'])
def building_box_clear(l,h):
    return not any(l[0]<f['x']+f['w']+.1 and h[0]>f['x']-.1 and l[2]<f['z']+f['d']+.1 and h[2]>f['z']-.1 and l[1]<f['ridge']+.1 for f in buildings)
def reserve_box_clear(l,h):
    # Avoid a new obstruction below maintenance envelope. Elevated arms only.
    if l[1]>=2.2:return True
    return not any(l[0]<q['x']+q['w']+.05 and h[0]>q['x']-.05 and l[2]<q['z']+q['d']+.05 and h[2]>q['z']-.05 for q in (e['reserve'] for e in layout['placements']))
def road_box_clear(l,h):
    if l[1]>=4.5:return True
    return not any(l[0]<q['x']+q['w']+.05 and h[0]>q['x']-.05 and l[2]<q['z']+q['d']+.05 and h[2]>q['z']-.05 for q in roads)
for i,h in enumerate(prior.get('rack_candidates',[])):
    t=h['station'];c=h['side_center'];w=h['span_m']/2;y=h['height_m'];ax=h['axis']
    for side in (c-w,c+w):
        x,z=(t,side) if ax==0 else (side,t)
        obstacles.append(('rackpost:'+str(i),[x-.09,0,z-.09],[x+.09,y,z+.09]))
    l,u=([t-.08,y-.08,c-w],[t+.08,y,c+w]) if ax==0 else ([c-w,y-.08,t-.08],[c+w,y,t+.08])
    obstacles.append(('rackbeam:'+str(i),l,u))
for i,h in enumerate(prior.get('mechanical_detail_candidates',[])):
    p=h['point'];r=.35
    if h['kind']=='isolation_valve_envelope':
        host=segments[h['host_segment']];r=host['diameter_m']/2;w=max(.13,r*1.5)+r*1.55
        obstacles.append(('valve:'+str(i),[p[0]-w,p[1]-r*1.55,p[2]-w],[p[0]+w,p[1]+max(.28,r*3)+.12,p[2]+w]))
    elif h['kind'] in ('bend_sleeve','tee_sleeve'):obstacles.append(('sleeve:'+str(i),[v-r for v in p],[v+r for v in p]))
def emitbox(m,l,h,mat):
    m.box(mat,(l[0]+h[0])/2,l[1],(l[2]+h[2])/2,h[0]-l[0],h[1]-l[1],h[2]-l[2])
def stations(q):
    a,b=q['a'],q['b'];L=math.dist(a,b);v=[b[j]-a[j] for j in range(3)];out=[0,L]
    for h in prior.get('supports',[])+new_supports:
        if h['network']!=q['network']:continue
        p=h['point'];t=sum((p[j]-a[j])*v[j] for j in range(3))/(L*L)
        if 0<t<1 and math.dist(p,pt(a,b,t))<.25:out.append(t*L)
    for h in prior.get('rack_candidates',[]):
        ax=h['axis']
        if q['network'] not in h['networks'] or abs(v[ax])<1e-8:continue
        t=(h['station']-a[ax])/v[ax]
        if 0<t<1 and abs(pt(a,b,t)[2 if ax==0 else 0]-h['side_center'])<=h['span_m']/2:out.append(t*L)
    return sorted(set(out))
# Try offset post + horizontal arm + separate bearing seat. Host pipe exempt for seat only.
# Direct posts use the same three-part geometry; reserve and roadway masks apply to every new component.
for i in sorted(set(q['segment'] for q in baseline if q['kind']=='support_spacing_candidate')):
    q=segments[i];a,b=q['a'],q['b'];L=math.dist(a,b);r=q['diameter_m']/2
    ax=0 if abs(a[0]-b[0])>=abs(a[2]-b[2]) else 2;other=2 if ax==0 else 0
    if abs(a[other]-b[other])>.02:continue
    rec=dict(segment=i,network=q['network'],accepted=0,reason='no safe direct or offset support location')
    support_trials.append(rec)
    for iteration in range(20):
        ss=stations(q);gaps=[(h-l,l,h) for l,h in zip(ss,ss[1:]) if h-l>5.000001]
        if not gaps:rec['reason']='gap screening satisfied';break
        success=False
        for _,lo,hi in sorted(gaps,reverse=True):
            for delta in (0,.25,-.25,.5,-.5,1,-1,1.5,-1.5,2,-2,2.5,-2.5):
                t=(lo+hi)/2+delta
                if not lo+.7<t<hi-.7:continue
                p=pt(a,b,t/L);x,y,z=p;top=y-r
                if not .42<=top<=5.8:continue
                for offset in (0,.45,-.45,.75,-.75,1.1,-1.1,1.5,-1.5):
                    foot=p.copy();foot[other]+=offset;fx,fz=foot[0],foot[2]
                    if not foot_ok(fx,fz):continue
                    arm_top=top-.065;arm_bot=arm_top-.10
                    if arm_bot<.2:continue
                    parts=[([fx-.18,0,fz-.18],[fx+.18,.15,fz+.18],'concrete',False),
                           ([fx-.075,.15,fz-.075],[fx+.075,arm_bot,fz+.075],'dark',False),
                           ([min(fx,x)-.075,arm_bot,min(fz,z)-.075],[max(fx,x)+.075,arm_top,max(fz,z)+.075],'dark',False),
                           ([x-.105,arm_top,z-.105],[x+.105,top,z+.105],'steel',True)]
                    if not all(building_box_clear(l,h) and reserve_box_clear(l,h) and road_box_clear(l,h) and box_clear(l,h,('pipe:'+str(i),) if seat else ()) for l,h,mat,seat in parts):continue
                    for l,h,mat,seat in parts:
                        emitbox(supportmesh,l,h,mat);obstacles.append(('new_support:'+str(len(new_supports)),l,h))
                    new_supports.append(dict(network=q['network'],point=p,host_segment=i,foot=[fx,0,fz],offset_m=offset,kind='cantilever' if offset else 'direct',status='concept support; bearing and structural design pending'))
                    rec['accepted']+=1;success=True;break
                if success:break
            if success:break
        if not success:break
# Road portal frame study. Candidate positions derived from each flagged crossing.
# Separate preview only: no unconnected pipe is fabricated, no original road flag removed.
for item in baseline:
    if item['kind']!='road_clearance_reservation':continue
    ri=item['road'];rd=roads[ri];p=item['point'];axis=0 if rd['d']>=rd['w'] else 2;other=2 if axis==0 else 0
    low=rd['x'] if axis==0 else rd['z'];high=low+(rd['w'] if axis==0 else rd['d'])
    rec=dict(baseline_id=item['id'],road=ri,segment=item['segment'],network=item['network'],status='unresolved',reason='no clear portal footprint and beam envelope')
    bridge_options.append(rec)
    for shift in (0,.5,-.5,1,-1,1.5,-1.5,2,-2,3,-3):
        side=p[other]+shift
        for margin in (.65,1.,1.5,2.,3.):
            t0,t1=low-margin,high+margin
            u=[t0,0,side] if axis==0 else [side,0,t0];v=[t1,0,side] if axis==0 else [side,0,t1]
            if not all(foot_ok(w[0],w[2],.4) for w in (u,v)):continue
            beam_bot=4.7;beam_top=5.0
            parts=[]
            for x,y,z in (u,v):
                parts.extend([([x-.25,0,z-.25],[x+.25,.20,z+.25]),([x-.12,.20,z-.12],[x+.12,beam_bot,z+.12])])
            parts.append(([min(u[0],v[0])-.12,beam_bot,min(u[2],v[2])-.12],[max(u[0],v[0])+.12,beam_top,max(u[2],v[2])+.12]))
            if not all(building_box_clear(l,h) and reserve_box_clear(l,h) and road_box_clear(l,h) and box_clear(l,h) for l,h in parts):continue
            # Share identical candidate portal with neighboring flags, rather than duplicate geometry.
            dup=next((q for q in bridge_options if q is not rec and q.get('status')=='portal preview only' and q['road']==ri and abs(q['station']-side)<1.2),None)
            rec.update(status='portal preview only',reason='clear concept frame envelope; pipe transition and structural design pending',station=side,foot_points=[u,v],beam_bottom_m=beam_bot,span_m=t1-t0)
            if dup:
                rec['shared_with']=dup['baseline_id']
            else:
                for l,h in parts:emitbox(bridgemesh,l,h,'bridgepreview')
            break
        if rec['status']=='portal preview only':break
# Retain added support points for identical repeat audit. Previous equipment and routes untouched.
prior.setdefault('supports',[]).extend(new_supports)
layers=g['extras']['civil_layers']
oldmarkers=set(layers.pop('qaflags',[]));scene[:]=[i for i in scene if i not in oldmarkers]
for k,m in [('offset_supports',supportmesh),('road_portal_previews',bridgemesh)]:
    if m.parts:
        i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.4d '+k,mesh=m.emit('V2.3.4d '+k),translation=[ox,0,oz],extras={'kind':'concept_pipe_layer','layer':k}));scene.append(i);layers[k]=[i]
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
bodyobs=[o for o in obstacles if o[0] in {e['id'] for e in layout['placements']} or ':column:' in o[0]]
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
    i=len(g['nodes']);g['nodes'].append(dict(name='V2.3.4d QA markers',mesh=markers.emit('V2.3.4d QA markers'),translation=[ox,0,oz],extras={'kind':'qa_marker','layer':'qaflags'}));scene.append(i);g['extras']['civil_layers']['qaflags']=[i]
assert g['nodes'][:len(original)]==original
g['asset']['generator']='KKL V2.3.4d independent screening'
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
svg.append('<text x="0" y="-3" font-size="3" fill="#354f58">V2.3.4d QA screening / red: high, orange: medium</text></svg>')
(root/'qa-plan.svg').write_text(''.join(svg))
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('issues.json',dict(version='2.3.4d',issues=issues))
save('routes.json',{**prior,'version':'2.3.4d','qa_issue_file':'issues.json','offset_supports':new_supports,'road_portal_previews':bridge_options})
before=oldqa['issue_counts'];after=dict(counts)
comparison={k:dict(before=before.get(k,0),after=after.get(k,0),delta=after.get(k,0)-before.get(k,0)) for k in sorted(set(before)|set(after))}
assert all(after.get(k,0)==before.get(k,0) for k in set(before)|set(after) if k!='support_spacing_candidate'),comparison
assert after.get('support_spacing_candidate',0)<=before.get('support_spacing_candidate',0),comparison
qa=dict(version='2.3.4d',connected=oldqa['connected'],requested=oldqa['requested'],process_length_m=oldqa['process_length_m'],segments_checked=len(segments),issue_counts=after,comparison=comparison,new_supports=len(new_supports),cantilever_supports=sum(q['kind']=='cantilever' for q in new_supports),direct_supports=sum(q['kind']=='direct' for q in new_supports),support_segments_reviewed=len(support_trials),road_flags_reviewed=len(bridge_options),portal_options=sum(q['status']=='portal preview only' for q in bridge_options),unique_portal_previews=sum(q['status']=='portal preview only' and 'shared_with' not in q for q in bridge_options),limitations=['New supports are geometry-screened conceptual members, not approved structural components; load, anchorage, corrosion and expansion verification pending.','Road frames are separate previews; no piping is rerouted, no crossing approved and all road warnings retained.','No new equipment/pipe route changes; underground foundation conflicts and full maintenance swept path not verified.','Support gap screen retains prior provisional 5 m and assumed endpoint bounds.'])
save('qa.json',qa);save('support-bridge-report.json',dict(version='2.3.4d',comparison=comparison,new_supports=new_supports,support_trials=support_trials,road_portal_previews=bridge_options))
print('V2.3.4d QA',json.dumps(qa,ensure_ascii=False))
