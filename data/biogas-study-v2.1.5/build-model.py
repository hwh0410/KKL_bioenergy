#!/usr/bin/env python3
"""V2.1.5 routing-aware layout. Build after V1.8. Standard library only."""
import json, math, struct, gzip, pathlib, collections
root=pathlib.Path(__file__).resolve().parent
base=root.parent/'biogas-study-v2.1.1'
layout=json.loads((base.parent/'biogas-study-v1.8/layout.json').read_text())
raw=gzip.decompress((base/'model.glb.gz').read_bytes())
assert raw[:4]==b'glTF' and struct.unpack_from('<I',raw,8)[0]==len(raw)
n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a
g=json.loads(raw[20:20+n]);size,typ=struct.unpack_from('<II',raw,20+n);assert typ==0x004e4942
buf=bytearray(raw[28+n:28+n+size]);assert len(buf)==size
import copy, random, html
old=copy.deepcopy(layout)
P={p['id']:p for p in layout['placements']}
O={p['id']:p for p in old['placements']}
ox,oz=layout['coordinate_system']['origin_world_xz']
buildings=json.loads((base/'buildings.json').read_text())['buildings']
zones={z['id']:z for z in layout['zones']}
def center(p):return (p['body']['x']+p['body']['w']/2,p['body']['z']+p['body']['d']/2)
def ids(tag):return sorted([k for k,p in P.items() if p['tag']==tag],key=lambda k:int(k.rsplit('-',1)[1]))
def inter(a,b):return min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])>1e-7 and min(a['z']+a['d'],b['z']+b['d'])-max(a['z'],b['z'])>1e-7
def inside(a,b):return b['x']>=a['x']-1e-7 and b['z']>=a['z']-1e-7 and b['x']+b['w']<=a['x']+a['w']+1e-7 and b['z']+b['d']<=a['z']+a['d']+1e-7
# Conceptual graph, not a P&ID. Shared headers represented by groups rather than all-to-all pipes.
links=[]
def link(a,b,s,w=1):
    links.append(dict(source=a,target=b,system=s,weight=w,status='concept; verify against PFD/P&ID'))
def pair(a,b,s,w=1):
    aa,bb=ids(a),ids(b)
    for i,k in enumerate(aa):link(k,bb[i%len(bb)],s,w)
def group(a,b,s,w=1):
    # nearest equivalent group assignment is recalculated for each candidate
    links.append(dict(source_group=ids(a),target_group=ids(b),system=s,weight=w,status='concept group adjacency; not actual pipe count'))
pair('A03','A04','solid_feed',3);pair('A04','A01','solid_feed',3);pair('A01','A05','solid_feed',3);pair('A05','A06','solid_feed',3);pair('A06','A07','high_solids',4)
group('A02','A06','sludge',2);group('A08','A06','recycle',2);group('A07','B01','high_solids',4)
group('B01','B05','digestate',3);pair('B05','B06','digestate',4);group('B06','E01','digestate',4);group('B06','E02','digestate',3)
group('B07','B01','heat',2);group('D05','B07','heat',2)
pair('C02','C04','gas',3);pair('C04','C03','gas',3);pair('C03','C05','gas',3);group('B01','C02','gas',2);group('C05','C01','gas',2);group('C01','D01','gas',2);group('C05','C08','gas_meter',1);group('C01','C07','gas_safety',1)
pair('D01','D04','coolant',4);group('D01','D05','heat',2);group('D01','H02','electrical',1);group('H02','H01','electrical',1)
pair('E01','E04','cake',4);pair('E02','E04','cake',3);pair('E04','E03','cake',4);group('E03','E05','cake',3);group('E01','F01','liquid',2);group('E02','F01','liquid',2);group('D05','E03','heat',2)
pair('F01','F02','liquid',3);group('F02','A08','recycle',2);group('F03','F04','odor',3)
# Building columns, wall strips and doorway approach reservations.
obstacles=list(layout['roads'])
for f in buildings:
    for c in f['columns']:obstacles.append(dict(x=c['x']-c['w']/2,z=c['z']-c['w']/2,w=c['w'],d=c['w']))
    if f['closed']:
        x,z,w,d=[f[k] for k in ('x','z','w','d')]
        obstacles.extend([dict(x=x,z=z,w=.08,d=d),dict(x=x+w-.08,z=z,w=.08,d=d),dict(x=x,z=z,w=w,d=.08),dict(x=x,z=z+d-.08,w=w,d=.08)])
