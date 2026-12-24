#!/usr/bin/env python3
"""Build the Hebrew strings.json of the three tech trees from the English strings.

The game has no official Hebrew localisation. The English help texts are
highly repetitive, so they are split into fragments, and every fragment is
looked up in scripts/hebrew/translations.json. Fragments without a
translation are left in English and listed on stderr.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS = json.loads((ROOT / 'scripts/hebrew/translations.json').read_text(encoding='utf-8'))
NAMES = TRANSLATIONS['names']
CLASSES = TRANSLATIONS['classes']
UPGRADES = TRANSLATIONS['upgrades']
FRAGMENTS = TRANSLATIONS['fragments']

SENTENCE_SPLIT = re.compile(r'(?<=[a-z0-9)%])\. (?=[A-Z<])')
LINE_SPLIT = re.compile(r'<br>\s*\n?|\n')
VERBS = {'Create': 'אימון', 'Train': 'אימון', 'Build': 'בנייה', 'Research': 'מחקר', 'Upgrade to': 'שדרוג ל־', 'Advance to': 'מעבר אל',
         'Change Current Policy to': 'החלפת המדיניות ל'}
RESOURCES = {'F': 'מזון', 'W': 'עץ', 'G': 'זהב', 'S': 'אבן'}
COST_NOTES = {
    '(‹cost›)': '(‹cost›)',
    '(‹cost›; two Dark Age buildings)': '(‹cost›; שני מבנים מעידן החושך)',
    '(‹cost›; two Feudal Age buildings)': '(‹cost›; שני מבנים מהעידן הפאודלי)',
    '(‹cost›; two Castle Age buildings or a Castle/Krepost)':
        '(‹cost›; שני מבנים מעידן הטירות או טירה/קרפוסט)',
    '(‹cost›; two Archaic Age buildings)': '(‹cost›; שני מבנים מהעידן הארכאי)',
    '(‹cost›; two Civic Age buildings)': '(‹cost›; שני מבנים מעידן האזרח)',
    '(‹cost›; two Classical Age buildings or a Fort)': '(‹cost›; שני מבנים מהעידן הקלאסי או מבצר)',
    '(‹cost›; two Stone Age buildings)': '(‹cost›; שני מבנים מתקופת האבן)',
    '(‹cost›; two Tool Age buildings)': '(‹cost›; שני מבנים מתקופת הכלים)',
    '(‹cost›; two Bronze Age buildings)': '(‹cost›; שני מבנים מתקופת הברונזה)',
    '(Cost: ‹static_cost=Gold,200› per enemy Villager for Spies/‹static_cost=Gold,400› per use for Treason)':
        '(מחיר: ‹static_cost=Gold,200› לכל כפרי אויב עבור ריגול/‹static_cost=Gold,400› לכל שימוש בבגידה)',
}

missing = set()


def clean_name(text):
    return re.sub(r'\s+', ' ', re.sub(r'<br>|\n', ' ', text)).strip()


def isolate_numbers(text):
    """Keep signs, slashes and percent signs in place inside right-to-left text."""
    return re.sub(r'[+-]\d[\d,.]*%?(?:/[+-]?\d+%?)*', lambda m: f'\u2066{m[0]}\u2069', text)


def expand_armor(text):
    return re.sub(r'@(\d)(\d)', r'+\1 שריון מגע ו־+\2 שריון חצים', text)


def finish(text):
    return isolate_numbers(expand_armor(text))


def fragment(text):
    key = text if text.endswith('</i>') else text.rstrip('. ')
    if key in FRAGMENTS:
        return FRAGMENTS[key]
    missing.add(key)
    return key


def sentences(line):
    parts = SENTENCE_SPLIT.split(line)
    out = ''
    for index, part in enumerate(parts):
        translated = fragment(part)
        out += translated
        if index < len(parts) - 1:
            out += ' ' if re.search(r'\bvs\.?$', part) else '. '
    if line.rstrip().endswith('.') and not out.endswith('>'):
        out += '.'
    return out


def name(text):
    key = clean_name(text)
    if key not in NAMES:
        missing.add(key)
    return NAMES.get(key, key)


def upgrades(body):
    groups = []
    for group in re.split(r';|(?<=\)),', body):
        match = re.match(r'\s*(.*?)\s*(?:\(([^()]*)\)|(at \w+))$', group)
        if match:
            terms, place = match[1], (match[2] or match[3]).replace('at ', '')
        else:
            terms, place = group.strip(), None
        translated = []
        for term in terms.split(','):
            term = term.strip().removeprefix('Upgrades: ')
            if not term:
                continue
            price = re.match(r'(.*?) ?(\d+)([FWGS])$', term)
            amount = f'{price[2]} {RESOURCES[price[3]]}' if price else ''
            term = price[1] if price else term
            if not term:
                translated.append(amount)
            elif term.startswith('to '):
                translated.append('שדרוג ל' + name(term[3:]) + (f': {amount}' if amount else ''))
            else:
                if term not in UPGRADES:
                    missing.add(term)
                translated.append(UPGRADES.get(term, term))
        if translated:
            groups.append(', '.join(translated) + (f' ({name(place)})' if place else ''))
        elif place:
            groups.append(name(place))
    return '<i>שיפורים: ' + '; '.join(groups) + '.</i>'


def cost_note(text):
    if text not in COST_NOTES:
        missing.add(text)
    return COST_NOTES.get(text, text)


def fix_markup(text):
    """Repair mistakes in the English RoR texts."""
    text = re.sub(r'</b> <br>\n</i>(Upgrades: .*?)‹i›', r'</b></i><br>\n<i>\1</i>', text)
    return text.replace('Govenment', 'Government')


def help_text(text):
    lines = [line.strip() for line in LINE_SPLIT.split(fix_markup(text))]
    heading = re.match(r'(.*?) <b>(.*?)</?b>\s*(.*)$', lines[0])
    verb = VERBS[heading[1]]
    joiner = '' if verb.endswith(('־', ' ל')) else ' '
    out = [f'{verb}{joiner}<b>{name(heading[2])}</b> {cost_note(heading[3])}']
    for line in lines[1:]:
        if not line:
            continue
        match = re.match(r'(?:<i>)?Upgrades: (.*?)\.?\s*(?:</i>(.*))?$', line)
        if match:
            out.append(upgrades(match[1]) + (match[2] or ''))
        elif line.startswith('‹'):
            out.append(line)
        else:
            out.append(sentences(line))
    # A space is needed because the web page drops the line breaks.
    return ' <br>\n'.join(out)


def classed_units(line):
    """Translate 'Longbowman (Foot Archer), …'."""
    items = re.findall(r'([^(),][^(),]*) \(([^()]*)\)(?:, |$)', line)
    if not items or any(clean_name(n) not in NAMES or c not in CLASSES for n, c in items):
        return None
    return ', '.join(f'{name(n)} ({CLASSES[c]})' for n, c in items)


def civ_line(line):
    if not line or line in FRAGMENTS:
        return FRAGMENTS.get(line, '')
    units = classed_units(line)
    if units:
        return units
    tech = re.match(r'• (.*?) \((.*)\)$', line)
    if tech and tech[1] in NAMES:
        return f'• {NAMES[tech[1]]} ({sentences(tech[2])})'
    missing.add(line)
    return line


def civ_text(text):
    text = re.sub(r'/<br>\s*\n', '/\n', text)
    out = ''
    for line in re.split(r'<br>\s*\n?', text):
        out += ''.join(civ_line(part.strip()) for part in line.split('\n')) + '<br>\n'
    return out.removesuffix('<br>\n')


def tile_name(text):
    """Break long names onto two lines so that they fit into a tile."""
    if len(text) <= 10 or ' ' not in text:
        return text
    middle = len(text) / 2
    split = min((m.start() for m in re.finditer(' ', text)), key=lambda i: abs(i - middle))
    return text[:split] + '<br>\n' + text[split + 1:]


def translate(text, on_tile):
    if not text:
        return text
    if re.match(r'(' + '|'.join(VERBS) + ') <b>', text):
        return finish(help_text(text))
    if '<b>' in text:
        return finish(civ_text(text))
    return tile_name(name(text)) if on_tile else name(text)


def build(data_dir):
    english = json.loads((data_dir / 'locales/en/strings.json').read_text(encoding='utf-8'))
    data = json.loads((data_dir / 'data.json').read_text(encoding='utf-8'))
    not_on_tiles = set(data['tech_tree_strings'].values())
    for age_names in data['age_names'].values():
        not_on_tiles.update([age_names] if isinstance(age_names, str) else age_names)
    hebrew = {key: translate(value, key not in not_on_tiles) for key, value in english.items()}
    target = data_dir / 'locales/he/strings.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(hebrew, ensure_ascii=False, indent=4) + '\n', encoding='utf-8')


def main():
    for data_dir in ('data', 'chronicles/data', 'ror/data'):
        build(ROOT / data_dir)
    for text in sorted(missing):
        print('Missing translation:', repr(text), file=sys.stderr)
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
