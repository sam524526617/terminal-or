# -*- coding: utf-8 -*-
"""Styles partagés des cartes (ps-*). L'ancien écran « poste » a été remplacé par ecran.py."""

CSS = """
/* Poste de pilotage : le premier écran */
.ps{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) minmax(0,1fr) minmax(0,1fr);gap:12px;margin:0 0 12px;align-items:start}
.ps-prix{display:flex;align-items:baseline;gap:10px} .ps-prix b{font:700 26px var(--mono);letter-spacing:-.02em} .ps-prix span{font:600 13px var(--mono)}
.ps-range{display:flex;align-items:center;gap:8px;margin:8px 0 2px;font:500 11.5px var(--mono);color:var(--mute)}
.ps-rb{flex:1;position:relative;height:6px;border-radius:3px;background:linear-gradient(90deg,rgba(255,90,95,.45),#3a3a42,rgba(47,210,125,.45))}
.ps-rb i{position:absolute;top:-4px;width:3px;height:14px;margin-left:-1px;background:var(--ink);border-radius:1px}
.ps-ses,.ps-agt{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:6px}
.ps-ses td,.ps-agt td{padding:4px 0;border-bottom:1px solid var(--band2)} .ps-ses td.num,.ps-agt td.num{text-align:right;font-family:var(--mono)}
.ps-ses tr.ps-cours td:first-child{color:var(--brass)}
.ps-ag{margin-top:10px;padding-top:8px;border-top:1px solid var(--line)} .ps-ag .k{display:block}
.ps-agt td:nth-child(2){padding-left:8px} .ps-agt tr.ps-ag-passe td{color:var(--mute)}
.ps-imp{display:inline-block;width:7px;height:7px;border-radius:50%;background:#55555e;margin-right:6px;vertical-align:1px} .ps-imp.fort{background:var(--amber)}
#tab-accueil{padding-top:12px} #tab-accueil>div>.ps:first-child,#tab-accueil .ps{margin-top:0}
.ps-col{display:flex;flex-direction:column;gap:12px;min-width:0}
.ps-carte{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0}
.ps-tete{display:flex;align-items:center;gap:8px;justify-content:space-between;margin-bottom:8px}
.ps-tete .k{margin-right:auto}
.ps-maj,.ps-mini{font-size:12px;color:var(--mute)}
p.ps-mini{margin:6px 0 0}
.ps-demo{font:700 10.5px var(--text);letter-spacing:.05em;color:var(--amber);border:1px solid rgba(214,190,120,.5);border-radius:4px;padding:2px 7px;cursor:help}
.ps-dec{display:flex;flex-direction:column;gap:10px}
.ps-dec.ps-achat{border-color:rgba(52,195,143,.55);background:linear-gradient(180deg,rgba(52,195,143,.10),var(--panel) 55%)}
.ps-dec.ps-vente{border-color:rgba(240,97,109,.55);background:linear-gradient(180deg,rgba(240,97,109,.10),var(--panel) 55%)}
.ps-verdict{display:flex;align-items:center;gap:14px}
.ps-verdict>b{font:800 54px/1 var(--text);letter-spacing:-.03em}
.ps-achat .ps-verdict>b,.ps-achat .ps-note{color:var(--up)} .ps-vente .ps-verdict>b,.ps-vente .ps-note{color:var(--down)}
.ps-rien .ps-verdict>b{color:var(--steel)}
.ps-prep-a .ps-verdict>b{color:var(--up)} .ps-prep-v .ps-verdict>b{color:var(--down)}
.ps-prep-a .ps-verdict>b,.ps-prep-v .ps-verdict>b{font-size:40px;opacity:.85}
.ps-dec.ps-prep-a{border-color:rgba(47,210,125,.35)} .ps-dec.ps-prep-v{border-color:rgba(255,90,95,.35)}
.ps-prep{display:block;font:700 13px var(--text);letter-spacing:.12em;text-transform:uppercase;color:var(--ink);margin-top:6px}
.ps-sous{margin:0;font-size:14px;line-height:1.5}
.ps-etapes ol{margin:4px 0 0;padding-left:18px;font-size:14px;line-height:1.5;display:flex;flex-direction:column;gap:3px}
.ps-jauge{display:flex;align-items:center;gap:4px;margin-bottom:6px}
.ps-jauge i{width:26px;height:6px;border-radius:3px;background:var(--band2)} .ps-jauge i.on{background:var(--brass)}
.ps-jauge span{font:600 12px var(--mono);color:var(--mute);margin-left:6px}
.ps-freq{margin:0;font-size:12.5px;color:var(--mute);line-height:1.45}
.ps-avert{margin:0;padding:8px 10px;border-radius:8px;border:1px solid rgba(255,90,95,.55);background:rgba(255,90,95,.09);color:var(--down);
  font-size:13px;font-weight:600;line-height:1.45}
.ps-verrou{padding:9px 11px;border-radius:8px;border:1px solid var(--down);background:rgba(255,90,95,.12);color:var(--down);
  font:700 13px/1.45 var(--text)}
.ps-verrou[hidden]{display:none}
.ps-verrou small{display:block;font-weight:500;color:var(--ink);margin-top:2px}
.ps-verdict div{display:flex;flex-direction:column;gap:3px}
.ps-verdict small{font-size:13px;color:var(--ink)}
.ps-note{align-self:flex-start;font:700 11px var(--text);border:1px solid currentColor;border-radius:5px;padding:2px 8px;color:var(--mute)}
.ps-pourquoi{margin:0;font-size:14px;line-height:1.5} .ps-pourquoi .k{display:block;margin-bottom:2px}
.ps-deb ol{margin:4px 0 0;padding-left:18px;font-size:14px;line-height:1.5;display:flex;flex-direction:column;gap:3px}
.ps-ticket{width:100%;border-collapse:collapse}
.ps-ticket td{padding:6px 0;border-bottom:1px solid var(--band2);font-size:13.5px;color:var(--mute)}
.ps-ticket td.num{text-align:right;color:var(--ink);font-weight:600;font-size:14.5px}
.ps-ticket td.num em{font-style:normal;color:var(--mute);font-weight:500;font-size:12px}
.ps-ticket td.brass{color:var(--brass)} .ps-ticket td.up{color:var(--up)} .ps-ticket td.down{color:var(--down)}
.ps-dist,.ps-inval{margin:0;font-size:12.5px;color:var(--mute)}
.ps-copier{min-height:42px;border:0;border-radius:8px;font:700 14px var(--text);color:#0b0e13}
.ps-copier.ps-achat{background:var(--up)} .ps-copier.ps-vente{background:var(--down)}
.ps-jour{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding-top:10px;border-top:1px solid var(--line)}
.ps-jour div{display:flex;flex-direction:column;gap:2px} .ps-jour b{font:600 14px var(--text);font-variant-numeric:tabular-nums}
.ps-cpt{font:600 12.5px var(--text);color:var(--mute)}
.ps-filtres{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
.ps-filtres li{display:grid;grid-template-columns:20px 92px minmax(0,1fr);gap:8px;align-items:center;font-size:13px}
.ps-filtres i{font-style:normal;width:20px;height:20px;border-radius:5px;display:flex;align-items:center;justify-content:center;font:700 11px var(--text)}
.ps-filtres b{font-weight:600}
.ps-filtres span{color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ps-ok i{color:var(--up);background:rgba(52,195,143,.15)} .ps-ko i{color:var(--down);background:rgba(240,97,109,.17)} .ps-ko b{color:var(--down)}
.ps-wait i{color:var(--mute);background:rgba(141,151,168,.15)} .ps-wait b{color:var(--mute)}
.ps-tfs{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}
.ps-tf{display:flex;flex-direction:column;align-items:center;gap:2px;padding:7px 0;border-radius:8px;background:var(--band)}
.ps-tf span{font:600 11px var(--text);color:var(--mute)} .ps-tf b{font-size:17px}
.ps-tf.up b{color:var(--up)} .ps-tf.down b{color:var(--down)} .ps-tf.flat b{color:var(--mute)}
.ps-fv{font:800 15px var(--text);letter-spacing:.02em} .ps-fv.flat{color:var(--steel)}
.ps-effet{margin:0 0 8px;font-size:13px}
.ps-comps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
.ps-comps div{background:var(--band);border-radius:8px;padding:6px 8px;display:flex;flex-direction:column}
.ps-comps span{font-size:11.5px;color:var(--mute)} .ps-comps b{font:600 14px var(--text);font-variant-numeric:tabular-nums}
.ps-comps .up b{color:var(--up)} .ps-comps .down b{color:var(--down)}
.ps-mom{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.ps-mom div{display:flex;flex-direction:column;gap:2px} .ps-mom b{font:600 16px var(--text);font-variant-numeric:tabular-nums}
.ps-evt-nom{font:700 17px var(--text);display:block}
.ps-cd{font:600 13px var(--mono);color:var(--brass)}
.ps-interdit{margin:8px 0 0;font:600 12.5px var(--text);color:var(--amber)}
.ps-evt.ps-alerte{border-color:rgba(240,97,109,.6);background:rgba(240,97,109,.08)} .ps-evt.ps-alerte .ps-interdit{color:var(--down)}
.ps-niv,.ps-mk{width:100%;border-collapse:collapse;font-size:13px}
.ps-niv td,.ps-mk td{padding:5px 0;border-bottom:1px solid var(--band2)}
.ps-niv td.num,.ps-mk td.num{text-align:right;padding-left:10px}
.ps-niv tr.ps-px td{color:var(--brass);font-weight:700;border-top:1px solid var(--brass);border-bottom:1px solid var(--brass)}
.ps-niv tr.ps-za td:first-child{color:var(--up)} .ps-niv tr.ps-zv td:first-child{color:var(--down)}
.ps-niv tr.ps-ent td:first-child{color:var(--brass)} .ps-niv tr.ps-sl td:first-child{color:var(--down)}
.ps-niv tr.ps-str td:first-child{color:#8fa8d4}
.ps-actus{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.ps-actus li{font-size:13px;line-height:1.4}
.ps-actus a{color:var(--ink)} .ps-age{font:500 11.5px var(--mono);color:var(--mute);margin-right:6px}
.ps-actus em{white-space:nowrap;font:600 10.5px var(--text);font-style:normal;margin-left:6px;padding:1px 6px;border-radius:4px;border:1px solid currentColor}
.ps-actus em.up{color:var(--up)} .ps-actus em.down{color:var(--down)}
.ps-lien{font-size:12px;color:var(--brass)}
.ps-tv{margin:0 0 12px;padding-bottom:14px}
.ps-tvbox{position:relative;height:620px;overflow:hidden;border-radius:8px;border:1px solid var(--band2);background:#10141b}
.ps-tvbox .tv{position:absolute;inset:0}
.ps-titre{font:600 10.5px var(--text);letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin:6px 0 8px}
@media (max-width:760px){.ps-tvbox{height:420px}}
@media (max-width:1500px){.ps{grid-template-columns:minmax(0,1.1fr) minmax(0,1fr) minmax(0,1fr)}
  .ps-col:nth-child(4){grid-column:1/-1;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));align-items:start}}
@media (max-width:1100px){.ps{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
@media (max-width:760px){.ps{grid-template-columns:minmax(0,1fr)}.ps-verdict>b{font-size:44px}.ps-jour{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""
