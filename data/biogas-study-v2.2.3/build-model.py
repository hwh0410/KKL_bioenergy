#!/usr/bin/env python3
"""V2.2.3 appearance upgrade. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.2.2c'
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
 'gaspipe':('#D8AA32',.35,.54),'feedpipe':('#A68A52',.25,.56),'digestpipe':('#9A6745',.25,.56),'liquidpipe':('#4A89BB',.3,.55),'recyclepipe':('#367B9B',.3,.55),'hotpipe':('#C76550',.3,.55),'returnpipe':('#BD967F',.3,.55),'coolpipe':('#63B8BF',.3,.55),'coolreturn':('#478F9A',.3,.55),'odorpipe':('#71966D',.25,.55),'treatedpipe':('#9DB7A2',.25,.55),'powerduct':('#8A7DA8',.15,.65),'control':('#C5A2CA',.15,.65),'water':('#328DC6',.2,.55),'drainpipe':('#806E60',.15,.65),'airpipe':('#76ACAB',.2,.55),'standby':('#B4934C',.1,.7)}
materials={}
for key,(hexcol,metal,rough) in palette.items():
    rgb=[int(hexcol[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials[key]=len(g['materials']);g['materials'].append({'name':'V2.2.3 '+key,'pbrMetallicRoughness':{'baseColorFactor':rgb+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':True})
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
# Underground reservations, not approved cable circuits or buried piping construction.
import copy,itertools,heapq
prior=json.loads((base/'routes.json').read_text());priorqa=json.loads((base/'qa.json').read_text())
ports=json.loads((base/'ports.json').read_text())['ports'];assert len(ports)==408
by={p['port_id']:p for p in ports};P={p['id']:p for p in layout['placements']}
ox,oz=layout['coordinate_system']['origin_world_xz'];original=copy.deepcopy(g['nodes'])
scene=g['scenes'][g.get('scene',0)]['nodes']
buildings=json.loads((root.parent/'biogas-study-v2.1.1/buildings.json').read_text())['buildings']
# Reserve vertical entry zones. Unknown foundations/piles are NOT assumed absent.
# Prefer corridors outside equipment reserve footprints. Equipment endpoint tails are reserved only.
reserves=[(p['id'],p['reserve']) for p in P.values()]
def inside(x,z,q,pad=0):return q['x']-pad<=x<=q['x']+q['w']+pad and q['z']-pad<=z<=q['z']+q['d']+pad
cols=[(c['x'],c['z']) for f in buildings for c in f['columns']]
roads=layout['roads']
def road(x,z):return any(inside(x,z,q) for q in roads)
axes_x=[1,31.5,35,38.2,53,68,83,98,113,132.5,137]
axes_z=[1,26.5,31,34.2,49,64,79,93,97]
def corridor_cost(x,z):return .05 if min(min(abs(x-v) for v in axes_x),min(abs(z-v) for v in axes_z))<1.1 else .8
def blocked(x,z):return any(abs(x-a)<.65 and abs(z-b)<.65 for a,b in cols)
def reserve_cost(x,z):return 7*sum(inside(x,z,q,.15) for _,q in reserves)
def astar(start,targets):
    if start in targets:return [start]
    xs=[v[0] for v in targets];zs=[v[1] for v in targets];xl,xh=min(xs),max(xs);zl,zh=min(zs),max(zs)
    def h(p):return max(xl-p[0],0,p[0]-xh)+max(zl-p[1],0,p[1]-zh)
    init=(start,0,0);queue=[(h(start),0,init)];cost={init:0};parent={}
    while queue:
        _,v,state=heapq.heappop(queue)
        if v!=cost[state]:continue
        p,dx0,dz0=state
        if p in targets:
            path=[p]
            while state in parent:state=parent[state];path.append(state[0])
            return path[::-1]
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            q=(p[0]+dx,p[1]+dz)
            if not(1<=q[0]<=139 and 1<=q[1]<=99) or blocked(*q) or blocked((p[0]+q[0])/2,(p[1]+q[1])/2):continue
            ns=(q,dx,dz);c=v+1+corridor_cost(*q)+reserve_cost(*q)+(.5 if road(*q) else 0)+(1.2 if (dx0,dz0) not in ((0,0),(dx,dz)) else 0)
            if c<cost.get(ns,1e30):cost[ns]=c;parent[ns]=state;heapq.heappush(queue,(c+h(q),c,ns))
    return None
def ids(tag):return sorted([k for k,p in P.items() if p['tag']==tag])
def names(tag,name):return [k+':'+name for k in ids(tag)]
# Virtual service boundaries: no assumed existing municipal connection or approved discharge.
virtual={}
for k,x,z,service in [('U-WATER',1,97,'water_service_boundary'),('U-DRAIN',30,97,'contained_drain_collection_reservation'),('U-GRID',139,15,'grid_connection_reservation')]:
    virtual[k]=dict(port_id=k,equipment_id=k,site_local_xyz_m=[x,0,z],service=service,status='provisional service boundary; connection not confirmed')
by.update(virtual)
# Electrical entries are conduit reservations only, not single-line design. Separate power/control.
power=[p['port_id'] for p in ports if p.get('service') in ('electrical_power','electrical') and p['name'] not in ('power_out','power_in') and p['equipment_id'] not in ids('D01')]
power += [k for k in names('G03','power_in')+names('H03','power_in') if k in by]
power=sorted(set(power))
specs=[
 ('generator_to_switchgear',names('D01','power_out')+names('H02','power_in'),-1.05,.10,'powerduct'),
 ('switchgear_to_transformer',names('H02','power_out')+names('H01','lv_cable'),-1.55,.10,'powerduct'),
 ('transformer_grid_reservation',names('H01','hv_cable')+['U-GRID'],-2.05,.10,'powerduct'),
 ('auxiliary_power_reservation',names('H02','power_out')+power,-2.65,.09,'powerduct'),
 ('control_reservation',names('H03','communications')+names('H03','power_out'),-3.15,.065,'control'),
 ('makeup_water_reservation',['U-WATER']+names('F03','makeup')+names('C02','liquid_makeup')+names('G03','wash_water_in'),-.75,.06,'water'),
 ('wash_water_distribution',names('G03','wash_water_out'),-1.25,.055,'water'),
 ('contained_drain_reservation',['U-DRAIN']+names('F03','drain')+names('F04','leachate_drain')+names('C02','liquid_drain')+names('C03','drain')+names('C04','condensate'),-3.75,.075,'drainpipe'),
 ('compressed_air_reservation',names('G03','compressed_air_out'),-1.80,.04,'airpipe')]
# Do not fabricate receiving endpoints for air, wash water or control; single-ended route reservation only.
# H02 outgoing feeder is a shared provisional terminal reference, not an approved common bus connection.
meshes={k:Mesh() for k in ('powerduct','control','water','drainpipe','airpipe','dark')}
routes=[];summaries=[];pending=[];entries=[];manholes=[]
def add(net,mat,a,b,r,kind,port=None):
    if math.dist(a,b)<1e-8:return
    routes.append(dict(network=net,a=list(a),b=list(b),diameter_m=2*r,length_m=math.dist(a,b),kind=kind,port_id=port,status='underground reservation; foundation/utility survey pending'))
    meshes[mat].tube(mat,a,b,r,12)
def compact(path):
    out=[]
    for p in path:
        if len(out)>1 and (out[-1][0]-out[-2][0])*(p[1]-out[-1][1])==(out[-1][1]-out[-2][1])*(p[0]-out[-1][0]):out[-1]=p
        else:out.append(p)
    return out
for net,keys,y,r,mat in specs:
    keys=list(dict.fromkeys(keys));tree=set();accepted=[];length0=sum(q['length_m'] for q in routes)
    for k in keys:
        if k not in by:pending.append(dict(network=net,port_id=k,reason='interface not defined'));continue
        x,py,z=by[k]['site_local_xyz_m'];eid=by[k]['equipment_id']
        # For side/top fluid nozzles do NOT blindly drop through equipment. Use edge-of-reserve entry and leave actual riser unresolved.
        own=P.get(eid);q=own['reserve'] if own else None
        n=by[k].get('world_outward',[0,-1,0])
        if q:
            options=[(round(q['x']-.6),round(z)),(round(q['x']+q['w']+.6),round(z)),(round(x),round(q['z']-.6)),(round(x),round(q['z']+q['d']+.6))]
            options=sorted(options,key=lambda p:abs(p[0]-x)+abs(p[1]-z))
        else:options=[(round(x),round(z))]
        options=[p for p in options if 1<=p[0]<=139 and 1<=p[1]<=99 and not blocked(*p)]
        if not options:pending.append(dict(network=net,port_id=k,reason='no provisional entry point'));continue
        start=options[0];path=astar(start,tree) if tree else [start]
        if path is None:pending.append(dict(network=net,port_id=k,reason='no grid corridor'));continue
        tree.update(path);accepted.append(k)
        entries.append(dict(network=net,port_id=k,equipment_point=[x,py,z],entry_point=[start[0],y,start[1]],status='reserved; actual equipment riser and foundation penetration not modeled'))
        # Entry point marker is below grade; never claim the equipment port is physically connected.
        meshes[mat].rings(mat,[(y-.10,r*1.3),(y+.10,r*1.3)],16,x=start[0],z=start[1])
        pp=compact(path)
        for a,b in zip(pp,pp[1:]):add(net,mat,(a[0],y,a[1]),(b[0],y,b[1]),r,'buried_corridor',k)
    summaries.append(dict(id=net,requested=len(keys),reserved_entries=len(accepted),entry_ids=accepted,depth_m=-y,concept_diameter_m=2*r,length_m=round(sum(q['length_m'] for q in routes)-length0,2),status='reservation only; no equipment tie-in or operating circuit certification'))
# Separate buried systems by depth; crossings are assessed with conservative 3D segment bounds.
def overlap(a,b):
    r=(a['diameter_m']+b['diameter_m'])/2
    return all(max(min(a['a'][i],a['b'][i]),min(b['a'][i],b['b'][i]))<=min(max(a['a'][i],a['b'][i]),max(b['a'][i],b['b'][i]))+r for i in range(3))
conflicts=[]
for i,a in enumerate(routes):
    for j,b in enumerate(routes[i+1:],i+1):
        if a['network']!=b['network'] and overlap(a,b):conflicts.append([i,j])
# Candidate access covers placed at non-road, non-reserve corridor junctions; no shaft geometry until utilities coordination.
for net in ('generator_to_switchgear','auxiliary_power_reservation','makeup_water_reservation','contained_drain_reservation'):
    candidates=[p for q in routes if q['network']==net for p in (q['a'],q['b'])]
    for p in candidates:
        x,y,z=p
        if road(x,z) or blocked(x,z) or any(inside(x,z,q,.5) for _,q in reserves):continue
        if any(math.hypot(x-h['x'],z-h['z'])<12 for h in manholes):continue
        manholes.append(dict(x=x,z=z,network=net,status='candidate cover location only; no shaft/clearance design'))
        meshes['dark'].rings('dark',[(-.025,.28),(.025,.28)],24,x=x,z=z)
# Build separate underground layers. Ground remains unchanged; provide SVG plan for occluded subsurface lines.
layer_nodes={}
for k,m in meshes.items():
    if not m.parts:continue
    i=len(g['nodes']);g['nodes'].append(dict(name='V2.2.3 underground '+k,mesh=m.emit('V2.2.3 underground '+k),translation=[ox,0,oz],extras={'kind':'underground_reservation','layer':'ug_'+k}))
    scene.append(i);layer_nodes['ug_'+k]=[i]
assert g['nodes'][:len(original)]==original
g['extras']['civil_layers'].update(layer_nodes);g['asset']['generator']='KKL V2.2.3 underground utility reservations'
g['buffers'][0]['byteLength']=len(buf)
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4);buf.extend(b'\0'*(-len(buf)%4))
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
for n in ('layout.json','ports.json','process-links.json','layout-overview.svg'):(root/n).write_bytes((base/n).read_bytes())
import html
colors={k:palette[mat][0] for k,_,_,_,mat in specs}
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -8 148 116">','<rect x="0" y="0" width="140" height="100" fill="#f1f4ef" stroke="#9ba99e"/>']
for q in roads:svg.append(f'<rect x="{q["x"]}" y="{q["z"]}" width="{q["w"]}" height="{q["d"]}" fill="#d3dcde"/>')
for _,q in reserves:svg.append(f'<rect x="{q["x"]}" y="{q["z"]}" width="{q["w"]}" height="{q["d"]}" fill="#e1e6dc" stroke="#bcc8be" stroke-width=".15"/>')
for q in routes:
    a,b=q['a'],q['b'];svg.append(f'<path d="M{a[0]} {a[2]} L{b[0]} {b[2]}" stroke="{colors[q["network"]]}" stroke-width=".55" fill="none"/>')
for h in manholes:svg.append(f'<circle cx="{h["x"]}" cy="{h["z"]}" r=".65" fill="#526b79"/>')
svg.append('<text x="0" y="-3" font-size="3" fill="#354f58">V2.2.3 地下公用管線預留（非施工圖）</text></svg>')
(root/'underground-plan.svg').write_text(''.join(svg))
def save(n,d):(root/n).write_text(json.dumps(d,ensure_ascii=False,indent=2))
save('routes.json',{**prior,'version':'2.2.3','underground_routes':routes,'underground_entries':entries,'underground_networks':summaries,'underground_pending':pending,'underground_conflict_candidates':conflicts,'manhole_candidates':manholes,'service_boundaries':list(virtual.values())})
qa=dict(version='2.2.3',equipment_unchanged=98,ports_unchanged=408,previous_scene_nodes_unchanged=True,previous_routes_unchanged=True,previous_process_length_m=priorqa['total_length_m'],underground_networks=len(summaries),requested_entry_reservations=sum(n['requested'] for n in summaries),generated_entry_reservations=len(entries),underground_length_m=round(sum(q['length_m'] for q in routes),2),underground_cross_network_candidates=len(conflicts),manhole_candidates=len(manholes),pending=pending,network_summary=summaries,limitations=['All depths and diameters illustrative, not code-compliant design.','Foundation, existing underground utilities, soil, groundwater, drainage gradient and actual equipment risers not verified.','Drain boundary is contained collection reservation, not sewer discharge.','Control/air/wash single-ended reservations do not imply completed circuits.','Electrical topology and cable sizing require engineer approval; no energization.','Existing process unresolved ports and thermal secondary loop remain deferred.'])
save('qa.json',qa);print('V2.2.3 QA',json.dumps(qa,ensure_ascii=False))
