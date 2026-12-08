import gzip,json,struct,sys,re
p=sys.argv[1];raw=gzip.decompress(open(p,'rb').read());n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a
g=json.loads(raw[20:20+n]);nodes=g.get('nodes',[]);meshes=g.get('meshes',[]);mats=g.get('materials',[])
hits=[]
for node in nodes:
 if 'mesh' not in node:continue
 mesh=meshes[node['mesh']]
 names=[node.get('name',''),mesh.get('name','')]+[mats[p['material']].get('name','') for p in mesh['primitives'] if 'material'in p]
 if re.search(r'tree|crown|canopy|foliage|leaf|leaves|樹', ' '.join(names),re.I):hits.append(names)
print('Landscape named candidate nodes:',len(hits))
for names in hits[:25]:print(' | '.join(names))
