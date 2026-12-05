"""Validate editorial layers without mutating the preserved baseline or events."""
import json
from tools.catalogue import require, text, url

PLATES={'computation','information','learning','verification','approximation','symmetry','data-structures'}
KINDS={'Thematic comparison','Mathematical connection','Documented research lineage','Documented mathematical equivalence','Documented supervision'}

def enrich_reading_paths(path, data):
    if not path.exists():
        return
    editorial=json.loads(path.read_text(encoding='utf-8'))
    trails={trail['id']:trail for trail in data['trails']}
    people={person['id'] for person in data['people']}
    for trail_id,step in editorial['extensions'].items():
        require(trail_id in trails, 'Unknown reading path: '+trail_id)
        trail=trails[trail_id]
        person=step['person']
        require(person in people and person not in trail['ids'], 'Invalid continuation: '+trail_id)
        trail['ids'].append(person)
        trail['guides']={person:step['why']}
        text(step['why'], 'reading path step')
    for trail in editorial['additions']:
        trail_id=trail['id']
        require(trail_id not in trails, 'Duplicate reading path: '+trail_id)
        steps=trail.pop('steps')
        trail['ids']=[step['person'] for step in steps]
        require(len(steps)>=2 and len(set(trail['ids']))==len(steps)
                and set(trail['ids'])<=people, 'Invalid steps: '+trail_id)
        for step in steps:
            text(step['why'], 'reading path step')
        trail['guides']={step['person']:step['why'] for step in steps}
        trails[trail_id]=trail
    for trail in trails.values():
        require(all(target in trails and target!=trail['id'] for target in trail.get('continues', [])),
                'Invalid related path: '+trail['id'])
    data['trails']=list(trails.values())

def enrich(root, data):
    enrich_reading_paths(root/'content/reading-paths.json',data)
    concepts=data['exploration']['concepts']
    ids={c['id'] for c in concepts}
    require(len(ids)==len(concepts),'Duplicate idea ID')
    for c in concepts:
        if 'plate' in c:
            require(c['plate'] in PLATES,'Unknown idea illustration')
            for key in ('caption','takeaway','explanation'):text(c.get(key),'idea '+key)
            require(bool(c.get('sources')),'Illustrated idea needs sources')
        for s in c.get('sources',[]):
            text(s.get('label'),'idea source');url(s.get('url'))
        for b in c.get('bridges',[]):
            require(b['to'] in ids and b['to']!=c['id'],'Dangling idea bridge')
            text(b.get('why'),'idea bridge explanation')
    path=root/'content/connection-notes.json'
    if not path.exists():return
    edges={(e['source'],e['target'],e['label']):e for e in data['connections']}
    seen=set()
    for note in json.loads(path.read_text(encoding='utf-8')):
        key=tuple(note[k] for k in ('source','target','label'))
        require(key in edges,'Connection note has no matching edge: '+str(key))
        require(key not in seen,'Duplicate connection note');seen.add(key)
        require(note['kind'] in KINDS,'Unknown connection kind')
        text(note['description'],'connection explanation')
        require(bool(note['sources']),'Connection note needs sources')
        for s in note['sources']:text(s.get('label'),'connection source');url(s.get('url'))
        edges[key].update({k:note[k] for k in ('kind','description','sources')})