# Existing door approaches are not all clear in baseline. Avoid worsening their occupied area.
door_areas=[]
for f in buildings:
    for door in f['doors']:
        if door['side']=='east':door_areas.append(dict(x=f['x']+f['w']-2,z=door['from'],w=2,d=door['to']-door['from']))
        elif door['side']=='south':door_areas.append(dict(x=door['from'],z=f['z']+f['d']-1,w=door['to']-door['from'],d=1))
def area_overlap(a,b):return max(0,min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x']))*max(0,min(a['z']+a['d'],b['z']+b['d'])-max(a['z'],b['z']))
def door_load(p):return sum(area_overlap(p['reserve'],a) for a in door_areas)
def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
# Actual existing ports in device-local metre coordinates, with world position supplied by previous build.
prior=json.loads((base/'ports.json').read_text())['ports']
assert len(prior)==245
ports=copy.deepcopy(prior)
nodes={n.get('extras',{}).get('id'):n for n in g['nodes'] if n.get('extras',{}).get('kind')=='body'}
assert len(nodes)==98
def rot(q,angle):
    a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    return [c*q[0]+s*q[2],q[1],-s*q[0]+c*q[2]]
# V1.9 actual visible geometry has only some nozzles; new endpoints are conceptual, not all visible flanges.
def add_port(k,name,service,q,n,bore=None):
    node=nodes[k];angle=90 if node.get('rotation') else 0
    v=rot(q,angle);t=node['translation'];world=[t[i]+v[i] for i in range(3)]
    p=dict(equipment_id=k,port_id=k+':'+name,name=name,service=service,local_xyz_m=q,local_outward=n,world_xyz_m=world,world_outward=rot(n,angle),site_local_xyz_m=[world[0]-ox,world[1],world[2]-oz],status='concept endpoint; physical nozzle not vendor verified',interface_type='concept_endpoint')
    if bore is not None:p['concept_bore_m']=bore
    ports.append(p)
for k,p in P.items():
    tag=p['tag']
    if tag not in ('A01','B01','C01','D01','F01'):continue
    b=p['body'];h=b['h'];node=nodes[k];rr=bool(node.get('rotation'));L,W=(b['d'],b['w']) if rr else (b['w'],b['d'])
    def a(name,svc,q,n,d=None):add_port(k,name,svc,q,n,d)
    if tag=='B01':
        r=L/2;a('gas_out','gas',[0,h-.7,0],[0,1,0],.2);a('feed_in','high_solids',[r+.25,1.2,0],[1,0,0],.25);a('digestate_out','digestate',[0,1.15,-r-.5],[0,0,-1],.25)
        a('heat_in','heat',[-r-.25,1.1,0],[-1,0,0],.1);a('heat_out','heat',[-r-.25,.65,0],[-1,0,0],.1);a('motor_power','electrical',[0,0,0],[0,-1,0])
    elif tag=='C01':
        r=L/2;a('gas_in','gas',[r+.16,.55,0],[1,0,0],.25);a('gas_out','gas',[0,.55,-r-.2],[0,0,-1],.25);a('blower_power','electrical',[0,0,0],[0,-1,0])
    elif tag=='A01':
        a('solids_in','solid_feed',[0,h,0],[0,1,0]);a('solids_out','solid_feed',[0,.43,0],[0,-1,0]);a('drive_power','electrical',[0,0,0],[0,-1,0])
    elif tag=='D01':
        a('gas_in','gas',[-L/2,1.1,0],[-1,0,0],.15);a('coolant_supply','coolant',[-L/2,1.6,0],[-1,0,0],.12);a('coolant_return','coolant',[-L/2,2.0,0],[-1,0,0],.12)
        a('heat_supply','heat',[-L/2,2.4,0],[-1,0,0],.12);a('heat_return','heat',[-L/2,2.8,0],[-1,0,0],.12);a('exhaust','exhaust',[-L*.18,h,0],[0,1,0],.3);a('power_out','electrical',[0,0,0],[0,-1,0])
    else:
        r=L/2;a('liquid_in','liquid',[r+.25,h-1,0],[1,0,0],.2);a('liquid_out','liquid',[0,1.15,-r-.5],[0,0,-1],.2);a('drain','drain',[-r-.2,.5,0],[-1,0,0],.1)
assert len({p['port_id'] for p in ports})==len(ports)
port_by=collections.defaultdict(list)
for p in ports:port_by[p['equipment_id']].append(p)
# Objective: Manhattan centre distance plus port-facing penalty; group connections proxy for shared header proximity.
def coord(k,port=None):
    c=center(P[k])
    if port is None:return c
    oldc=center(O[k]);q=[port['world_xyz_m'][0]-ox-oldc[0],0,port['world_xyz_m'][2]-oz-oldc[1]]
    d=rot(q,P[k]['rotation_deg']-O[k]['rotation_deg'])
    return (c[0]+d[0],c[1]+d[2])
def pick(k,s,outgoing):
    aliases={'solid_feed':['solid_feed','bulk_solid_feed','solid_material'],'high_solids':['high_solids_feed','high_solids','wet_feed'],'digestate':['digestate','wet_digestate'],'cake':['dewatered_cake','dried_cake','solid_material'],'gas':['gas','biogas'],'gas_meter':['gas','biogas'],'gas_safety':['gas','biogas'],'heat':['heat','hot_water','heating_medium'],'coolant':['coolant'],'liquid':['liquid','filtrate','centrate','digestate_liquid'],'recycle':['recycle_liquid','digestate_liquid'],'odor':['odor_air','treated_air'],'electrical':['electrical','electrical_power','electrical_lv','electrical_hv'],'sludge':['sludge','wet_feed']}
    opts=[p for p in port_by[k] if p['service'] in aliases.get(s,[s])]
    words=('out','supply','discharge') if outgoing else ('in','return','feed')
    return next((p for p in opts if any(w in p['name'] for w in words)),opts[0] if opts else None)
def edge(a,b,s):
    pa,pb=pick(a,s,True),pick(b,s,False);ca,cb=coord(a,pa),coord(b,pb);d=dist(ca,cb);pen=0
    for k,p,delta in ((a,pa,(cb[0]-ca[0],cb[1]-ca[1])),(b,pb,(ca[0]-cb[0],ca[1]-cb[1]))):
        if p:
            n=rot(p['world_outward'],P[k]['rotation_deg']-O[k]['rotation_deg'])
            if n[0]*delta[0]+n[2]*delta[1]<-1e-6:pen+=2
    return d,pen
def metrics():
    systems=collections.defaultdict(lambda:[0.,0.,0])
    for e in links:
        s=e['system'];w=e['weight']
        aa=[e['source']] if 'source' in e else e['source_group'];bb=[e['target']] if 'target' in e else e['target_group']
        for a in aa:
            d,pen=min((edge(a,b,s) for b in bb),key=lambda v:v[0]+v[1])
            row=systems[s];row[0]+=d;row[1]+=w*(d+pen);row[2]+=1
    return dict(systems)
def score():return sum(v[1] for v in metrics().values())+8*sum(door_load(p) for p in P.values())
before=metrics();before_score=score();before_door=sum(door_load(p) for p in P.values())
fixed={'B01','C01','C07','A01','F01','F04','H01','H02','H03','G02','G03','B05'}
# All repositions stay within original zone and original building membership. No cross-zone move.
movable=[k for k,p in P.items() if p['tag'] not in fixed]
def membership(p):
    return tuple(f['id'] for f in buildings if inter(p['reserve'],f))
members={k:membership(p) for k,p in P.items()}
def valid(k,p):
    r=p['reserve'];z=zones[p['zone']]
    if not inside(z,r) or any(inter(r,q) for q in obstacles):return False
    if membership(p)!=members[k]:return False
    if any(inter(r,q['reserve']) for j,q in P.items() if j!=k):return False
    return True
def pose(p,cx,cz,angle):
    q=copy.deepcopy(p);delta=(angle-p['rotation_deg'])%180
    for key in ('body','reserve'):
        a=q[key]
        if delta==90:a['w'],a['d']=a['d'],a['w']
        a['x']=cx-a['w']/2;a['z']=cz-a['d']/2
    q['rotation_deg']=angle
    return q
# Deterministic local search with translations, quarter turns, and same-size swaps.
rng=random.Random(215);best=score();moves=0
for sweep in range(9):
    rng.shuffle(movable)
    for k in movable:
        p=P[k];cx,cz=center(p);a=p['rotation_deg'];bestp=p;localbest=best
        candidates=[(cx+dx,cz+dz,ang) for dx,dz in [(0,0),(.25,0),(-.25,0),(0,.25),(0,-.25),(.5,0),(-.5,0),(0,.5),(0,-.5),(1,0),(-1,0),(0,1),(0,-1),(2,0),(-2,0),(0,2),(0,-2),(3,0),(-3,0),(0,3),(0,-3)] for ang in (a,(a+90)%360,(a+180)%360,(a+270)%360)]
        for x,z,ang in candidates:
            q=pose(p,x,z,ang)
            if not valid(k,q):continue
            P[k]=q;v=score()
            if v<localbest-1e-7:localbest=v;bestp=q
            P[k]=p
        P[k]=bestp
        if localbest<best-1e-7:moves+=1;best=localbest
    # Same-zone swaps preserve footprints when identical shapes, enable functional relabel/reordering.
    for i,k in enumerate(movable):
        for j in movable[i+1:]:
            a,b=P[k],P[j]
            if a['zone']!=b['zone'] or (a['reserve']['w'],a['reserve']['d'])!=(b['reserve']['w'],b['reserve']['d']) or members[k]!=members[j]:continue
            P[k]=pose(a,*center(b),a['rotation_deg']);P[j]=pose(b,*center(a),b['rotation_deg'])
            if valid(k,P[k]) and valid(j,P[j]) and score()<best-1e-7:best=score();moves+=1
            else:P[k]=a;P[j]=b
after=metrics();after_score=score()
assert after_score<=before_score+1e-7
# Check all reserve rectangles, with historic fixed boundary contacts allowed only if no positive overlap.
for k,p in P.items():
    assert inside(zones[p['zone']],p['reserve']),k
    assert not any(inter(p['reserve'],a) for a in obstacles),k
    assert not any(inter(p['reserve'],q['reserve']) for j,q in P.items() if j!=k),k
    assert membership(p)==members[k],k
    if p['tag'] in fixed:assert p==O[k],k
layout['placements']=[P[p['id']] for p in old['placements']]
layout['version']='2.1.5'
changes=[]
def mul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
for k,p in P.items():
    o=O[k];cx,cz=center(p);xx,zz=center(o);da=p['rotation_deg']-o['rotation_deg'];dx,dz=cx-xx,cz-zz
    if abs(dx)+abs(dz)+abs(da)<1e-7:continue
    changes.append(dict(id=k,zone=p['zone'],dx=dx,dz=dz,rotation_delta_deg=da,before_center=[xx,zz],after_center=[cx,cz]))
    n=nodes[k];n['translation'][0]+=dx;n['translation'][2]+=dz
    q=[0,math.sin(math.radians(da)/2),0,math.cos(math.radians(da)/2)]
    n['rotation']=mul(q,n.get('rotation',[0,0,0,1]))
    # Reserve pads are simple axis-aligned scaled meshes; rotate dimensions, not geometry.
    rn=next(n for n in g['nodes'] if n.get('extras',{}).get('kind')=='reserve' and n['extras']['id']==k)
    rn['translation'][0]+=dx;rn['translation'][2]+=dz;rn['scale'][0]=p['reserve']['w'];rn['scale'][2]=p['reserve']['d']
    for port in port_by[k]:
        v=port['world_xyz_m'];rel=[v[0]-ox-xx,v[1],v[2]-oz-zz];r=rot(rel,da)
        port['world_xyz_m']=[ox+cx+r[0],r[1],oz+cz+r[2]]
        port['world_outward']=rot(port['world_outward'],da)
        port['site_local_xyz_m']=[cx+r[0],r[1],cz+r[2]]
# Verify detailed mesh vertex accessor AABBs after transformation, including flanges.
for k,n in nodes.items():
    p=P[k];r=p['reserve'];lo=[1e30]*3;hi=[-1e30]*3
    q=n.get('rotation',[0,0,0,1]);angle=math.degrees(2*math.atan2(q[1],q[3]))
    for prim in g['meshes'][n['mesh']]['primitives']:
        a=g['accessors'][prim['attributes']['POSITION']]
        for x in (a['min'][0],a['max'][0]):
            for y in (a['min'][1],a['max'][1]):
                for z in (a['min'][2],a['max'][2]):
                    v=rot([x*n.get('scale',[1,1,1])[0],y*n.get('scale',[1,1,1])[1],z*n.get('scale',[1,1,1])[2]],angle)
                    for i in range(3):
                        v[i]+=n['translation'][i];lo[i]=min(lo[i],v[i]);hi[i]=max(hi[i],v[i])
    assert lo[0]>=ox+r['x']-1e-4 and hi[0]<=ox+r['x']+r['w']+1e-4 and lo[2]>=oz+r['z']-1e-4 and hi[2]<=oz+r['z']+r['d']+1e-4,(k,lo,hi,r)
    assert hi[1]<=r['height_allowance_m']+.3,k
for port in ports:
    r=P[port['equipment_id']]['reserve'];x,y,z=port['site_local_xyz_m']
    assert r['x']-1e-4<=x<=r['x']+r['w']+1e-4 and r['z']-1e-4<=z<=r['z']+r['d']+1e-4,port['port_id']
assert len(ports)==len({p['port_id'] for p in ports})
g['asset']['generator']='KKL V2.1.5 layout optimization'
payload=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
out=struct.pack('<4sIII',b'glTF',2,28+len(payload)+len(buf),len(payload))+struct.pack('<I',0x4e4f534a)+payload+struct.pack('<II',len(buf),0x004e4942)+buf
(root/'model.glb.gz').write_bytes(gzip.compress(out,mtime=0))
def save(name,data):(root/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
save('layout.json',layout);save('process-links.json',{'status':'concept adjacency only, not PFD/P&ID','links':links})
save('ports.json',{'version':'2.1.5','previous_count':245,'new_count':len(ports)-245,'total_count':len(ports),'ports':ports})
qa={'version':'2.1.5','equipment_count':98,'fixed_count':98-len(movable),'changed_count':len(changes),'changes':changes,'before_weighted_score':before_score,'after_weighted_score':after_score,'before_systems':before,'after_systems':after,'before_door_reserve_overlap_m2':before_door,'after_door_reserve_overlap_m2':sum(door_load(p) for p in P.values()),'port_count':len(ports),'new_ports':len(ports)-245,'reserve_collisions':0,'mesh_reserve_overflow':0,'building_membership_changes':0,'limits':['Manhattan endpoint distance proxy, not routed pipe length; group nearest-neighbour proxy not actual header length.','No pipe meshes or routing feasibility, road crossing count, swept path, structural or process validation.','New ports are conceptual points, not all physically modeled.','Zone-local greedy optimization; not global optimum.']}
save('qa.json',qa)
def svg_layout(placements,offset,title):
    s=f'<g transform="translate({offset} 10)"><text x="70" y="-3" text-anchor="middle" font-size="4">{title}</text><rect width="140" height="100" fill="#e8ede5"/>'
    for z in layout['zones']:s+=f'<rect x="{z["x"]}" y="{z["z"]}" width="{z["w"]}" height="{z["d"]}" fill="{z["color"]}"/>'
    for r in layout['roads']:s+=f'<rect x="{r["x"]}" y="{r["z"]}" width="{r["w"]}" height="{r["d"]}" fill="#aab7b8"/>'
    for p in placements:
        b=p['body'];r=p['reserve'];c='#d19c39' if p['id'] in {v['id'] for v in changes} else '#667d87'
        s+=f'<rect x="{r["x"]}" y="{r["z"]}" width="{r["w"]}" height="{r["d"]}" fill="none" stroke="#a1aaa3" stroke-width=".12"/>'
        if p['shape']=='box':s+=f'<rect x="{b["x"]}" y="{b["z"]}" width="{b["w"]}" height="{b["d"]}" fill="{c}"/>'
        else:s+=f'<ellipse cx="{b["x"]+b["w"]/2}" cy="{b["z"]+b["d"]/2}" rx="{b["w"]/2}" ry="{b["d"]/2}" fill="{c}"/>'
        s+=f'<text x="{b["x"]+b["w"]/2}" y="{b["z"]+b["d"]/2}" font-size="1.35" text-anchor="middle" fill="white">{p["id"]}</text>'
    return s+'</g>'
(root/'layout-overview.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 288 116"><rect width="288" height="116" fill="white"/>'+svg_layout(old['placements'],2,'V2.1.1 before')+svg_layout(layout['placements'],146,'V2.1.5 after')+'<text x="144" y="114" font-size="2.6" text-anchor="middle">Gold = adjusted equipment; no actual pipelines</text></svg>')
print('V2.1.5 QA',json.dumps({k:v for k,v in qa.items() if k not in ('changes','before_systems','after_systems')},ensure_ascii=False))
