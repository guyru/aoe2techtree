/**
 * Shows the history page of the entity in the URL hash, e.g. history.html#Unit_8,
 * or a list of all pages if there is none. Entities of the other tech trees have a
 * prefix, e.g. #ror_Unit_4. The optional "from" parameter holds the ID of the
 * civilisation whose tech tree the reader came from, e.g. from=Civ_Britons.
 */
const KINDS = {
    Civ: {one: 'עם', many: 'עמים'},
    Unit: {one: 'יחידה', many: 'יחידות'},
    Tech: {one: 'טכנולוגיה', many: 'טכנולוגיות'},
};

let entities = {};
let stories = {};

function element(tag, properties = {}, ...children) {
    const result = Object.assign(document.createElement(tag), properties);
    result.append(...children);
    return result;
}

/** Split e.g. 'ror_Civ_Lac Viet' into the tree 'ror', the kind 'Civ' and the key 'Lac Viet'. */
function parseId(id) {
    const [, tree, kind, key] = id.match(/^(?:(chronicles|ror)_)?(Civ|Unit|Tech)_(.*)$/);
    return {tree: tree || '', kind, key};
}

function kindOf(id) {
    return parseId(id).kind;
}

function treeUrl(civId) {
    const {tree, key} = parseId(civId);
    return `${tree ? tree + '/' : ''}index.html#${key}`;
}

function tile(id) {
    const entity = entities[id];
    const image = element('img', {src: entity.image, alt: '', loading: 'lazy', width: 48, height: 48});
    return element('a', {className: 'tile', href: '#' + encodeURIComponent(id)}, image, element('span', {}, entity.name));
}

function tiles(title, ids) {
    if (ids.length === 0) return '';
    return element('section', {className: 'tiles'},
        element('h2', {}, title),
        element('div', {className: 'tile-grid'}, ...ids.map(tile)));
}

/** One entity for each story: elite and other duplicate units share a story. */
function distinctStories(ids) {
    const seen = new Set();
    return ids
        .sort((a, b) => Boolean(entities[a].elite) - Boolean(entities[b].elite))
        .filter(id => !seen.has(entities[id].story) && seen.add(entities[id].story))
        .sort((a, b) => entities[a].name.localeCompare(entities[b].name, 'he'));
}

function entitiesOfKind(kind) {
    return Object.keys(entities).filter(id => kindOf(id) === kind);
}

function relatedTiles(id) {
    if (kindOf(id) !== 'Civ') {
        return [tiles('למי יש את זה במשחק?', entities[id].civs || [])];
    }
    const unique = kind => distinctStories(entitiesOfKind(kind).filter(other => {
        const civs = entities[other].civs || [];
        return civs.length === 1 && civs[0] === id;
    }));
    return [tiles('היחידות המיוחדות שלהם', unique('Unit')), tiles('הטכנולוגיות המיוחדות שלהם', unique('Tech'))];
}

function showStory(id) {
    const entity = entities[id];
    const story = stories[kindOf(id)][entity.story];
    const heading = element('div', {className: 'heading'},
        element('img', {src: entity.image, alt: ''}),
        element('div', {},
            element('p', {className: 'kind'}, KINDS[kindOf(id)].one),
            element('h1', {}, entity.name),
            element('p', {className: 'english', lang: 'en', dir: 'ltr'}, entity.english)));
    const facts = element('dl', {},
        element('dt', {}, 'מתי?'), element('dd', {}, story.when),
        element('dt', {}, 'איפה?'), element('dd', {}, story.where));

    const article = element('article', {}, heading, facts);
    if (entity.elite) {
        article.append(element('p', {className: 'note'}, 'זאת הגרסה המשודרגת של היחידה, והסיפור של שתיהן זהה.'));
    }
    article.append(...story.text.map(text => element('p', {}, text)));
    for (const fact of story.facts) {
        article.append(element('aside', {}, element('h2', {}, 'הידעתם?'), element('p', {}, fact)));
    }
    document.getElementById('story').replaceChildren(article, ...relatedTiles(id));
    document.title = entity.name + ' – סיפורים מההיסטוריה';
}

/** Ignore vowel points and case, so that "קשת" also finds "קַשָּׁת". */
function searchKey(text) {
    return text.normalize('NFD').replace(/[\u0591-\u05C7]/g, '').toLowerCase();
}

function filterIndex() {
    const query = searchKey(document.getElementById('search').value.trim());
    let found = false;
    for (const section of document.querySelectorAll('#sections section')) {
        let visible = false;
        for (const link of section.querySelectorAll('.tile')) {
            const entity = entities[decodeURIComponent(link.hash.slice(1))];
            link.hidden = !searchKey(entity.name + ' ' + entity.english).includes(query);
            visible = visible || !link.hidden;
        }
        section.hidden = !visible;
        found = found || visible;
    }
    document.getElementById('no-results').hidden = found;
}

function show() {
    const id = decodeURIComponent(window.location.hash.slice(1));
    const isStory = Object.hasOwn(entities, id);
    document.getElementById('story').hidden = !isStory;
    document.getElementById('index').hidden = isStory;
    document.getElementById('index-link').hidden = !isStory;
    if (isStory) {
        showStory(id);
    } else {
        document.title = 'סיפורים מההיסטוריה – Age of Empires II';
    }

    const from = new URLSearchParams(window.location.search).get('from');
    const civId = isStory && kindOf(id) === 'Civ' ? id : from;
    document.getElementById('tree-link').href = Object.hasOwn(entities, civId) ? treeUrl(civId) : 'index.html';
    window.scrollTo(0, 0);
}

async function main() {
    const response = await fetch('data/history/he.json');
    ({entities, stories} = await response.json());
    document.getElementById('sections').append(
        ...Object.keys(KINDS).map(kind => tiles(KINDS[kind].many, distinctStories(entitiesOfKind(kind)))));
    document.getElementById('search').addEventListener('input', filterIndex);
    window.addEventListener('hashchange', show);
    show();
}

main();
