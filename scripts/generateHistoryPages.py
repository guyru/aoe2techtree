#!/usr/bin/env python3
"""Build data/history/he.json, which history.html displays.

The stories are written in scripts/hebrew/history/*.txt. An entry looks like this,
and entries are separated by blank lines:

    @English name; Another name | when | where
    A paragraph per line.
    ! An optional fun fact.

Units and technologies are keyed by their English name, civilisations by their
key in data.json. An elite unit without an entry uses the one of the
regular unit. Run generateHebrewStrings.py first.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'scripts/hebrew/history'
TARGET = ROOT / 'data/history/he.json'
TYPES = {'Civ': 'civs*.txt', 'Unit': 'units*.txt', 'Tech': 'techs*.txt'}
MAX_LISTED_CIVS = 12


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def clean_name(text):
    return re.sub(r'\s+', ' ', re.sub(r'<br>|\n', ' ', text)).strip()


def story_name(name):
    """Expand the abbreviations that the game uses in unit names."""
    return (name.replace('E. ', 'Elite ').replace('H. Mounted', 'Heavy Mounted')
            .replace('Demo Ship', 'Demolition Ship'))


def read_stories(pattern):
    """Return the stories, and the key of the story for every name."""
    stories = {}
    keys = {}
    for path in sorted(SOURCE.glob(pattern)):
        for block in re.split(r'\n\s*\n', path.read_text(encoding='utf-8').strip()):
            header, *lines = block.strip().split('\n')
            fields = [field.strip() for field in header.split('|')]
            if not header.startswith('@') or len(fields) != 3 or not lines:
                sys.exit(f'{path.name}: malformed entry: {header}')
            names = [name.strip() for name in fields[0][1:].split(';')]
            for name in names:
                if name in keys:
                    sys.exit(f'{path.name}: duplicate entry: {name}')
                keys[name] = names[0]
            stories[names[0]] = {
                'when': fields[1],
                'where': fields[2],
                'text': [line for line in lines if not line.startswith('!')],
                'facts': [line[1:].strip() for line in lines if line.startswith('!')],
            }
    return stories, keys


def tree_nodes(folder):
    """Yield (civ, civ name ID, [(type, ID, name ID, image, available)]) of a tree in the DE format."""
    for civ, meta in sorted(load_json(f'{folder}data/data.json')['civs'].items()):
        nodes = [(node['use_type'], node['node_id'], node['name_string_id'],
                  f"img/{node['use_type']}/{node['picture_index']}.png", node['node_status'] != 'NotAvailable')
                 for node in load_json(f'{folder}data/trees/{civ.upper()}.json')['units_techs']
                 if node['use_type'] in TYPES]
        yield civ, meta['name_string_id'], f'img/Civs/{civ.lower()}.png', nodes


def ror_tree_nodes(folder):
    data = load_json(f'{folder}data/data.json')
    for civ, tree in sorted(data['techtrees'].items()):
        nodes = []
        for kind, group in (('Unit', 'units'), ('Tech', 'techs')):
            available = {str(item['id']) for item in tree[group]}
            nodes += [(kind, node_id, meta['LanguageNameId'], f'{folder}img/{group.capitalize()}/{node_id}.png',
                       node_id in available) for node_id, meta in data['data'][group].items()]
        yield civ, data['civ_names'][civ], f'{folder}img/Civs/{civ.lower()}.png', nodes


TREES = {'': ('', tree_nodes), 'chronicles_': ('chronicles/', tree_nodes), 'ror_': ('ror/', ror_tree_nodes)}


def main():
    stories = {}
    keys = {}
    for kind, pattern in TYPES.items():
        stories[kind], keys[kind] = read_stories(pattern)
    entities = {}
    used = set()
    missing = {}

    for prefix, (folder, read_nodes) in TREES.items():
        english = load_json(f'{folder}data/locales/en/strings.json')
        hebrew = load_json(f'{folder}data/locales/he/strings.json')
        owners = {}
        civ_count = 0

        def add(entity_id, kind, name_id, image, name=None):
            english_name = clean_name(english[str(name_id)])
            name = name or story_name(english_name)
            entity = {'name': clean_name(hebrew[str(name_id)]), 'english': english_name, 'image': image}
            if name not in keys[kind] and name.startswith('Elite '):
                name = name.removeprefix('Elite ')
                entity['elite'] = True
            if name not in keys[kind]:
                missing[f'{entity_id} ({name})'] = True
                return
            entity['story'] = keys[kind][name]
            used.add((kind, entity['story']))
            entities[entity_id] = entity

        for civ, name_id, civ_image, nodes in read_nodes(folder):
            civ_count += 1
            add(f'{prefix}Civ_{civ}', 'Civ', name_id, civ_image, civ)
            for kind, node_id, name_id, image, available in nodes:
                entity_id = f'{prefix}{kind}_{node_id}'
                if entity_id not in owners:
                    owners[entity_id] = []
                    add(entity_id, kind, name_id, image)
                if available and civ not in owners[entity_id]:
                    owners[entity_id].append(civ)

        for entity_id, civs in owners.items():
            if entity_id in entities and 0 < len(civs) <= MAX_LISTED_CIVS and len(civs) < civ_count:
                entities[entity_id]['civs'] = [f'{prefix}Civ_{civ}' for civ in civs]

    unused = [f'{kind} {key}' for kind in TYPES for key in stories[kind] if (kind, key) not in used]
    images = [entity['image'] for entity in entities.values() if not (ROOT / entity['image']).exists()]
    for label, items in (('Missing story', missing), ('Unused story', unused), ('Missing image', images)):
        for item in items:
            print(f'{label}: {item}', file=sys.stderr)

    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(json.dumps({'entities': entities, 'stories': stories}, ensure_ascii=False,
                                 separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'{len(entities)} pages, {sum(map(len, stories.values()))} stories')
    sys.exit(1 if missing or unused or images else 0)


if __name__ == '__main__':
    main()
