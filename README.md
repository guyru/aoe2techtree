# aoe2techtree
The Age of Empires II Tech Tree in your web browser.

This is a Hebrew version of [aoe2techtree.net](https://aoe2techtree.net) for children: the tech trees are
translated and laid out right-to-left, and every civilization, unit and technology has a short page about its history
(`history.html`). All other languages of the original are still available.

Age of Empires II © Microsoft Corporation.
**aoe2techtree** was created under Microsoft's "[Game Content Usage Rules](https://www.xbox.com/en-us/developers/rules)" using assets from Age of Empires II,
and it is not endorsed by or affiliated with Microsoft.

## Development

To run the website locally, either open `index.html` in Firefox
or execute one of the following commands in this directory and
open [localhost:8000](http://localhost:8000) in any browser:

 - `php -S localhost:8000`
 - `python3 -m http.server`
 - `python2 -m SimpleHTTPServer`

### Hebrew texts

The game has no Hebrew localisation, so the Hebrew texts are generated. Do not edit the generated files; change the
sources and run the scripts from this directory:

| Source | Script | Output |
| --- | --- | --- |
| `scripts/hebrew/translations.json` | `scripts/generateHebrewStrings.py` | `data/locales/he/`, `chronicles/data/locales/he/`, `ror/data/locales/he/` |
| `scripts/hebrew/history/*.txt` | `scripts/generateHistoryPages.py` | `data/history/he.json` |

Both scripts list texts that are missing, e.g. after a game update. Labels that are hard-coded in the
JavaScript and HTML files are translated in `js/translations.js`.

## Used libraries

 - [svgjs](https://svgjs.dev/)

## Authors

[HSZemi](https://github.com/hszemi) - Original Author

[ides315](https://github.com/ides315) - Plugged in the Return of Rome tech tree
