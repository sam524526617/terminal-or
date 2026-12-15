# -*- coding: utf-8 -*-
"""
GRAPHIQUE MAISON : bougies de l'or avec tes tracés enregistrés
==============================================================

Le graphique TradingView intégré n'est pas relié à ton compte : ses tracés disparaissent. Celui-ci est dessiné par le
terminal lui-même (bibliothèque libre Lightweight Charts) à partir des bougies qu'il télécharge déjà (15 min sur
60 jours, 1 h sur un an, quotidien sur un an), au prix affiché par le terminal. Tes tracés (lignes horizontales,
lignes de tendance, rectangles de zone) sont enregistrés dans ce navigateur et restent après chaque rafraîchissement,
quelle que soit l'unité de temps.

Les bougies sont publiées à part (bougies.json) et rechargées à chaque rafraîchissement, sans toucher aux tracés.
"""
import json
import math

LWC = "https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"
FICHIER = "bougies.json"


def _serie(df, ajust, n=None):
    if df is None or getattr(df, "empty", True):
        return None
    d = df.tail(n) if n else df
    out = {"t": [], "o": [], "h": [], "l": [], "c": []}
    for ts, row in d.iterrows():
        try:
            vals = [float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])]
        except Exception:
            continue
        if any(math.isnan(v) for v in vals):
            continue
        out["t"].append(int(ts.timestamp()))
        for k, v in zip("ohlc", vals):
            out[k].append(round(v + ajust, 2))
    return out if out["t"] else None


def bougies_json(intra, ajust):
    """Bougies au prix affiché (future + ajustement), en temps UTC (secondes)."""
    if not intra:
        return None
    jb = intra.get("jours")
    if jb is not None and not jb.empty:
        jb = jb.copy()
        idx = jb.index
        jb.index = idx.tz_localize("UTC") if getattr(idx, "tz", None) is None else idx
    d = {"m15": _serie(intra.get("barres"), ajust), "h1": _serie(intra.get("heures"), ajust, 6500),
         "d1": _serie(jb, ajust)}
    if not any(d.values()):
        return None
    return json.dumps(d, separators=(",", ":"))


def bloc():
    outils = (("curseur", "Curseur", "Déplacer le graphique"), ("hor", "Horizontale", "Un clic : ligne de prix"),
              ("ten", "Tendance", "Deux clics : ligne de tendance"), ("rect", "Zone", "Deux clics : rectangle de zone"),
              ("gom", "Gomme", "Clic sur un tracé pour l'effacer"))
    bt = "".join(f'<button type="button" data-outil="{k}" title="{t}"{" class=on" if k == "curseur" else ""}>{l}</button>'
                 for k, l, t in outils)
    ut = "".join(f'<button type="button" data-ut="{k}"{" class=on" if k == "m15" else ""}>{l}</button>'
                 for k, l in (("m15", "15 min"), ("h1", "1 h"), ("h4", "4 h"), ("d1", "Jour")))
    return (
        '<section class="ps-carte gm" id="gm" aria-label="Graphique maison avec tes tracés">'
        '<div class="ps-tete"><span class="k">Graphique maison · tes tracés restent</span>'
        '<span class="ps-mini">prix affiché par le terminal · bougies Yahoo (future corrigé) · mis à jour à chaque rafraîchissement</span></div>'
        f'<div class="gm-barre"><div class="gm-grp" role="group" aria-label="Unité de temps">{ut}</div>'
        f'<div class="gm-grp" role="group" aria-label="Outils de tracé">{bt}</div>'
        '<div class="gm-grp"><button type="button" id="gm-annuler">Annuler</button><button type="button" id="gm-vider">Tout effacer</button></div>'
        '<span class="gm-info" id="gm-info" role="status"></span></div>'
        '<div class="gm-box" id="gm-box"><svg class="gm-svg" id="gm-svg"></svg><p class="gm-vide" id="gm-vide">Chargement des bougies…</p></div>'
        '<p class="ps-tvnote">Tracés enregistrés dans ce navigateur (ils sont communs aux quatre unités de temps). '
        'Les prix suivent le cours affiché par le terminal : un écart de quelques dixièmes avec ton broker est possible.</p>'
        f'<script src="{LWC}" defer></script></section>')


