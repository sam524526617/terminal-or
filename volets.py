# -*- coding: utf-8 -*-
"""
VOLETS : troisième niveau de rangement, à l'intérieur d'une rubrique
====================================================================

Une rubrique longue est coupée en volets (Synthèse, Détail, Historique…) : on ne voit qu'un volet à la fois,
l'essentiel d'abord. Le volet ouvert est mémorisé et reste ouvert après une mise à jour de la page.
"""
from html import escape


def volets(ident, morceaux):
    """morceaux : liste de (titre, html). Les morceaux vides sont ignorés ; un seul morceau = pas de volets."""
    m = [(t, h) for t, h in morceaux if h]
    if not m:
        return ""
    if len(m) == 1:
        return m[0][1]
    boutons = "".join(f'<button type="button" role="tab" data-vl="{i}" aria-selected="{"true" if i == 0 else "false"}">{escape(t)}</button>'
                      for i, (t, _h) in enumerate(m))
    pans = "".join(f'<div class="vl-p" data-vl="{i}" role="tabpanel"{"" if i == 0 else " hidden"}>{h}</div>' for i, (_t, h) in enumerate(m))
    return f'<div class="vl" data-vl-id="{escape(ident)}"><div class="vl-b" role="tablist">{boutons}</div>{pans}</div>'


CSS = """
/* Volets à l'intérieur d'une rubrique */
.vl-b{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 18px;padding:4px;border:1px solid var(--line);border-radius:8px;background:rgba(255,255,255,.02);width:max-content;max-width:100%}
.vl-b button{border:0;border-radius:6px;background:none;color:var(--mute);font:600 12.5px var(--text);padding:8px 14px;cursor:pointer;white-space:nowrap}
.vl-b button:hover{color:var(--ink);background:rgba(126,166,214,.06)}
.vl-b button[aria-selected=true]{background:var(--brass);color:#05070a}
.vl-p[hidden]{display:none}
@media (max-width:720px){.vl-b{width:auto;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.vl-b button{padding:8px 11px}}
"""

JS = r"""
(function(){
var CLE = 'volets-or', M = {};
try { M = JSON.parse(localStorage.getItem(CLE) || '{}') || {}; } catch(e){ M = {}; }
function montrer(v, i){
  v.querySelectorAll(':scope>.vl-b>button').forEach(function(b){ b.setAttribute('aria-selected', b.getAttribute('data-vl') === i ? 'true' : 'false'); });
  var ok = false;
  v.querySelectorAll(':scope>.vl-p').forEach(function(p){ var on = p.getAttribute('data-vl') === i; p.hidden = !on; ok = ok || on; });
  if (!ok) montrer(v, '0');
}
function appliquer(){ document.querySelectorAll('.vl[data-vl-id]').forEach(function(v){ var i = M[v.getAttribute('data-vl-id')]; if (i) montrer(v, i); }); }
document.addEventListener('click', function(ev){
  var b = ev.target.closest('.vl-b>button'); if (!b) return;
  var v = b.closest('.vl'), i = b.getAttribute('data-vl');
  montrer(v, i); M[v.getAttribute('data-vl-id')] = i;
  try { localStorage.setItem(CLE, JSON.stringify(M)); } catch(e){}
});
appliquer();
document.addEventListener('terminal:maj', appliquer);
})();
"""
