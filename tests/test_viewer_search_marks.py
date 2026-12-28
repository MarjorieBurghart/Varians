# -*- coding: utf-8 -*-
"""« Ignorer les diacritiques » dans la recherche du viewer web (V0.9.4.8).

Case « à=a » à côté de u/v, i/j et c/t : ``VariansFullText.normalize``
compare alors les textes décomposés (NFKD, qui ramène aussi les formes
pleine chasse et demi-chasse) sans leurs signes diacritiques ni le tatwil,
comme ``text_search`` dans Varians. L'occurrence surlignée garde les signes
qui suivent sa dernière lettre. Exécuté par Node.js (ignoré sans lui)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import script_samples as samples
from web_viewer.generator import make_html

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("fr", "en", "de", "ja", "cs", "it", "ru")


def test_the_viewer_search_can_ignore_diacritics():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js indisponible")
    module = json.dumps(str(ROOT / "web_viewer" / "fulltext_search.js"))
    text = json.dumps(f"Une Église ; {samples.ARABIC_VOCALISED} ; ｶﾀｶﾅ ; ＡＢＣ")
    vowelled = json.dumps("الشَّيْخُ")
    js = f'''const s=require({module});
const text={text};
const idx=s.makeIndex([{{type:'p',segments:[{{kind:'text',text}}]}}]);
const piece=(q,o)=>{{const h=s.find(idx,q,o);if(h.length!==1)throw Error(q+' : '+h.length);
  const p=h[0].pieces[0];return text.slice(p.start,p.end)}};
if(s.find(idx,'eglise',{{}}).length)throw Error('sans option');
if(piece('eglise',{{marks:true}})!=='Église')throw Error('accent');
if(piece('الشيخ',{{marks:true}})!=={vowelled})throw Error('voyelles : '+piece('الشيخ',{{marks:true}}));
if(piece('カタカナ',{{marks:true}})!=='ｶﾀｶﾅ')throw Error('demi-chasse');
if(piece('abc',{{marks:true}})!=='ＡＢＣ')throw Error('pleine chasse');
if(piece('eglise',{{marks:true,medieval:true,uv:true}})!=='Église')throw Error('avec u/v');
'''
    run = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=15)
    assert run.returncode == 0, run.stderr


def test_the_option_is_next_to_the_medieval_spellings():
    sample = {"meta": {"title": "Démo", "has_images": False, "line_sync": False},
              "witnesses": [], "document": {"blocks": []},
              "i18n": {"default": "fr", "fallback": "en", "catalogs": {"fr": {}}, "languages": []}}
    html = make_html(sample)
    assert re.search(r'<input id="searchCT" type="checkbox">c/t</label><label class="search-option" '
                     r'id="searchMarksOption"><input id="searchMarks" type="checkbox">à=a</label>', html)
    assert "marks:$('searchMarks').checked" in html
    assert "'searchMarks']" in html and "$('searchMarksOption').title=t('viewer.search.marks')" in html


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_option_is_explained_in_every_language(language):
    catalog = (ROOT / "i18n" / f"{language}.xml").read_text(encoding="utf-8")
    assert re.search(r'<string key="viewer\.search\.marks">[^<]*ＡＢＣ[^<]*</string>', catalog)