CSS = """
/* Graphique maison */
.gm-barre{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin:4px 0 10px}
.gm-grp{display:flex;gap:4px;flex-wrap:wrap}
.gm-grp button{font-size:12.5px;padding:5px 10px}
.gm-grp button.on{background:var(--brass);color:#000;border-color:var(--brass)}
.gm-info{font-size:12px;color:var(--mute)}
.gm-box{position:relative;height:520px;border:1px solid var(--line);border-radius:8px;overflow:hidden;background:#10141b}
.gm-box.dessin{cursor:crosshair}
.gm-svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:3}
.gm-vide{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--mute);margin:0;font-size:13px}
.gm-vide[hidden]{display:none}
@media (max-width:640px){.gm-box{height:400px}}
"""

JS = r"""
(function(){
var box = document.getElementById('gm-box'); if (!box) return;
var svg = document.getElementById('gm-svg'), info = document.getElementById('gm-info'), vide = document.getElementById('gm-vide');
var CLE = 'traces-or', UT_CLE = 'traces-or-ut';
var A_CADRER = null, D = null, ut = 'm15', outil = 'curseur', attente = null, survol = null, chart = null, serie = null, T = [], PL = [];
try { ut = localStorage.getItem(UT_CLE) || 'm15'; } catch(e){}
function chargerT(){ try { var v = JSON.parse(localStorage.getItem(CLE) || '[]'); return Array.isArray(v) ? v : []; } catch(e){ return []; } }
function sauverT(){ try { localStorage.setItem(CLE, JSON.stringify(T)); } catch(e){} }
T = chargerT();
var dec = function(ts){ return -new Date(ts * 1000).getTimezoneOffset() * 60; };   // affichage à l'heure locale
function barres(){
  if (!D) return [];
  var k = ut === 'h4' ? 'h1' : ut, s = D[k]; if (!s) return [];
  var out = [];
  for (var i = 0; i < s.t.length; i++){
    var b = {time: s.t[i], open: s.o[i], high: s.h[i], low: s.l[i], close: s.c[i]};
    if (ut === 'h4'){
      var g = Math.floor(s.t[i] / 14400) * 14400, d = out[out.length - 1];
      if (d && d._g === g){ d.high = Math.max(d.high, b.high); d.low = Math.min(d.low, b.low); d.close = b.close; continue; }
      b._g = g; b.time = g;
    }
    out.push(b);
  }
  return out;
}
var TEMPS = [];      // temps réels (UTC) des bougies affichées, pour placer les tracés quelle que soit l'unité
function xDe(t){
  var n = TEMPS.length; if (!n || !chart) return null;
  var lo = 0, hi = n - 1, lg;
  if (t <= TEMPS[0]) lg = (t - TEMPS[0]) / ((TEMPS[1] - TEMPS[0]) || 1);
  else if (t >= TEMPS[n - 1]) lg = n - 1 + (t - TEMPS[n - 1]) / ((TEMPS[n - 1] - TEMPS[n - 2]) || 1);
  else { while (hi - lo > 1){ var m = (lo + hi) >> 1; if (TEMPS[m] <= t) lo = m; else hi = m; } lg = lo + (t - TEMPS[lo]) / (TEMPS[hi] - TEMPS[lo]); }
  // repère linéaire à partir de deux bougies visibles (marche aussi hors de l'écran et entre deux bougies)
  var ts = chart.timeScale(), r = ts.getVisibleLogicalRange(); if (!r) return null;
  var a = Math.max(0, Math.min(n - 1, Math.ceil(r.from))), z = Math.max(0, Math.min(n - 1, Math.floor(r.to)));
  if (z <= a){ a = Math.max(0, z - 1); z = Math.min(n - 1, a + 1); }
  var xa = ts.logicalToCoordinate(a), xz = ts.logicalToCoordinate(z);
  if (xa == null || xz == null || z === a) return null;
  return xa + (lg - a) * (xz - xa) / (z - a);
}
function tDe(x){
  var lg = chart.timeScale().coordinateToLogical(x), n = TEMPS.length; if (lg == null || !n) return null;
  var i = Math.floor(lg), f = lg - i;
  if (i < 0) return TEMPS[0] + lg * ((TEMPS[1] - TEMPS[0]) || 60);
  if (i >= n - 1) return TEMPS[n - 1] + (lg - (n - 1)) * ((TEMPS[n - 1] - TEMPS[n - 2]) || 60);
  return TEMPS[i] + f * (TEMPS[i + 1] - TEMPS[i]);
}
function yDe(p){ return serie ? serie.priceToCoordinate(p) : null; }
function couleur(x){ return x.c || '#e0b84f'; }
function dessiner(){
  if (!chart) return;
  var w = box.clientWidth, h = box.clientHeight, s = '';
  svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
  PL.forEach(function(l){ serie.removePriceLine(l); }); PL = [];
  var liste = T.slice(); if (attente && survol) liste.push({type: attente.type, t1: attente.t, p1: attente.p, t2: survol.t, p2: survol.p, apercu: 1});
  liste.forEach(function(x, i){
    if (x.type === 'hor'){
      if (!x.apercu) PL.push(serie.createPriceLine({price: x.p1, color: couleur(x), lineWidth: 1, lineStyle: 0, axisLabelVisible: true, title: ''}));
      return;
    }
    var x1 = xDe(x.t1), x2 = xDe(x.t2), y1 = yDe(x.p1), y2 = yDe(x.p2);
    if ([x1, x2, y1, y2].some(function(v){ return v == null; })) return;
    var op = x.apercu ? ' stroke-dasharray="4 3" opacity=".8"' : '';
    if (x.type === 'ten') s += '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + couleur(x) + '" stroke-width="1.6"' + op + '/>';
    if (x.type === 'rect') s += '<rect x="' + Math.min(x1, x2) + '" y="' + Math.min(y1, y2) + '" width="' + Math.abs(x2 - x1) + '" height="' + Math.abs(y2 - y1) +
      '" fill="rgba(255,255,255,.13)" stroke="rgba(255,255,255,.75)" stroke-width="1"' + op + '/>';
  });
  svg.innerHTML = s;
}
function distance(x, px, py){
  if (x.type === 'hor'){ var y = yDe(x.p1); return y == null ? 1e9 : Math.abs(py - y); }
  var x1 = xDe(x.t1), x2 = xDe(x.t2), y1 = yDe(x.p1), y2 = yDe(x.p2);
  if ([x1, x2, y1, y2].some(function(v){ return v == null; })) return 1e9;
  if (x.type === 'rect'){
    var dx = Math.max(Math.min(x1, x2) - px, 0, px - Math.max(x1, x2)), dy = Math.max(Math.min(y1, y2) - py, 0, py - Math.max(y1, y2));
    return Math.hypot(dx, dy);
  }
  var L = Math.hypot(x2 - x1, y2 - y1) || 1, u = Math.max(0, Math.min(1, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / (L * L)));
  return Math.hypot(px - (x1 + u * (x2 - x1)), py - (y1 + u * (y2 - y1)));
}
function dire(t){ if (info) info.textContent = t; }
function choisirOutil(o){
  outil = o; attente = null; survol = null;
  box.classList.toggle('dessin', o !== 'curseur');
  document.querySelectorAll('#gm [data-outil]').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-outil') === o); });
  if (chart) chart.applyOptions({handleScroll: o === 'curseur', handleScale: o === 'curseur'});
  dire({curseur: '', hor: 'Clique au prix voulu.', ten: 'Clique le premier point.', rect: 'Clique un premier coin.', gom: 'Clique sur un tracé pour l’effacer.'}[o]);
  dessiner();
}
function point(param){
  if (!param.point) return null;
  var t = tDe(param.point.x), p = serie.coordinateToPrice(param.point.y);
  return (t == null || p == null) ? null : {t: Math.round(t), p: Math.round(p * 100) / 100};
}
function creer(){
  var L = window.LightweightCharts; if (!L || chart) return;
  chart = L.createChart(box, {autoSize: true, layout: {background: {color: '#10141b'}, textColor: '#9aa4b2', fontFamily: 'inherit'},
    grid: {vertLines: {color: 'rgba(35,43,54,.6)'}, horzLines: {color: 'rgba(35,43,54,.6)'}},
    rightPriceScale: {borderColor: '#232b36'}, timeScale: {borderColor: '#232b36', timeVisible: true, secondsVisible: false, rightOffset: 6},
    crosshair: {mode: 0}, localization: {locale: 'fr-FR', priceFormatter: function(p){ return p.toLocaleString('fr-FR', {minimumFractionDigits: 2, maximumFractionDigits: 2}); }}});
  serie = chart.addCandlestickSeries({upColor: '#3ecf8e', downColor: '#f0616d', wickUpColor: '#3ecf8e', wickDownColor: '#f0616d', borderVisible: false});
  chart.timeScale().subscribeVisibleLogicalRangeChange(dessiner);
  chart.subscribeCrosshairMove(function(param){ if (attente){ survol = point(param); dessiner(); } });
  chart.subscribeClick(function(param){
    if (outil === 'curseur') return;
    var q = point(param); if (!q) return;
    if (outil === 'gom'){
      var best = null; T.forEach(function(x, i){ var d = distance(x, param.point.x, param.point.y); if (d < 9 && (!best || d < best.d)) best = {d: d, i: i}; });
      if (best){ T.splice(best.i, 1); sauverT(); dessiner(); dire('Tracé effacé.'); } else dire('Aucun tracé à cet endroit.');
      return;
    }
    if (outil === 'hor'){ T.push({type: 'hor', p1: q.p}); sauverT(); dessiner(); dire('Ligne à ' + q.p.toLocaleString('fr-FR') + ' enregistrée.'); return; }
    if (!attente){ attente = {type: outil, t: q.t, p: q.p}; dire('Clique le second point.'); return; }
    T.push({type: attente.type, t1: attente.t, p1: attente.p, t2: q.t, p2: q.p}); attente = null; survol = null; sauverT(); dessiner();
    dire('Tracé enregistré.');
  });
  // onglet caché au chargement : le graphique n'a pas de largeur, on cadre les dernières bougies quand il apparaît
  new ResizeObserver(function(){ requestAnimationFrame(function(){ if (A_CADRER && box.clientWidth > 0){ A_CADRER(); A_CADRER = null; } dessiner(); }); }).observe(box);
  afficher(true);
  choisirOutil(outil);
}
function afficher(recadrer){
  if (!chart || !D) return;
  var b = barres();
  TEMPS = b.map(function(x){ return x.time; });
  serie.setData(b.map(function(x){ return {time: x.time + dec(x.time), open: x.open, high: x.high, low: x.low, close: x.close}; }));
  vide.hidden = b.length > 0; if (!b.length) vide.textContent = 'Pas de bougies pour cette unité de temps.';
  if (recadrer){ var n = b.length; A_CADRER = function(){ chart.timeScale().setVisibleLogicalRange({from: Math.max(0, n - 160), to: n + 6}); };
    if (box.clientWidth > 0){ A_CADRER(); requestAnimationFrame(function(){ if (A_CADRER){ A_CADRER(); A_CADRER = null; } dessiner(); }); } }
  document.querySelectorAll('#gm [data-ut]').forEach(function(x){ x.classList.toggle('on', x.getAttribute('data-ut') === ut); });
  dessiner();
}
function charger(){
  return fetch('bougies.json', {cache: 'no-store'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){
    if (!j){ vide.textContent = 'Bougies indisponibles pour le moment.'; return; }
    var premier = !D; D = j;
    if (window.LightweightCharts){ if (!chart) creer(); else afficher(premier); }
  }).catch(function(){ vide.textContent = 'Bougies indisponibles (ouvre la page depuis le site, pas en fichier local).'; });
}
document.addEventListener('click', function(ev){
  var b = ev.target.closest && ev.target.closest('#gm button'); if (!b) return;
  if (b.hasAttribute('data-ut')){ ut = b.getAttribute('data-ut'); try { localStorage.setItem(UT_CLE, ut); } catch(e){} afficher(true); return; }
  if (b.hasAttribute('data-outil')){ choisirOutil(b.getAttribute('data-outil')); return; }
  if (b.id === 'gm-annuler'){ if (attente){ attente = null; survol = null; } else T.pop(); sauverT(); dessiner(); dire('Dernier tracé annulé.'); }
  if (b.id === 'gm-vider'){
    if (b.getAttribute('data-sur') !== '1'){ b.setAttribute('data-sur', '1'); b.textContent = 'Confirmer'; setTimeout(function(){ b.removeAttribute('data-sur'); b.textContent = 'Tout effacer'; }, 4000); return; }
    T = []; sauverT(); dessiner(); b.removeAttribute('data-sur'); b.textContent = 'Tout effacer'; dire('Tous les tracés sont effacés.');
  }
});
document.addEventListener('keydown', function(ev){ if (ev.key === 'Escape' && attente){ attente = null; survol = null; dessiner(); dire('Tracé abandonné.'); } });
window.addEventListener('storage', function(e){ if (e.key === CLE){ T = chargerT(); dessiner(); } });
function pret(){ if (window.LightweightCharts){ if (D && !chart) creer(); } else setTimeout(pret, 300); }
charger(); pret();
var min = 15;
setInterval(charger, min * 60000);
})();
"""
