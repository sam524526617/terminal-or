# -*- coding: utf-8 -*-
"""
PAGE STATIQUE : feuille de style, script principal de la page et textes de méthode du terminal
=============================================================================================

Sortis de terminal_or.py pour l'alléger : ce sont des textes fixes (aucun calcul). Le script reçoit sa
configuration par le marqueur __CFG__, remplacé au moment de construire la page.
"""

CSS = """
:root{
  --bg:#0c1319; --panel:#121b23; --band:#172230; --band2:#1f2c39; --line:#223242; --ink:#e7e1d3; --mute:#8594a2;
  --brass:#cfa54b; --steel:#98a3ae; --up:#4fb884; --down:#e0605a; --amber:#f0a94b;
  --cond:"Barlow Semi Condensed","Arial Narrow","Roboto Condensed",system-ui,sans-serif;
  --text:"Barlow",system-ui,-apple-system,"Segoe UI",sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
html,body{margin:0;background:var(--bg);color:var(--ink)}
body{font:14.5px/1.45 var(--text);-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
a:hover{text-decoration:underline;text-decoration-color:var(--mute)}
.num,.m td.v,.m td.d{font-family:var(--cond);font-variant-numeric:tabular-nums}
.up{color:var(--up)} .down{color:var(--down)} .flat{color:var(--mute)} .warn{color:var(--amber)} .brass{color:var(--brass)}
button{font:500 13px var(--cond);color:var(--ink);background:var(--band);border:1px solid var(--line);border-radius:3px;
  padding:5px 10px;cursor:pointer;white-space:nowrap}
button:hover{border-color:var(--mute)}
button.or{color:var(--bg);background:var(--brass);border-color:var(--brass)}
button.actif-on{border-color:var(--up);color:var(--up)}
button.attente{border-color:var(--amber);color:var(--amber)}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:2px solid var(--ink);outline-offset:2px}

/* Barre du haut */
.barre{position:sticky;top:0;z-index:30;background:#081016;border-bottom:1px solid var(--line)}
.barre .ligne{display:flex;align-items:center;gap:22px;padding:6px 14px;min-height:46px;flex-wrap:wrap}
.logo{font:600 16px var(--cond);letter-spacing:.07em;white-space:nowrap}
.logo i{display:inline-block;width:9px;height:16px;background:var(--brass);margin-right:9px;vertical-align:-2px;border-radius:1px}
.logo small{font:500 12px var(--cond);color:var(--mute);margin-left:6px;letter-spacing:0}
.horloges{display:flex;gap:16px}
.horloges div{display:flex;flex-direction:column;line-height:1.1}
.k{font:600 10.5px var(--cond);letter-spacing:.09em;text-transform:uppercase;color:var(--mute)}
.horloges b{font:500 15px var(--cond);font-variant-numeric:tabular-nums}
.marche{display:flex;flex-direction:column;line-height:1.15}
.marche b{font:500 14px var(--cond)}
.led{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:var(--mute);vertical-align:1px}
.led.on{background:var(--up);box-shadow:0 0 6px rgba(79,184,132,.7)} .led.off{background:var(--down)}
.fraicheur{display:flex;flex-direction:column;line-height:1.15}
.fraicheur b{font:500 14px var(--cond)}
.fraicheur.perime b{color:var(--amber)}
.prochaine b{font-variant-numeric:tabular-nums;color:var(--brass)}
body.zone-news .prochaine b{color:var(--amber)}
.actions{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap}
.alerte{display:none;padding:8px 14px;font:600 15px var(--cond);letter-spacing:.03em;text-align:center}
.alerte.on{display:block}
.alerte.z15{background:rgba(240,169,75,.18);color:var(--amber);border-top:1px solid rgba(240,169,75,.5)}
.alerte.z2{background:var(--down);color:#fff;animation:pulse 1s infinite}
.alerte.pub{background:rgba(224,96,90,.22);color:#ffb3ae;border-top:1px solid var(--down)}
@keyframes pulse{50%{opacity:.55}}
.tape{min-height:46px;border-bottom:1px solid var(--line);background:#0a1117}

/* Bandeau fondamental */
.strip{display:flex;overflow-x:auto;border-bottom:1px solid var(--line);scrollbar-width:thin}
.strip .it{display:flex;flex-direction:column;padding:7px 16px;border-right:1px solid var(--line);white-space:nowrap;line-height:1.2}
.strip .v{font:600 17px var(--cond);font-variant-numeric:tabular-nums;margin-top:2px}
.strip .s{font:500 12.5px var(--cond);color:var(--mute)}

/* Cockpit */
.cockpit{display:grid;gap:10px;padding:10px 14px;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr) minmax(0,.95fr);
  grid-template-areas:"g c d";align-items:start}
.col{display:flex;flex-direction:column;gap:10px;min-height:0;min-width:0}
.col-g{grid-area:g}.col-c{grid-area:c}.col-d{grid-area:d}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:4px;display:flex;flex-direction:column;min-height:0}
.ph{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:7px 12px;border-bottom:1px solid var(--line)}
.ph .k{color:var(--ink)} .ph small{font:500 11.5px var(--cond);color:var(--mute)}
.pb{padding:10px 12px;overflow:auto;flex:1;min-height:0}
.pb.nopad{padding:0;overflow:hidden}
#p-graph{flex:none;height:calc(100vh - 330px);min-height:520px}
.minis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;height:118px;flex:none}
.minis .panel{overflow:hidden}
#p-vue,#p-ctl,#p-evt,#p-niv,#p-setup{flex:none}
#p-vue .pb,#p-ctl .pb,#p-evt .pb,#p-niv .pb,#p-setup .pb{overflow:visible}
.sa-statut{font-family:var(--cond);font-size:21px;font-weight:600;line-height:1.2;margin-bottom:8px}
.sa-liste{list-style:none;margin:0 0 8px;padding:0}
.sa-liste li{display:grid;grid-template-columns:18px minmax(0,1fr) auto;gap:8px;align-items:baseline;padding:4px 0;
  border-bottom:1px solid rgba(34,50,66,.7);font-size:14px}
.sa-liste li>span:last-child{text-align:right}
.sa-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:6px 0}
.sa-cols .kv{font-size:13.5px}
#devises td.num{white-space:nowrap}
@media (max-width:720px){#devises td span.flat{display:none}#devises table.cal td,#devises table.cal th{padding-left:4px;padding-right:4px}}
.kv.regles{grid-template-columns:110px minmax(0,1fr);max-width:900px}.kv.regles span:nth-child(odd){font-weight:600}
@media (max-width:720px){.sa-cols{grid-template-columns:minmax(0,1fr)}
  .sa-liste li{grid-template-columns:18px minmax(0,1fr)}.sa-liste li>span:last-child{grid-column:2;text-align:left}
  .kv.regles{grid-template-columns:minmax(0,1fr)}.kv.regles span:nth-child(even){margin-bottom:6px}}
#p-news{flex:none;height:460px}
.tv{position:relative;width:100%;height:100%}
.tv::before{content:attr(data-lib);position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  color:var(--mute);font:500 12.5px var(--cond);text-align:center;padding:8px}
.tv iframe{position:relative;z-index:1}
.tv.charge::before,.tv:has(iframe)::before{display:none}
.flash{animation:flash 1.6s ease-out}
@keyframes flash{0%{box-shadow:inset 0 0 0 2px var(--brass)}100%{box-shadow:inset 0 0 0 2px transparent}}

.cmd-top{display:flex;align-items:center;gap:14px;margin-bottom:8px}
.vue-top{display:flex;align-items:center;gap:16px;margin-bottom:8px}
.vue-score{flex:1}
.tfs{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 8px}
.tf{font:500 12.5px var(--cond);padding:2px 8px;border-radius:10px;background:var(--band);border:1px solid var(--line)}
.fourch{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;padding:6px 0;border-top:1px solid rgba(34,50,66,.7);
  border-bottom:1px solid rgba(34,50,66,.7);margin-bottom:6px}
.fourch b{font:600 18px var(--cond);font-variant-numeric:tabular-nums;color:var(--brass)}
.fourch small{color:var(--mute);font-family:var(--cond)}
.scen{margin:6px 0;font-size:13.5px}
.scen b{font-family:var(--cond);font-weight:600}
.scen.alt{color:var(--mute)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.chip{font-size:12px;padding:2px 8px;border-radius:10px;background:var(--band);border:1px solid var(--line);color:var(--mute)}
.chip.up{border-color:rgba(79,184,132,.5);color:var(--up)} .chip.down{border-color:rgba(224,96,90,.5);color:var(--down)}
.ctl-boutons{display:flex;gap:8px;margin-bottom:8px}
.ctl-boutons button{flex:1;font:600 16px var(--cond);padding:8px}
.ctl-boutons .achat.on{background:var(--up);border-color:var(--up);color:#06110b}
.ctl-boutons .vente.on{background:var(--down);border-color:var(--down);color:#1a0706}
.ctl-champs{display:flex;gap:8px;margin-bottom:8px}
.ctl-champs label{flex:1;display:flex;flex-direction:column;font:600 10.5px var(--cond);letter-spacing:.08em;
  text-transform:uppercase;color:var(--mute);gap:3px}
.ctl-champs input{font:500 15px var(--cond);color:var(--ink);background:var(--band);border:1px solid var(--line);
  border-radius:3px;padding:5px 8px;width:100%;font-variant-numeric:tabular-nums;text-transform:none;letter-spacing:0}
.ctl-champs input:focus{outline:2px solid var(--brass);outline-offset:0}
.verdict-ctl{font:700 24px/1.1 var(--cond);letter-spacing:.03em;padding:6px 10px;border-radius:3px;display:block;margin-bottom:6px}
.verdict-ctl small{font:500 14px var(--cond);letter-spacing:0;margin-left:6px;opacity:.85}
.verdict-ctl.oui{background:rgba(79,184,132,.18);color:var(--up)}
.verdict-ctl.att{background:rgba(240,169,75,.16);color:var(--amber)}
.verdict-ctl.non{background:rgba(224,96,90,.18);color:var(--down)}
.raisons{list-style:none;margin:0;padding:0;font-size:13px}
.raisons li{display:grid;grid-template-columns:18px 1fr;gap:6px;padding:3px 0;border-bottom:1px solid rgba(34,50,66,.7)}
.raisons .i-ok{color:var(--up)} .raisons .i-att{color:var(--amber)} .raisons .i-non{color:var(--down)} .raisons .i-info{color:var(--mute)}
.taille{margin-top:6px;padding:6px 8px;background:var(--band);border-radius:3px;font-size:13px}
.ctl-boutons kbd{font:500 10.5px var(--cond);border:1px solid currentColor;border-radius:3px;padding:0 4px;margin-left:6px;opacity:.6}
.plan-trade{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:6px 0}
.pt{background:var(--band);border-radius:3px;padding:6px 8px;display:flex;flex-direction:column;min-width:0}
.pt span{font:600 10.5px var(--cond);letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}
.pt b{font:600 17px var(--cond);font-variant-numeric:tabular-nums}
.pt small{color:var(--mute);font-size:11.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.repere{font-size:12.5px;color:var(--mute);margin:6px 0;padding:6px 8px;border-left:2px solid var(--steel);background:rgba(152,163,174,.06)}
.repere b{color:var(--ink);font-weight:600}
.groupe{margin-top:6px}
.ctl-actions{margin-top:8px}
dialog#reglages{background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:18px 20px;
  max-width:520px;width:calc(100% - 32px)}
dialog#reglages::backdrop{background:rgba(0,0,0,.55)}
dialog#reglages h2{font:600 19px var(--cond);margin:0 0 6px}
.reg-champs{display:grid;gap:8px}
.reg-champs label{display:grid;grid-template-columns:1fr 120px;align-items:center;gap:10px;font-size:14px}
.reg-champs input{font:500 15px var(--cond);color:var(--ink);background:var(--band);border:1px solid var(--line);
  border-radius:3px;padding:5px 8px;font-variant-numeric:tabular-nums}
.reg-actions{display:flex;gap:8px;justify-content:flex-end;margin-top:14px}
.matrice-pb{display:grid;grid-template-columns:120px repeat(3,minmax(0,1fr));gap:4px;margin-bottom:12px}
.mx-h{font:600 11px var(--cond);letter-spacing:.06em;text-transform:uppercase;color:var(--mute);text-align:center;padding:4px}
.mx-l{font:600 11px var(--cond);letter-spacing:.06em;text-transform:uppercase;color:var(--mute);display:flex;align-items:center}
.mx-c{background:var(--band);border:1px solid var(--line);border-radius:3px;padding:10px 8px;font:500 13.5px/1.25 var(--cond);
  text-align:center;display:flex;align-items:center;justify-content:center;min-height:58px;opacity:.55}
.mx-c.actif{opacity:1;border:2px solid var(--brass);box-shadow:0 0 0 3px rgba(207,165,75,.15)}
.pb-titre{font:700 24px/1.15 var(--cond);margin:4px 0 8px}
.jauge-s{height:8px;background:var(--band);border-radius:4px;min-width:80px;overflow:hidden}
.jauge-s i{display:block;height:100%;background:var(--brass)}
.cal tr.ici td{color:var(--brass)}
.pb-ligne{margin:8px 0 0;padding:8px 10px;background:var(--band);border-radius:3px;font-size:13px}
.pb-ligne b{font:600 15px var(--cond)}
/* Fraîcheur des données */
.fr{display:inline-block;font:600 10px var(--cond);letter-spacing:.08em;padding:1px 6px;border-radius:8px;vertical-align:1px;
  border:1px solid var(--line);color:var(--mute);text-transform:uppercase;white-space:nowrap}
.fr.live{color:var(--up);border-color:rgba(79,184,132,.5)}
.fr.live::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--up);margin-right:4px;vertical-align:1px}
.fr.differe{color:var(--amber);border-color:rgba(240,169,75,.5)}
.fr.differe::before{background:var(--amber)}
/* Prix en direct dans la barre */
.prix-live{display:flex;flex-direction:column;line-height:1.1}
.pages{display:flex;gap:2px;background:var(--band);border:1px solid var(--line);border-radius:4px;padding:2px}
.pages a{font:600 13px var(--cond);letter-spacing:.04em;color:var(--mute);text-decoration:none;padding:4px 10px;border-radius:3px}
.pages a:hover{color:var(--ink)}
.pages a.ici{background:var(--brass);color:#14100a}
.prix-live b{font:700 21px var(--cond);color:var(--brass);font-variant-numeric:tabular-nums}
.prix-live small{font:500 11px var(--cond);color:var(--mute)}
.mode-btn{border-color:var(--brass);color:var(--brass)}
body.mode-trader .analyst{display:none!important}
/* Fiche Trader */
.trader{padding:14px 14px 4px;border-bottom:1px solid var(--line)}
.tr-tete{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:8px}
.tr-tete h2{font:600 13px var(--cond);letter-spacing:.1em;text-transform:uppercase;color:var(--mute);margin:0}
.tr-tete span{font:500 13px var(--cond);color:var(--mute)}
.tr-tete b{font:600 16px var(--cond);color:var(--brass)}
.tr-l1,.tr-l2,.tr-l3{display:grid;gap:8px;margin-bottom:8px}
.tr-l1{grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1fr) minmax(0,2fr)}
.tr-l2{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr) minmax(0,1fr)}
.tr-l3{grid-template-columns:repeat(6,minmax(0,1fr))}
.tu{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:4px;padding:8px 12px;
  display:flex;flex-direction:column;min-width:0}
.tu .k{color:var(--mute)}
.tu b{font:700 22px/1.15 var(--cond);margin-top:2px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.tr-l1 .tu b{font-size:28px}
.tu small{font:500 12.5px/1.3 var(--text);color:var(--mute);margin-top:3px}
.tu.up{border-left-color:var(--up)} .tu.up b{color:var(--up)}
.tu.down{border-left-color:var(--down)} .tu.down b{color:var(--down)}
.tu.warn{border-left-color:var(--amber)} .tu.warn b{color:var(--amber)}
.tu.flat b{color:var(--mute)}
.tu.large b{font-size:22px}
.statut{font:700 12px var(--cond);letter-spacing:.06em;padding:2px 8px;border-radius:3px;border:1px solid currentColor}
.jauge-s i.up{background:var(--up)} .jauge-s i.down{background:var(--down)} .jauge-s i.warn{background:var(--amber)} .jauge-s i.flat{background:var(--mute)}
.regimes{display:grid;grid-template-columns:150px 160px 40px 170px minmax(0,1fr);gap:8px 12px;align-items:center;font-size:14px}
.regimes.compact{grid-template-columns:150px minmax(0,1fr) 40px;max-width:560px}
.regimes .v{font-family:var(--cond);text-align:right}
@media (max-width:1099px){
  .tr-l1,.tr-l2{grid-template-columns:1fr}
  .tr-l3{grid-template-columns:repeat(3,minmax(0,1fr))}
  .regimes{grid-template-columns:120px 1fr 36px}
  .regimes:not(.compact) span:nth-child(5n+4),.regimes:not(.compact) span:nth-child(5n){display:none}
  .regimes.compact{grid-template-columns:120px minmax(0,1fr) 36px}
}
.avis-ia{margin-top:8px;padding:8px 10px;background:rgba(207,165,75,.07);border-left:2px solid var(--brass);border-radius:2px}
.avis-ia p{margin:4px 0 0;font-size:13px}
.ia-titre{font:600 18px/1.35 var(--cond);color:var(--ink)}
.taille b{font:600 16px var(--cond);color:var(--brass)}
.verdict-s{font:700 30px/1 var(--cond);letter-spacing:.02em}
.balance-s{flex:1;position:relative;display:flex;height:20px;background:var(--band);border-radius:2px}
.balance-s .moitie{flex:1;display:flex;gap:2px;padding:3px}
.balance-s .g{justify-content:flex-end}
.balance-s .axe{position:absolute;left:50%;top:-4px;bottom:-4px;width:2px;background:var(--ink);opacity:.5}
.bloc{height:100%;border-radius:1px}
.bloc.b{background:var(--down)} .bloc.h{background:var(--up)}
.sig{display:grid;grid-template-columns:14px minmax(0,1fr) auto;gap:3px 8px;font-size:13px;align-items:baseline;margin-bottom:10px}
.sig .ic{font-size:10px}
.sig .val{font-family:var(--cond);color:var(--mute);font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
.bloc-txt{margin:3px 0 10px;font-size:13.5px}
.bloc-txt b{font:600 16px var(--cond)}
.bloc-txt p{margin:2px 0 0;color:var(--mute)}

.evt-nom{font:600 19px/1.15 var(--cond)}
.evt-titre{color:var(--mute);font-size:13px;margin-top:2px}
.cpt{font:600 38px/1.1 var(--cond);font-variant-numeric:tabular-nums;color:var(--brass);margin:6px 0}
body.zone-news .cpt{color:var(--amber)}
.pp{display:flex;gap:18px;font-family:var(--cond);font-size:15px;margin-bottom:6px}
.pp span{display:block;color:var(--mute);font:400 11.5px var(--text)}
.sc{display:grid;grid-template-columns:18px 1fr;gap:4px 6px;font-size:13px;margin-top:6px}
.sc .num{color:var(--brass)}
.nu{color:var(--amber);font-size:12.5px;margin:6px 0 0}
.suite{list-style:none;margin:4px 0 0;padding:0;font-size:13px}
.suite li{padding:4px 0;border-bottom:1px solid rgba(34,50,66,.7)}
.suite .num{color:var(--mute);margin-right:6px}

.niv-c{width:100%;border-collapse:collapse;font-size:13px}
.niv-c td{padding:3px 0;border-bottom:1px solid rgba(34,50,66,.7)}
.niv-c td.num{text-align:right;font-size:14px}
.niv-c tr.ici td{color:var(--brass);font-weight:600;border-bottom:1px solid var(--brass)}
.niv-c td.liq{color:var(--steel)}
.pied{color:var(--mute);font-size:12.5px;margin-top:8px}
.pied b{color:var(--ink);font-family:var(--cond);font-weight:500}
.mot-c{list-style:none;margin:0;padding:0}
.mot-c li{display:grid;grid-template-columns:minmax(0,1fr) auto auto 16px;gap:8px;align-items:baseline;padding:4px 0;
  border-bottom:1px solid rgba(34,50,66,.7);font-size:13px}
.mot-c .num{font-size:14px}
.z{font:500 11.5px var(--cond);padding:0 6px;border-radius:8px;background:var(--band2);color:var(--mute)}

/* Onglets d'analyse */
.onglets{position:sticky;top:var(--haut-barre,46px);scroll-margin-top:var(--haut-barre,46px);z-index:20;display:flex;gap:2px;overflow-x:auto;background:var(--bg);
  border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:0 14px;scrollbar-width:none}
.onglets button{background:none;border:0;border-bottom:2px solid transparent;border-radius:0;padding:10px 12px;
  font:500 14.5px var(--cond);color:var(--mute)}
.onglets button:hover{color:var(--ink)}
.onglets button.actif{color:var(--ink);border-bottom-color:var(--brass)}
.onglets kbd{font:500 10.5px var(--cond);color:var(--mute);border:1px solid var(--line);border-radius:3px;padding:0 4px;margin-left:6px}
.contenu{max-width:1520px;margin:0 auto;padding:0 20px 40px}
.tabpanel[hidden]{display:none}
.tv-cal{height:620px;border:1px solid var(--line);border-radius:4px;background:var(--panel)}

/* Composants des onglets (analyse approfondie) */
section{padding:22px 0;border-bottom:1px solid var(--line)}
section h2{font:600 19px var(--cond);margin:0 0 12px}
section h3{font:500 14.5px var(--text);color:var(--mute);margin:18px 0 8px}
.grille3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:36px}
.grille2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:36px}
.grille4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:28px}
.grille-cal{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr)}
.grille-lec{grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)}
.defile{overflow-x:auto}
.label{color:var(--mute);font-size:13.5px}
.legende{color:var(--mute);font-size:13px;margin:-6px 0 12px}
.pourquoi{color:var(--mute);font-size:13.5px;margin:-4px 0 14px;max-width:78ch}
.sous{margin-top:14px;color:var(--mute);font-size:13.5px;line-height:1.55}
.sous b{color:var(--ink);font-weight:500;font-family:var(--cond)}
.note{margin-top:14px;padding:10px 12px;border-left:3px solid var(--amber);background:rgba(240,169,75,.08);font-size:14px}
.lecture p{font-size:18px;line-height:1.55;margin:0 0 12px;max-width:68ch}
.lecture p:first-child{font-size:20px;line-height:1.45}
.regime{padding:16px 18px;background:var(--band);border-radius:3px}
.regime .nom{font:600 26px/1.1 var(--cond);margin:4px 0 8px}
.regime p{margin:0 0 10px;font-size:14.5px}
.regime p.cons{color:var(--mute)}
.decomp{display:grid;grid-template-columns:130px 1fr 76px;gap:6px 10px;align-items:center;font-size:14px;margin-top:14px}
.decomp .v{font-family:var(--cond);text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.decomp .total{font-weight:600}
.ia{max-width:none}
.ia > p{max-width:92ch}
.ia h4{font:600 16px var(--cond);color:var(--brass);margin:16px 0 6px}
.ia p,.ia li{font-size:15.5px;line-height:1.55}
.ia ul{margin:0;padding-left:20px}
.moteurs{list-style:none;margin:0;padding:0}
.moteurs li{padding:10px 0;border-bottom:1px solid rgba(34,50,66,.7)}
.moteurs .t{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.moteurs .t b{font:600 16px var(--cond)}
.moteurs .t .var{font-family:var(--cond);font-size:16px}
.moteurs .z{font:500 12.5px var(--cond);padding:1px 7px;border-radius:9px;background:var(--band2);color:var(--mute)}
.moteurs .mec{color:var(--mute);font-size:13.5px;margin-top:3px}
.heat td,.heat th{padding:5px 8px;font-size:14px;border-bottom:1px solid rgba(34,50,66,.7)}
.heat th{font-weight:400;color:var(--mute);font-size:12.5px;text-align:center}
.heat th:first-child{text-align:left}
.heat td.c{text-align:center;font-family:var(--cond);font-variant-numeric:tabular-nums;width:74px}
table{border-collapse:collapse;width:100%}
.m td{padding:5px 0;border-bottom:1px solid rgba(34,50,66,.7);vertical-align:middle}
.m td.l{padding-right:10px}
.m td.v{text-align:right;font-size:16px;font-weight:500;padding-right:4px;white-space:nowrap}
.m td.d{text-align:right;width:62px;font-size:14px;padding-left:12px;white-space:nowrap}
.m td.s{width:96px;text-align:right}
.m th{font:400 12.5px var(--text);color:var(--mute);text-align:right;padding:0 0 4px 12px;white-space:nowrap}
.m th:first-child{text-align:left;padding-left:0}
.spark{display:inline-block;vertical-align:middle}
.kv{display:grid;grid-template-columns:1fr auto;gap:4px 12px;font-size:14.5px}
.kv span:nth-child(even){font-family:var(--cond);font-variant-numeric:tabular-nums;text-align:right}
.pctbar{position:relative;height:8px;background:var(--band);border-radius:4px;margin:8px 0 4px}
.pctbar i{position:absolute;top:-3px;width:2px;height:14px;background:var(--mute)}
.pctbar b{position:absolute;top:-4px;width:10px;height:16px;margin-left:-5px;background:var(--brass);border-radius:2px}
.pctleg{display:flex;justify-content:space-between;color:var(--mute);font-size:12px}
.proba{display:flex;height:14px;border-radius:2px;overflow:hidden;background:var(--band);min-width:70px}
.proba i{display:block;height:100%}
.proba .pr-b{background:var(--up)} .proba .pr-s{background:var(--band2)} .proba .pr-h{background:var(--down)}
.corr{display:grid;grid-template-columns:130px 1fr 54px;gap:6px 12px;align-items:center;font-size:14px}
.cbar{position:relative;height:12px;background:var(--band)}
.cbar::after{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--mute)}
.cbar b{position:absolute;top:0;bottom:0;background:var(--steel)}
.cbar b.up{background:var(--up)} .cbar b.down{background:var(--down)}
.cbar i{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
.corr .cv{font-family:var(--cond);text-align:right;font-variant-numeric:tabular-nums}
.chart{width:100%;height:auto;display:block}
.chart .gr{stroke:var(--line);stroke-width:1}
.chart .sep{stroke:var(--line);stroke-width:1;stroke-dasharray:3 4}
.chart .l1{fill:none;stroke:var(--brass);stroke-width:1.8}
.chart .l2{fill:none;stroke:var(--steel);stroke-width:1.5}
.chart .aire{fill:var(--brass);opacity:.12}
.chart .seuil{stroke:var(--mute);stroke-dasharray:4 4;stroke-width:1}
.chart .niv{stroke:var(--mute);stroke-width:1;stroke-dasharray:2 3;opacity:.8}
.chart .prix-l{stroke:var(--brass);stroke-width:1;opacity:.7}
.chart .prix-t{fill:var(--bg);font:600 12.5px var(--cond)}
.chart .pt{fill:var(--brass)}
.chart .ax{fill:var(--mute);font:12px var(--cond)}
.chart .niv-l{fill:var(--ink)}
.chart .swl{font:600 11px var(--cond);letter-spacing:.03em}
.chip.actif-kz{border-color:var(--brass);color:var(--brass)}
.lab{font:600 12.5px var(--cond);padding:1px 6px;border-radius:3px;margin-right:4px;display:inline-block}
.lab.hh,.lab.hl{background:rgba(79,184,132,.15);color:var(--up)} .lab.lh,.lab.ll{background:rgba(224,96,90,.15);color:var(--down)}
.chart .c1{fill:var(--brass)} .chart .c2{fill:var(--steel)}
.cle{display:flex;gap:18px;font-size:13px;color:var(--mute);margin-bottom:6px;flex-wrap:wrap}
.cle i{display:inline-block;width:14px;height:3px;vertical-align:middle;margin-right:6px}
.niveaux td{padding:5px 10px 5px 0;border-bottom:1px solid rgba(34,50,66,.7);font-size:14px}
.niveaux td.num{text-align:right;font-size:15px}
.niveaux tr.ici td{border-bottom:2px solid var(--brass);color:var(--brass);font-weight:600}
.fiches{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px}
.fiche{padding:14px 16px;background:var(--band);border-radius:3px}
.fiche .t{font:600 18px/1.2 var(--cond)}
.fiche .q{color:var(--brass);font:500 14.5px var(--cond);margin:3px 0 8px}
.fiche .pp{display:flex;gap:18px;font-family:var(--cond);margin-bottom:8px}
.fiche .pp span{display:block;color:var(--mute);font:400 12px var(--text)}
.fiche p{margin:6px 0;font-size:14px}
.fiche .sc{display:grid;grid-template-columns:22px 1fr;gap:4px 6px;font-size:14px;margin-top:8px}
.fiche .nu{color:var(--amber);font-size:13.5px}
.cal td,.cal th{padding:6px 10px 6px 0;border-bottom:1px solid rgba(34,50,66,.7);text-align:left;font-size:14px}
.cal th{font-weight:400;color:var(--mute);font-size:12.5px}
.cal td.num{font-size:15px}
.cal tr.passe td{color:var(--mute)}
.cal .imp{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px}
.cal .imp.High{background:var(--down)} .cal .imp.Medium{background:var(--amber)}
.baro{display:grid;grid-template-columns:130px 1fr 130px;gap:8px 12px;align-items:center;font-size:14px;margin-bottom:10px}
.baro .r{text-align:right}
.baro .jauge{display:flex;height:12px;border-radius:2px;overflow:hidden;background:var(--band)}
.baro .jauge i{display:block;height:100%}
.exemples{color:var(--mute);font-size:13px;margin:0 0 14px}
.news ul{list-style:none;margin:0;padding:0}
.news li{padding:7px 0;border-bottom:1px solid rgba(34,50,66,.7);font-size:14px;line-height:1.35}
.news li small{display:block;color:var(--mute);font-size:12.5px;margin-top:2px}
.vide{color:var(--mute);font-size:14px}
.routine{margin:0;padding-left:22px;font-size:14.5px;line-height:1.5}
.routine li{padding:5px 0 5px 4px}
.routine li::marker{font-family:var(--cond);color:var(--brass);font-weight:600}
details.methode{border-bottom:1px solid rgba(34,50,66,.7)}
details.methode summary{cursor:pointer;padding:10px 0;font:600 16px var(--cond)}
details.methode div{padding:0 0 14px;color:var(--mute);font-size:14px;max-width:90ch}
details.methode div p{margin:0 0 8px}
footer{padding:18px 0 0;color:var(--mute);font-size:13px}
footer ul{list-style:none;padding:0;margin:8px 0 12px;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:4px 24px}
footer .ok::before,footer .ko::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:8px}
footer .ok::before{background:var(--up)} footer .ko::before{background:var(--down)}
footer.pied{border-top:1px solid var(--line);margin-top:22px;padding-top:12px;font-size:12px}
footer details.src summary{cursor:pointer;list-style:none;color:var(--mute);font:500 12px var(--mono)}
footer details.src summary::-webkit-details-marker{display:none}
footer details.src summary::before{content:"●";color:var(--up);margin-right:8px;font-size:9px;vertical-align:1px}
footer details.src summary span{color:var(--brass)} footer details.src[open] summary span{display:none}
footer .src-ko{color:var(--down)} footer .src-pannes{margin:6px 0 0}
footer .pied-mention{margin:8px 0 0;font-size:11.5px;color:var(--mute)}

/* MacBook plein écran : graphique + commandes en haut, niveaux / moteurs / actus en dessous */
@media (max-width:1499px){
  .cockpit{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);grid-template-areas:"g c" "d d";height:auto;min-height:0}
  .col-g,.col-c{height:auto}
  .col-d{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));height:auto;align-items:start}
  #p-news{height:420px}
}
/* Demi-écran à côté de la plateforme : une seule colonne, l'essentiel d'abord */
@media (max-width:1099px){
  .cockpit{grid-template-columns:minmax(0,1fr);grid-template-areas:"c" "d" "g"}
  .col-g,.col-c{height:auto;min-height:0}
  #p-graph{height:430px;flex:none} .minis{grid-template-columns:repeat(2,minmax(0,1fr));height:236px}
  .col-d{display:flex;height:auto} #p-news{height:420px;flex:none}
  .col-c .panel,.col-d .panel{flex:none}
  .prochaine{display:none}
  .pb{overflow:visible}
  .onglets{position:static}
  .horloges div:nth-child(n+3){display:none}
  .grille3,.grille4{grid-template-columns:1fr 1fr}
}
@media (max-width:720px){
  .grille3,.grille2,.grille4,.grille-cal,.grille-lec{grid-template-columns:minmax(0,1fr)}
  .grille2>*,.grille3>*,.grille4>*,.grille-cal>*,.grille-lec>*{min-width:0}
  .regimes.compact{grid-template-columns:110px minmax(0,1fr) 36px}
  .contenu{padding:0 14px 32px}
  .m td.s{display:none}
  .lecture p{font-size:16.5px}.lecture p:first-child{font-size:18px}
  .baro{grid-template-columns:90px 1fr 90px}
  .actions button.opt{display:none}
}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{animation:none!important;transition:none!important}}
"""


JS = """
(function(){
var CFG = __CFG__;
/* Unités : l'or en dollars ; une paire de devises suivie en interne en pips (ECH = 10 000) */
var ECH = CFG.ech || 1, PXD = CFG.pxd, UD = CFG.u || '$';
function fpx(x, d){ return ECH === 1 ? nbFr(x, d) : nbFr(x == null ? x : x / ECH, PXD); }
function $(s){ return document.querySelector(s); }
function pad(n){ return (n < 10 ? '0' : '') + n; }
function esc(t){ return String(t == null ? '' : t).replace(/[&<>"]/g, function(c){
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function lire(k, d){ try { var v = localStorage.getItem(k); return v === null ? d : v; } catch(e){ return d; } }
function ecrire(k, v){ try { localStorage.setItem(k, v); } catch(e){} }

/* Horloges et état du marché */
var HORLOGES = [['h-paris','Europe/Paris',true],['h-londres','Europe/London',false],
                ['h-ny','America/New_York',false],['h-tokyo','Asia/Tokyo',false]];
var FMT = {};
HORLOGES.forEach(function(h){
  var o = {hour:'2-digit', minute:'2-digit', timeZone:h[1]}; if (h[2]) o.second = '2-digit';
  FMT[h[0]] = new Intl.DateTimeFormat('fr-FR', o);
});
function parties(tz){
  var o = {}; new Intl.DateTimeFormat('en-US', {timeZone:tz, hour12:false, weekday:'short', hour:'2-digit', minute:'2-digit'})
    .formatToParts(new Date()).forEach(function(x){ o[x.type] = x.value; });
  return {j:o.weekday, h:(+o.hour % 24) + (+o.minute) / 60};
}
function ouvert(){
  var t0 = Date.now();
  if ((CFG.feries || []).some(function(f){ return t0 >= Date.parse(f[0]) && t0 < Date.parse(f[1]); })) return false;
  var n = parties('America/New_York');
  if (n.j === 'Sat') return false;
  if (CFG.fx){ if (n.j === 'Sun') return n.h >= 17; if (n.j === 'Fri') return n.h < 17; return true; }
  if (n.j === 'Sun') return n.h >= 18;
  if (n.j === 'Fri') return n.h < 17;
  return !(n.h >= 17 && n.h < 18);
}
function horloges(){
  var d = new Date();
  HORLOGES.forEach(function(h){ var el = document.getElementById(h[0]); if (el) el.textContent = FMT[h[0]].format(d); });
  var o = ouvert(), led = $('#led-marche'), txt = $('#txt-marche');
  if (led) led.className = 'led ' + (o ? 'on' : 'off');
  if (txt){
    var hp = parties('Europe/Paris').h, actives = CFG.seances.filter(function(s){ return hp >= s[1] && hp < s[2]; })
      .map(function(s){ return s[0]; });
    txt.textContent = o ? ('Ouvert' + (actives.length ? ' · ' + actives.join(' + ') : '')) : 'Fermé';
  }
}

/* Âge des analyses */
function age(){
  var el = $('#maj'); if (!el) return;
  var m = Math.max(0, Math.round((Date.now() - new Date(el.getAttribute('data-maj')).getTime()) / 60000));
  var j = new Date().getDay(), seuil = (j === 0 || j === 6) ? 240 : 45;
  el.textContent = 'il y a ' + (m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + pad(m % 60));
  el.parentNode.classList.toggle('perime', m > seuil);
}

/* Annonces, compte à rebours et alertes */
var EV = [], titreBase = document.title;
function chargerEv(){
  try { EV = JSON.parse(document.getElementById('evts').textContent)
          .map(function(e){ e.ts = new Date(e.t).getTime(); return e; }); }
  catch(e){ EV = []; }
}
function prochain(now){
  for (var i = 0; i < EV.length; i++){ if (EV[i].ts >= now - (CFG.zone || 10) * 60000) return EV[i]; }
  return null;
}
function hms(ms){
  var s = Math.max(0, Math.round(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60);
  return (h > 0 ? h + ':' + pad(m) : pad(m)) + ':' + pad(s % 60);
}
var FMT_EV = new Intl.DateTimeFormat('fr-FR', {weekday:'short', day:'numeric', month:'short', hour:'2-digit',
                                              minute:'2-digit', timeZone:'Europe/Paris'});
function rendreCarte(){
  var c = $('#evt-carte'), s = $('#evt-suite'); if (!c) return;
  var e = prochain(Date.now());
  if (!e){ c.innerHTML = '<p class="vide">Aucune annonce USD à fort impact dans le calendrier.</p>';
           c.setAttribute('data-cle', ''); if (s) s.innerHTML = ''; return; }
  c.innerHTML = '<div class="evt-nom">' + esc(e.nom) + '</div><div class="evt-titre">' + esc(e.titre) + ' · ' +
    esc(FMT_EV.format(new Date(e.ts))) + '</div><div class="cpt" id="cpt">--:--</div>' +
    '<div class="pp"><div><span>Prévision</span>' + esc(e.fcst || 'n.d.') + '</div><div><span>Précédent</span>' +
    esc(e.prev || 'n.d.') + '</div>' + (e.reel ? '<div><span>Réel</span><b>' + esc(e.reel) + '</b></div>' : '') + '</div>' +
    (e.haut ? '<div class="sc"><span class="num">▲</span><span>' + esc(e.haut) + '</span><span class="num">▼</span><span>' +
      esc(e.bas) + '</span></div>' : '') + (e.nuance ? '<p class="nu">' + esc(e.nuance) + '</p>' : '') +
    (e.histo ? '<p class="pied">' + esc(e.histo) + '</p>' : '');
  c.setAttribute('data-cle', e.t + e.titre);
  if (s){
    var suite = EV.filter(function(x){ return x.ts > e.ts; }).slice(0, 4);
    s.innerHTML = suite.length ? suite.map(function(x){ return '<li><span class="num">' + esc(FMT_EV.format(new Date(x.ts))) +
      '</span>' + esc(x.nom) + '</li>'; }).join('') : '<li class="vide">Rien d’autre au calendrier.</li>';
  }
}
var faites = {};
try { faites = JSON.parse(lire('alertes-or', '{}')) || {}; } catch(e){ faites = {}; }
function marquer(cle){ faites[cle] = Date.now(); ecrire('alertes-or', JSON.stringify(faites)); }
/* Setup A : horaires et annonces vérifiés en direct, statut combiné avec ce que le robot a calculé */
var SA = null, SA_brut = null;
function lireSA(){  /* relu à chaque tour : le panneau est remplacé quand une nouvelle analyse arrive */
  var el = document.getElementById('setup-a'), brut = el ? el.getAttribute('data-cfg') : null;
  if (brut !== SA_brut){ SA_brut = brut; try { SA = brut ? JSON.parse(brut) : null; } catch(e){ SA = null; } }
}
var FMT_SA = new Intl.DateTimeFormat('en-GB', {timeZone:'Europe/Paris', hour:'2-digit', minute:'2-digit', weekday:'short', hour12:false});
function majSetupA(){
  lireSA(); if (!SA) return;
  var parts = {}; FMT_SA.formatToParts(new Date()).forEach(function(p){ parts[p.type] = p.value; });
  var h = (+parts.hour % 24) + (+parts.minute) / 60, ouvre = ['Sat', 'Sun'].indexOf(parts.weekday) < 0;
  var dans = ouvre && SA.fen.some(function(f){ return h >= f[0] && h < f[1]; });
  var proch = null;
  if (ouvre) SA.fen.forEach(function(f){ if (!proch && h < f[0]) proch = f[0]; });
  var hm = function(x){ return Math.floor(x) + ' h ' + (x % 1 ? pad(Math.round(x % 1 * 60)) : ''); };
  var now = Date.now(), lim = SA.news * 60000;
  var ev = (typeof EV !== 'undefined' ? EV : []).filter(function(e){ return Math.abs(e.ts - now) <= lim; })[0];
  var li = function(id, ok, txt){ var el = document.getElementById(id); if (!el) return;
    el.children[0].className = 'ic ' + (ok ? 'up' : 'down'); el.children[0].textContent = ok ? '✓' : '✗'; el.children[2].textContent = txt; };
  li('sa-h', dans, dans ? 'dans la fenêtre' : (proch ? 'prochaine fenêtre à ' + hm(proch) : 'fermé pour aujourd’hui'));
  li('sa-n', !ev, ev ? esc2(ev.nom) + (ev.ts > now ? ' dans ' + Math.ceil((ev.ts - now) / 60000) + ' min' : ' il y a ' + Math.floor((now - ev.ts) / 60000) + ' min') : 'rien à ±' + SA.news + ' min');
  var cls = 'flat', txt;
  if (!SA.d) { txt = 'Pas de trade : H4 et H1 ne sont pas alignés'; }
  else if (!dans) { txt = 'Hors horaires : ' + (proch ? 'reviens à ' + hm(proch) : 'plus de fenêtre aujourd’hui'); }
  else if (ev) { txt = 'Annonce forte proche : on attend'; cls = 'warn'; }
  else if (SA.bal) { txt = 'Balayage fait : guette le MSS en M5 pour des ' + SA.mot; cls = SA.d > 0 ? 'up' : 'down'; }
  else { txt = 'À surveiller : ' + SA.mot + ' après un balayage' + (SA.liq ? ' (' + SA.liq + ')' : ''); cls = SA.d > 0 ? 'up' : 'down'; }
  var st = document.getElementById('sa-statut'); if (st){ st.textContent = txt; st.className = 'sa-statut ' + cls; }
  var tu = document.getElementById('tr-setupa');
  if (tu){ tu.className = 'tu large ' + cls; tu.querySelector('b').textContent = txt.split(' : ')[0]; tu.querySelector('small').textContent = txt.split(' : ')[1] || 'balayage puis retournement'; }
}
function esc2(x){ return String(x == null ? '' : x); }
function tick(){
  horloges(); age(); majBadges(); majTrader(); majSetupA();
  var barre = $('.barre'); if (barre) document.documentElement.style.setProperty('--haut-barre', barre.offsetHeight + 'px');
  var now = Date.now(), e = prochain(now), b = $('#alerte');
  var carte = $('#evt-carte');
  if (carte && (e ? e.t + e.titre : '') !== carte.getAttribute('data-cle')) rendreCarte();
  var cb = $('#cpt-barre');
  if (!e){ if (b) b.className = 'alerte'; if (cb) cb.textContent = 'aucune'; document.body.classList.remove('zone-news');
           document.title = titreBase; return; }
  var d = e.ts - now, cpt = $('#cpt');
  if (cb) cb.textContent = e.nom + ' · ' + (d > 0 ? (d > 86400000 ? Math.floor(d / 86400000) + ' j ' + hms(d % 86400000) : hms(d)) : 'publiée');
  if (cpt) cpt.textContent = d > 0 ? (d > 86400000 ? Math.floor(d / 86400000) + ' j ' + hms(d % 86400000) : hms(d))
                                   : 'publiée il y a ' + Math.floor(-d / 60000) + ' min';
  var etat = '', txt = '';
  if (d <= 0 && -d <= CFG.zone * 60000){ etat = 'pub'; txt = 'ANNONCE FORTE PUBLIÉE · ' + e.nom + ' · il y a ' + Math.floor(-d / 60000) +
               ' min — pas d’entrée avant ' + Math.ceil(CFG.zone + d / 60000) + ' min'; }
  else if (d > 0 && d <= 2 * 60000){ etat = 'z2'; txt = 'ANNONCE FORTE DANS ' + hms(d) + ' — AUCUNE ENTRÉE · ' + e.nom; }
  else if (d > 0 && d <= CFG.zone * 60000){ etat = 'z15'; txt = 'ANNONCE FORTE DANS ' + Math.ceil(d / 60000) + ' MIN — ZONE INTERDITE, PAS D’ENTRÉE · ' + e.nom; }
  if (b){ b.className = 'alerte' + (etat ? ' on ' + etat : ''); if (etat) b.textContent = txt; }
  document.body.classList.toggle('zone-news', !!etat);
  document.title = etat ? '[' + (etat === 'pub' ? 'PUBLIÉE' : hms(d)) + '] ' + titreBase : titreBase;
  CFG.alertes.forEach(function(m){
    var cle = e.t + '|' + m;
    if (d <= m * 60000 && d > m * 60000 - 90000 && !faites[cle]){ marquer(cle); alerter(e, m); }
  });
  if (d <= 0 && d > -90000 && !faites[e.t + '|0']){ marquer(e.t + '|0'); alerter(e, 0); }
}

/* Son et notifications */
var actx = null, sonOn = lire('son-or', '0') === '1';
function initAudio(){
  if (!actx){ var C = window.AudioContext || window.webkitAudioContext; if (C) actx = new C(); }
  if (actx && actx.state === 'suspended') actx.resume();
  majBoutons();
}
function bip(n, f){
  if (!sonOn || !actx) return;
  for (var i = 0; i < n; i++){
    var o = actx.createOscillator(), g = actx.createGain(), t = actx.currentTime + i * 0.3;
    o.type = 'sine'; o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.3, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.24);
    o.connect(g); g.connect(actx.destination); o.start(t); o.stop(t + 0.26);
  }
}
function alerter(e, m){
  bip(m === 0 ? 3 : (m <= 1 ? 2 : 1), m <= 1 ? 1175 : 880);
  if ('Notification' in window && Notification.permission === 'granted'){
    try { new Notification(CFG.titre || 'Terminal or', {body: m ? e.nom + ' dans ' + m + ' min : pas de nouvelle position'
                                                  : e.nom + ' publiée : attends la stabilisation', tag: e.t + m}); } catch(x){}
  }
}
function majBoutons(){
  var bs = $('#btn-son'), bn = $('#btn-notif');
  if (bs){
    var attente = sonOn && (!actx || actx.state !== 'running');
    bs.textContent = sonOn ? (attente ? 'Son : clique pour réactiver' : 'Son : activé') : 'Son : coupé';
    bs.className = sonOn ? (attente ? 'attente' : 'actif-on') : '';
  }
  if (bn){
    if (!('Notification' in window)){ bn.style.display = 'none'; }
    else {
      var p = Notification.permission;
      bn.textContent = p === 'granted' ? 'Alertes bureau : activées' : (p === 'denied' ? 'Alertes bureau : bloquées' : 'Activer les alertes bureau');
      bn.className = 'opt' + (p === 'granted' ? ' actif-on' : '');
    }
  }
}
document.addEventListener('pointerdown', function(){ if (sonOn) initAudio(); });
var bSon = $('#btn-son');
if (bSon) bSon.addEventListener('click', function(ev){
  ev.stopPropagation();
  if (sonOn && actx && actx.state === 'running'){ sonOn = false; }
  else { sonOn = true; initAudio(); setTimeout(function(){ bip(1, 660); }, 60); }
  ecrire('son-or', sonOn ? '1' : '0'); majBoutons();
});
var bNotif = $('#btn-notif');
if (bNotif) bNotif.addEventListener('click', function(){
  if ('Notification' in window && Notification.permission === 'default'){
    Notification.requestPermission().then(majBoutons);
  }
});

/* Onglets (touches 1 à 9) */
var onglet = lire('onglet-or', 'synthese');
var MEMO = {}; try { MEMO = JSON.parse(lire('sect-or', '{}')) || {}; } catch(e){ MEMO = {}; }
function activerOnglet(id){
  var sec = document.getElementById('sec-' + id), cible = null;
  if (sec && !document.getElementById('tab-' + id)){ cible = sec; id = sec.closest('.tabpanel').id.replace('tab-', ''); }
  else if (sec && sec.previousElementSibling && sec.previousElementSibling.classList.contains('ec-sec')) cible = sec;
  if (cible) setTimeout(function(){ cible.scrollIntoView({block: 'start'}); }, 80);
  if (!document.getElementById('tab-' + id)){ var p1 = document.querySelector('.tabpanel'); id = p1 ? p1.id.replace('tab-', '') : 'synthese'; }
  var pan = document.getElementById('tab-' + id), s = pan ? pan.getAttribute('data-sect') : null;
  document.querySelectorAll('.tabpanel').forEach(function(p){ p.hidden = p.id !== 'tab-' + id; });
  document.querySelectorAll('[role=tab][data-tab]').forEach(function(b){
    var on = b.getAttribute('data-tab') === id; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.classList.toggle('actif', on);
  });
  document.querySelectorAll('.onglets [data-sect]').forEach(function(b){
    var on = b.getAttribute('data-sect') === s; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.classList.toggle('actif', on);
  });
  document.querySelectorAll('.so[data-sect]').forEach(function(x){ x.hidden = x.getAttribute('data-sect') !== s; });
  if (s){ MEMO[s] = id; ecrire('sect-or', JSON.stringify(MEMO)); }
  onglet = id; ecrire('onglet-or', id);
}
function ouvrirSection(s){
  var b = document.querySelector('.onglets [data-sect="' + s + '"]'); if (!b) return false;
  var id = MEMO[s]; if (!id || !document.getElementById('tab-' + id)) id = b.getAttribute('data-premier');
  activerOnglet(id); return true;
}
document.querySelectorAll('[role=tab][data-tab]').forEach(function(b){
  b.addEventListener('click', function(){ activerOnglet(b.getAttribute('data-tab')); });
});
document.querySelectorAll('.onglets [data-sect]').forEach(function(b){
  b.addEventListener('click', function(){ ouvrirSection(b.getAttribute('data-sect')); window.scrollTo({top: 0}); });
});
document.addEventListener('keydown', function(ev){
  var t = ev.target.tagName; if (t === 'INPUT' || t === 'TEXTAREA' || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  var n = ev.key === '0' ? 10 : parseInt(ev.key, 10), tabs = document.querySelectorAll('.onglets [role=tab]');
  if (n >= 1 && n <= tabs.length){ tabs[n - 1].click(); }
});
document.addEventListener('click', function(ev){
  var a = ev.target.closest('[data-aller]'); if (!a) return;
  ev.preventDefault(); activerOnglet(a.getAttribute('data-aller'));
  document.getElementById('analyse').scrollIntoView({block:'start'});
});

/* Brief pour Claude */
var bCopie = $('#copier');
if (bCopie) bCopie.addEventListener('click', function(){
  var zone = document.getElementById('brief'), bouton = this;
  function fait(){ bouton.textContent = 'Brief copié'; setTimeout(function(){ bouton.textContent = 'Copier le brief'; }, 2500); }
  if (navigator.clipboard && window.isSecureContext){
    navigator.clipboard.writeText(zone.value).then(fait, function(){ zone.style.display = 'block'; zone.select();
      document.execCommand('copy'); zone.style.display = 'none'; fait(); });
  } else { zone.style.display = 'block'; zone.select(); document.execCommand('copy'); zone.style.display = 'none'; fait(); }
});

/* Nouvelles analyses sans recharger la page (les flux en direct continuent de tourner) */
function rafraichir(){
  if (location.protocol.indexOf('http') !== 0 || !window.fetch) return;
  fetch(location.pathname + '?t=' + Date.now(), {cache:'no-store'})
    .then(function(r){ return r.ok ? r.text() : null; })
    .then(function(html){
      if (!html) return;
      var doc = new DOMParser().parseFromString(html, 'text/html');
      var nm = doc.getElementById('maj'), cur = $('#maj');
      if (!nm || !cur || nm.getAttribute('data-maj') === cur.getAttribute('data-maj')) return;
      doc.querySelectorAll('[data-zone]').forEach(function(z){
        var c = document.querySelector('[data-zone="' + z.getAttribute('data-zone') + '"]');
        if (!c) return;
        c.innerHTML = z.innerHTML; c.classList.remove('flash'); void c.offsetWidth; c.classList.add('flash');
      });
      cur.setAttribute('data-maj', nm.getAttribute('data-maj'));
      titreBase = doc.title; chargerEv(); chargerCtx(); if (!PX.live) PX.prix = (CTX.trader && CTX.trader.ref) || CTX.prix; prixParDefaut(); majRappel(); rendreCarte(); activerOnglet(onglet); tick(); controler();
      try { document.dispatchEvent(new CustomEvent('terminal:maj')); } catch(e){}
    })
    .catch(function(){});
}
if (CFG.site){ setInterval(rafraichir, CFG.refresh * 60000); }

/* Contrôle avant l'entrée : OUI / ATTENTION / NON, plan de trade, taille et probabilités */
var CTX = {};
function chargerCtx(){ try { CTX = JSON.parse(document.getElementById('ctx').textContent) || {}; } catch(e){ CTX = {}; } }
function nbFr(x, d){ return (x == null || isNaN(x)) ? 'n.d.' : Number(x).toLocaleString('fr-FR', {minimumFractionDigits:d, maximumFractionDigits:d}); }
function lirePrix(id){ var v = ($(id) || {}).value; if (!v) return null; v = parseFloat(String(v).replace(/[ \u00a0\u202f]/g, '').replace(',', '.')); if (isNaN(v)) return null; return (ECH !== 1 && v < 1000) ? v * ECH : v; }
function Phi(x){
  var t = 1 / (1 + 0.2316419 * Math.abs(x)), d = 0.3989423 * Math.exp(-x * x / 2);
  var p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
  return x > 0 ? 1 - p : p;
}
function pToucher(dist, sigma){ return (!sigma || !(dist > 0)) ? null : Math.min(1, 2 * (1 - Phi(dist / sigma))); }
var sensCtl = 0, dernierPlan = '';
function reglagesPerso(){ try { return JSON.parse(lire(CFG.cleReglages || 'reglages-or', '{}')) || {}; } catch(e){ return {}; } }
function regles(){ var P = {}, d = CTX.compte || {}, u = reglagesPerso(); Object.keys(d).forEach(function(k){ P[k] = d[k]; });
  Object.keys(u).forEach(function(k){ if (u[k] !== '' && u[k] != null && !isNaN(u[k])) P[k] = Number(u[k]); }); return P; }
function majRappel(){}
var dlg = $('#reglages'), bReg = $('#btn-reglages');
if (dlg && bReg){
  bReg.addEventListener('click', function(){
    var u = reglagesPerso();
    dlg.querySelectorAll('input[data-cle]').forEach(function(i){ var k = i.getAttribute('data-cle'); i.value = (u[k] != null ? u[k] : ''); });
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
  });
  $('#reg-ok').addEventListener('click', function(){
    var u = {};
    dlg.querySelectorAll('input[data-cle]').forEach(function(i){ var v = String(i.value).replace(',', '.'); if (v !== '' && !isNaN(v)) u[i.getAttribute('data-cle')] = Number(v); });
    ecrire(CFG.cleReglages || 'reglages-or', JSON.stringify(u)); majRappel(); controler(); if (dlg.close) dlg.close(); else dlg.removeAttribute('open');
  });
  $('#reg-defaut').addEventListener('click', function(){ dlg.querySelectorAll('input[data-cle]').forEach(function(i){ i.value = ''; }); });
}
function controler(){
  var res = $('#ctl-res'); if (!res || !sensCtl) return;
  var sens = sensCtl, mot = sens > 0 ? 'achat' : 'vente', P = regles(), sp = P.spread || 0;
  var prix = lirePrix('#ctl-prix') || PX.prix || CTX.prix, stopU = lirePrix('#ctl-stop'), cibleU = lirePrix('#ctl-cible');
  if (!prix){ res.innerHTML = '<p class="pied">Prix indisponible : tape le prix de ta plateforme.</p>'; return; }
  var R = [], atr = CTX.atr || null, sigma = CTX.sigma || null;
  function ajout(niv, txt){ R.push([niv, txt]); }

  /* Niveaux utiles : ceux dans le sens du trade (objectifs) et derrière (protection) */
  var favor = [], prot = [];
  (CTX.niveaux || []).forEach(function(n){
    var d = (n.v - prix) * sens;
    if (d > 0.05) favor.push({lib:n.lib, v:n.v, d:d}); else if (d < -0.05) prot.push({lib:n.lib, v:n.v, d:-d});
  });
  favor.sort(function(x, y){ return x.d - y.d; }); prot.sort(function(x, y){ return x.d - y.d; });
  var minD = atr ? 0.15 * atr : 1;

  /* Stop : le tien, sinon un niveau de référence derrière la protection la plus proche */
  var stop, stopLib, stopPropose = false;
  var S15 = (CTX.structure || {})['15 min'];
  var pivotStruct = S15 ? (sens > 0 ? {v: S15.creux, lab: S15.l} : {v: S15.sommet, lab: S15.h}) : null;
  var dStruct = pivotStruct ? (prix - pivotStruct.v) * sens : null;
  if (stopU){ stop = stopU; stopLib = 'ton stop'; }
  else if (pivotStruct && dStruct >= minD && (!atr || dStruct <= 1.2 * atr)){
    stop = pivotStruct.v - sens * ((atr ? 0.05 * atr : 0.5) + sp);
    stopLib = (sens > 0 ? 'sous le dernier creux 15 min (' : 'au-dessus du dernier sommet 15 min (') + (pivotStruct.lab || '?') + ')';
    stopPropose = true;
  }
  else {
    var pr = prot.filter(function(n){ return n.d >= minD && (!atr || n.d <= 1.2 * atr); })[0];
    if (pr){ stop = pr.v - sens * ((atr ? 0.05 * atr : 0.5) + sp); stopLib = (sens > 0 ? 'sous ' : 'au-dessus de ') + pr.lib; }
    else if (atr){ stop = prix - sens * 0.35 * atr; stopLib = 'stop de volatilité (0,35 ATR)'; }
    stopPropose = true;
    /* Une poche de stops juste derrière le stop proposé sera balayée : on place le stop au-delà */
    (CTX.poches || []).forEach(function(pch){
      var dPoche = (prix - pch.v) * sens, dStop = stop != null ? (prix - stop) * sens : null;
      if (dStop != null && atr && dPoche > dStop && dPoche - dStop < 0.3 * atr){
        stop = pch.v - sens * (0.1 * atr + sp); stopLib = 'au-delà de la poche de stops (' + fpx(pch.v, 1) + ')';
      }
    });
  }
  /* Objectif : le tien, sinon le prochain niveau dans le sens du trade */
  var cible, cibleLib, ciblePropose = false, cibles = [], ref = prix;
  favor.forEach(function(n){ if (n.d >= minD && Math.abs(n.v - ref) >= minD && cibles.length < 2){ cibles.push(n); ref = n.v; } });
  if (cibleU){ cible = cibleU; cibleLib = 'ton objectif'; }
  else if (cibles.length){ cible = cibles[0].v; cibleLib = cibles[0].lib; ciblePropose = true; }
  else if (sigma){ cible = prix + sens * sigma; cibleLib = 'haut de la fourchette probable'; ciblePropose = true; }

  /* Contexte de marché et calendrier */
  if (!ouvert()) ajout('non', CFG.ferme || 'Marché de l’or fermé.');
  var now = Date.now(), e = prochain(now);
  if (e){
    var m = (e.ts - now) / 60000, av = CTX.zone ? CTX.zone[0] : 15, ap = CTX.zone ? CTX.zone[1] : 10;
    if (m <= av && m >= -ap) ajout('non', 'Zone news : ' + e.nom + (m >= 0 ? ' dans ' + Math.ceil(m) + ' min.' : ' publiée il y a ' + Math.floor(-m) + ' min.'));
    else if (m > 0 && m <= 60) ajout('att', e.nom + ' dans ' + Math.round(m) + ' min : ton trade doit être clôturé avant, sinon attends.');
  }
  var age = CTX.maj ? Math.round((Date.now() - new Date(CTX.maj).getTime()) / 60000) : null;
  if (age != null && age > 45 && ouvert()) ajout('att', 'Analyses vieilles de ' + age + ' min : niveaux et tendance peut-être dépassés.');
  var b = CTX.biais || {}, bs = b.verdict === 'Haussier' ? 1 : (b.verdict === 'Baissier' ? -1 : 0);
  var bsc = (b.total > 0 ? '+' : '') + (b.total || 0) + ' sur ' + (b.n || 0);
  if (bs === sens) ajout('ok', 'Aligné avec le biais fondamental (' + b.verdict.toLowerCase() + ', ' + bsc + ').');
  else if (bs === -sens) ajout('att', 'Contre le biais fondamental (' + b.verdict.toLowerCase() + ', ' + bsc + ').');
  else ajout('info', 'Biais fondamental neutre : pas de soutien de fond.');
  var v = CTX.vue || {};
  if (v.sens === sens) ajout('info', 'Dans le sens de la vue de marché (' + (v.direction || '').toLowerCase() + ').');
  else if (v.sens === -sens) ajout('info', 'Contre la vue de marché (' + (v.direction || '').toLowerCase() + ').');
  else ajout('info', 'Vue de marché neutre : range probable, vise des cibles courtes.');
  var S = CTX.structure || {}, s1 = S['1 heure'], s4 = S['4 heures'], s15 = S['15 min'], t = CTX.tend || {};
  var t1 = s1 ? s1.sens : (t['1 heure'] || 0), t4 = s4 ? s4.sens : (t['4 heures'] || 0);
  function etatTxt(x, nom){ return x ? nom + ' ' + x.etat.toLowerCase() + ' (' + (x.h || '?') + ' + ' + (x.l || '?') + ')' : ''; }
  var resume = [etatTxt(s1, '1 h'), etatTxt(s4, '4 h')].filter(Boolean).join(', ');
  if (t1 === sens && t4 === sens) ajout('ok', 'Structure dans ton sens : ' + resume + '.');
  else if (t1 === -sens && t4 === -sens) ajout('att', 'Contre la structure : ' + resume + ' ; trade de retournement, cible courte.');
  else ajout('info', 'Structure partagée : ' + (resume || 'n.d.') + '.');
  if (s15){
    if (sens > 0 && s15.l === 'HL' && t1 >= 0) ajout('ok', '15 min : dernier creux HL (plus haut que le précédent) : le setup de continuation à l’achat.');
    else if (sens > 0 && s15.l === 'LL') ajout('att', '15 min : dernier creux LL (plus bas) : la structure courte baisse encore, attends un HL avant d’acheter.');
    else if (sens < 0 && s15.h === 'LH' && t1 <= 0) ajout('ok', '15 min : dernier sommet LH (plus bas que le précédent) : le setup de continuation à la vente.');
    else if (sens < 0 && s15.h === 'HH') ajout('att', '15 min : dernier sommet HH (plus haut) : la structure courte monte encore, attends un LH avant de vendre.');
    if (s15.etat === 'Compression') ajout('info', '15 min en compression (LH + HL) : attends la cassure du triangle.');
    if (s15.evt && s15.evt.indexOf('CHoCH') === 0) ajout(((s15.evt.indexOf('haussier') > 0) === (sens > 0)) ? 'ok' : 'att', '15 min : ' + s15.evt + ' (changement de caractère) ' + (((s15.evt.indexOf('haussier') > 0) === (sens > 0)) ? 'dans ton sens.' : 'contre ton trade.'));
  }
  if (bs === -sens && v.sens === -sens && t4 === -sens) ajout('non', 'Tout est contre ce trade : fondamental, vue de marché et tendance 4 h.');
  /* Playbook technico-fondamental */
  var pb = CTX.playbook;
  if (pb){
    if (pb.sens === sens) ajout('ok', 'Dans le sens du playbook : ' + pb.titre + '.');
    else if (pb.sens === -sens) ajout(pb.faible ? 'info' : 'att', 'Contre le playbook du moment : ' + pb.titre + '.');
    else if (pb.cas === 'range') ajout('info', 'Marché en range : vise le POC ou le VWAP, pas une cassure.');
    else if (pb.cas === 'compression_annonce') ajout('att', 'Compression avant une annonce forte : le playbook conseille d’attendre la cassure après la publication.');
    else if (pb.cas.indexOf('divergence') === 0) ajout('info', pb.titre + ' : scalp court seulement, cible proche.');
  }
  /* Zone de confluence : entrer là où le prix réagit, pas au milieu du mouvement */
  var confs = CTX.confluences || [], zDans = null, zProche = null;
  confs.forEach(function(z){
    var tolZ = atr ? 0.03 * atr : 0.5;
    if (prix >= z.bas - tolZ && prix <= z.haut + tolZ){ if (!zDans || z.score > zDans.score) zDans = z; }
    var d = Math.min(Math.abs(prix - z.bas), Math.abs(prix - z.haut));
    if (!zProche || d < zProche.d) zProche = {z: z, d: d};
  });
  if (zDans){
    ajout(zDans.score >= 5 ? 'ok' : 'info', 'Entrée sur une zone de confluence (score ' + nbFr(zDans.score, 1) + ' : ' + zDans.elements.join(', ') + ') : attends la réaction du prix sur la zone.');
  } else if (zProche && atr && zProche.d > 0.25 * atr){
    ajout('att', 'Entrée loin de toute zone de confluence (la plus proche à ' + nbFr(zProche.d, 1) + ' ' + UD + ', ' + fpx(zProche.z.bas, 1) + '–' + fpx(zProche.z.haut, 1) + ') : risque d’entrer au milieu du mouvement.');
  }
  /* Position par rapport au VWAP et à ses bandes (une seule lecture, selon le contexte) */
  if (CTX.vwap){
    var zv = CTX.vwap_sigma ? (prix - CTX.vwap) / CTX.vwap_sigma : ((prix - CTX.vwap) > 0 ? 0.5 : -0.5), zs = zv * sens;
    var ztxt = CTX.vwap_sigma ? ' (' + (zv > 0 ? '+' : '') + nbFr(zv, 1) + ' σ du VWAP)' : '';
    if (zs >= 2) ajout('att', (sens > 0 ? 'Achat' : 'Vente') + ' en extension' + ztxt + ' : zone où les desks prennent leurs profits.');
    else if (zs > 0) ajout('ok', 'Prix du bon côté du VWAP' + ztxt + ' : le flux du jour va dans ton sens.');
    else if (zs > -1) ajout('info', 'Prix de l’autre côté du VWAP' + ztxt + ' : ' + mot + ' contre le flux du jour ; attends une reprise du VWAP ou une zone forte.');
    else if (CTX.playbook && CTX.playbook.sens === sens) ajout('ok', (sens > 0 ? 'Achat en décote' : 'Vente en prime') + ztxt + ' dans le sens du playbook : l’entrée sur repli typique des desks.');
    else ajout('info', (sens > 0 ? 'Achat en décote' : 'Vente en prime') + ztxt + ' contre le flux du jour : rebond possible vers le VWAP, cible courte.');
  }
  if (CTX.foule != null){
    var avecFoule = sens > 0 ? CTX.foule : 100 - CTX.foule, verbe = sens > 0 ? 'achètes' : 'vends';
    if (avecFoule >= 65) ajout('att', 'Tu ' + verbe + ' avec la foule (' + nbFr(avecFoule, 0) + ' % des traders OANDA dans ton sens) : carburant limité, risque de purge.');
    else if (avecFoule <= 35) ajout('ok', 'Tu ' + verbe + ' contre la foule (' + nbFr(avecFoule, 0) + ' % des traders OANDA dans ton sens) : le positionnement joue pour toi.');
  }
  (CTX.inter || []).forEach(function(l){
    if (l.signal === 'neutre') return;
    var pour = (l.signal === 'force') === (sens > 0);
    ajout(pour ? 'ok' : 'att', l.lib + ' : ' + (l.signal === 'force' ? 'force' : 'faiblesse') + ' relative ' + (CFG.rel || 'de l’or face au dollar et aux taux') + ' (' +
      (l.residu > 0 ? '+' : '') + nbFr(l.residu, 2) + ' %)' + (pour ? ', dans ton sens.' : ', contre ton trade.'));
  });
  if (CTX.pct_atr != null){
    if (CTX.pct_atr >= 100) ajout('att', 'Amplitude du jour déjà dépassée (' + nbFr(CTX.pct_atr, 0) + ' % de l’ATR) : extension moins probable.');
    else if (CTX.pct_atr >= 80) ajout('info', nbFr(CTX.pct_atr, 0) + ' % de l’amplitude habituelle déjà faite.');
  }
  if (CTX.slots && CTX.moy_jour){
    var hp = parties('Europe/Paris').h, sl = CTX.slots[Math.floor(hp * 4) % 96];
    if (sl != null && sl < 0.6 * CTX.moy_jour) ajout('info', 'Créneau habituellement calme : mouvement lent à attendre.');
    else if (sl != null && sl > 1.5 * CTX.moy_jour) ajout('info', 'Créneau habituellement très agité : stops à distance du bruit.');
  }
  if (favor.length && atr && favor[0].d < 0.25 * atr)
    ajout('att', favor[0].lib + ' à ' + nbFr(favor[0].d, 1) + ' ' + UD + ' seulement : zone de réaction juste devant toi.');

  /* Concepts avancés : premium / discount, balayages, déclencheur, divergences, kill zones */
  var AV = CTX.avances;
  if (AV){
    if (AV.pd){
      var bonne = sens > 0 ? 'discount' : 'premium', mauvaise = sens > 0 ? 'premium' : 'discount';
      if (AV.pd.zone === bonne) ajout('ok', (sens > 0 ? 'Achat en discount' : 'Vente en premium') + ' (' + nbFr(AV.pd.pos, 0) + ' % du range 1 h) : le bon côté du range.');
      else if (AV.pd.zone === mauvaise) ajout('att', (sens > 0 ? 'Achat en premium' : 'Vente en discount') + ' (' + nbFr(AV.pd.pos, 0) + ' % du range 1 h) : les pros ' + (sens > 0 ? 'achètent en discount' : 'vendent en premium') + '.');
    }
    (AV.balayages || []).slice(0, 2).forEach(function(bl){
      var txt = 'Balayage ' + (bl.sens > 0 ? 'sous ' : 'au-dessus de ') + bl.lib.toLowerCase() + ' (' + fpx(bl.niveau, 1) + ') il y a ' + (bl.age + 1) + ' bougie(s) 15 min';
      if (bl.sens === sens) ajout('ok', txt + ' : liquidité prise dans le bon sens, setup de retournement en ta faveur.');
      else ajout('att', txt + ' : rejet contre ton trade.');
    });
    if (AV.declencheur){
      if (AV.declencheur.sens === sens) ajout('ok', 'Déclencheur : ' + AV.declencheur.nom.toLowerCase() + ' sur la dernière bougie 15 min.');
      else ajout('att', 'Dernière bougie 15 min contraire : ' + AV.declencheur.nom.toLowerCase() + '.');
    }
    (AV.divergences || []).forEach(function(dv){
      if (dv.sens === -sens) ajout('att', 'RSI ' + dv.nom + ' : ' + dv.texte + ', essoufflement contre ton trade.');
      else ajout('ok', 'RSI ' + dv.nom + ' : ' + dv.texte + ', dans ton sens.');
    });
    ajout('info', AV.kz ? 'En kill zone de ' + AV.kz + ' : liquidité et mouvements directionnels maximaux.' : 'Hors kill zone : mouvements souvent plus lents, cibles plus courtes.');
  }

  /* Poches de stops : chasse aux stops côté protection, aimant côté objectif */
  var aimant = false;
  (CTX.poches || []).slice().sort(function(x, y){ return Math.abs(x.v - prix) - Math.abs(y.v - prix); }).forEach(function(pch){
    var d = (pch.v - prix) * sens;
    if (d > 0 && atr && d <= 1.5 * atr && !aimant && (aimant = true)) ajout('info', pch.lib + ' à ' + fpx(pch.v, 1) + ' (' + nbFr(d, 1) + ' ' + UD + ') : cible naturelle, le prix est souvent attiré vers la liquidité.');
    if (d < 0 && stop != null && atr){
      var dPoche = -d, dStop = (prix - stop) * sens;
      if (dStop < dPoche && dPoche - dStop < 0.3 * atr)
        ajout('att', 'Ton stop (' + fpx(stop, 1) + ') est juste avant une poche de stops (' + fpx(pch.v, 1) + ') : zone typique de chasse aux stops. Place-le au-delà (' + fpx(pch.v - sens * 0.1 * atr, 1) + ') ou attends le balayage.');
      else if (dStop > dPoche && dStop - dPoche < 0.6 * atr)
        ajout('ok', 'Stop au-delà de la poche de stops (' + fpx(pch.v, 1) + ') : protégé d’un balayage.');
    }
  });

  /* Plan de trade : risque, gain, taille, probabilités */
  var rDist = stop != null ? (prix - stop) * sens : null, gDist = cible != null ? (cible - prix) * sens : null;
  var plan = '', proba = '', taille = null, rr = null;
  if (rDist != null && rDist <= 0) ajout('non', 'Stop du mauvais côté du prix.');
  else if (gDist != null && gDist <= 0) ajout('non', 'Objectif du mauvais côté du prix.');
  else if (rDist != null){
    var rEff = rDist + sp, gEff = gDist != null ? gDist - sp : null;
    if (atr && rDist < 0.15 * atr) ajout('att', 'Stop très serré (' + nbFr(rDist, 1) + ' ' + UD + ', moins de 15 % de l’ATR) : risque d’être sorti par le bruit.');
    if (sigma && rDist > 1.5 * sigma) ajout('info', 'Stop large face à la volatilité attendue sur ' + (CTX.horizon || 4) + ' h (±' + nbFr(sigma, 0) + ' ' + UD + ').');
    var risque = (P.capital || 0) * (P.risque_pct || 0) / 100;
    taille = Math.floor(risque / (rEff * (P.once_par_lot || 100)) * 100) / 100;
    if (taille < 0.01) ajout('att', 'Stop trop large pour ton risque par trade : même 0,01 lot dépasse ' + nbFr(risque, 0) + ' $.');
    if (gEff != null){
      rr = gEff / rEff;
      if (rr < 1) ajout('att', 'Gain / risque de ' + nbFr(rr, 2) + ' (spread compris) : il faut gagner plus d’une fois sur deux.');
      else ajout('ok', 'Gain / risque de ' + nbFr(rr, 2) + ' (spread compris).');
      var pAvant = rEff / (rEff + gEff), pT = pToucher(gDist, sigma);
      proba = '<p class="repere"><b>Repère statistique</b> (marche au hasard, volatilité des 60 derniers jours) : sans avantage, l’objectif serait atteint avant le stop '
        + nbFr(pAvant * 100, 0) + ' % du temps' + (pT != null ? ', et touché dans les ' + (CTX.horizon || 4) + ' h ' + nbFr(pT * 100, 0) + ' % du temps' : '')
        + '. Ton setup doit donc gagner <b>plus de ' + nbFr(pAvant * 100, 0) + ' %</b> de ses trades à ce ratio pour être rentable.</p>';
    }
    plan = '<div class="plan-trade">' +
      '<div class="pt"><span>Stop' + (stopPropose ? ' proposé' : '') + '</span><b>' + fpx(stop, 1) + '</b><small>' + esc(stopLib) + ' · ' + nbFr(rDist, 1) + ' ' + UD + '</small></div>' +
      '<div class="pt"><span>Objectif' + (ciblePropose ? ' proposé' : '') + '</span><b>' + (cible != null ? fpx(cible, 1) : 'n.d.') + '</b><small>' + esc(cibleLib || '') + (gDist != null ? ' · ' + nbFr(gDist, 1) + ' ' + UD : '') + '</small></div>' +
      '<div class="pt"><span>Gain / risque</span><b>' + (rr != null ? nbFr(rr, 2) : 'n.d.') + '</b><small>spread de ' + nbFr(sp, ECH === 1 ? 2 : 1) + ' ' + UD + ' inclus</small></div>' +
      '<div class="pt"><span>Taille</span><b>' + nbFr(Math.max(taille, 0), 2) + ' lot</b><small>risque ' + nbFr(risque, 0) + ' $ (' + nbFr(P.risque_pct, 1) + ' %)</small></div>' +
      '</div>' + (cibles.length > 1 && !cibleU ? '<p class="pied">Objectif suivant : ' + esc(cibles[1].lib) + ' (' + fpx(cibles[1].v, 1) + ').</p>' : '') +
      ((stopPropose || ciblePropose) ? '<p class="pied">Stop et objectif proposés = niveaux de référence du terminal ; ta structure technique décide.</p>' : '');
  }

  /* Verdict et note du setup */
  var n = {non:0, att:0, ok:0, info:0}; R.forEach(function(x){ n[x[0]]++; });
  var verdict = n.non ? ['non', 'NON'] : (n.att ? ['att', 'ATTENTION'] : ['oui', 'OUI']);
  var score = 60 + 8 * n.ok - 12 * n.att + (rr != null ? (rr >= 1.5 ? 10 : (rr < 1 ? -10 : 0)) : 0);
  var note = n.non ? 'D' : (score >= 80 ? 'A' : (score >= 60 ? 'B' : 'C'));
  var groupes = [['non', 'Bloquant', '✕'], ['att', 'Vigilance', '!'], ['ok', 'Favorable', '✓'], ['info', 'À savoir', '·']];
  var liste = groupes.map(function(g){
    var l = R.filter(function(x){ return x[0] === g[0]; }); if (!l.length) return '';
    return '<div class="groupe"><div class="k">' + g[1] + ' (' + l.length + ')</div><ul class="raisons">' +
      l.map(function(x){ return '<li><span class="i-' + x[0] + '">' + g[2] + '</span><span>' + esc(x[1]) + '</span></li>'; }).join('') + '</ul></div>';
  }).join('');
  var ia = CTX.ia && CTX.ia[mot] ? '<div class="avis-ia"><div class="k">L’analyste IA pour une ' + mot + ' · ' + esc(CTX.ia.quand || '') + '</div><p>' + esc(CTX.ia[mot]) + '</p></div>' : '';
  res.innerHTML = '<div class="verdict-ctl ' + verdict[0] + '">' + verdict[1] + ' <small>' + mot + ' à ' + fpx(prix, 2) + ' · note ' + note + '</small></div>' +
    '<p class="pied">' + n.non + ' bloquant, ' + n.att + ' vigilance, ' + n.ok + ' favorable.' + (age != null ? ' Niveaux du relevé d’il y a ' + age + ' min.' : '') + '</p>' +
    plan + proba + liste + ia +
    '<div class="ctl-actions"><button type="button" id="copier-plan">Copier le plan</button></div>' +
    '<p class="pied">Contrôle du contexte, pas un conseil : la décision reste la tienne.</p>';
  dernierPlan = [mot.toUpperCase() + ' ' + (CFG.sym || 'XAU/USD') + ' · contrôle ' + verdict[1] + ' (note ' + note + ') · ' + new Date().toLocaleString('fr-FR'),
    'Entrée ' + fpx(prix, 2) + (stop != null ? ' · stop ' + fpx(stop, 1) + ' (' + stopLib + ')' : '') + (cible != null ? ' · objectif ' + fpx(cible, 1) + ' (' + cibleLib + ')' : ''),
    (rr != null ? 'Gain / risque ' + nbFr(rr, 2) : '') + (taille != null ? ' · taille ' + nbFr(Math.max(taille, 0), 2) + ' lot' : '')]
    .concat(R.map(function(x){ return '- ' + x[1]; })).join('\\n');
}
document.querySelectorAll('.ctl-boutons button').forEach(function(bt){
  bt.addEventListener('click', function(){
    sensCtl = parseInt(bt.getAttribute('data-sens'), 10);
    document.querySelectorAll('.ctl-boutons button').forEach(function(x){ x.classList.toggle('on', x === bt); });
    controler();
  });
});
['#ctl-prix', '#ctl-stop', '#ctl-cible'].forEach(function(id){ var el = $(id); if (el) el.addEventListener('input', controler); });
document.addEventListener('click', function(ev){
  if (!ev.target || ev.target.id !== 'copier-plan') return;
  var bt = ev.target;
  function fait(){ bt.textContent = 'Plan copié'; setTimeout(function(){ bt.textContent = 'Copier le plan'; }, 2000); }
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(dernierPlan).then(fait, function(){});
});
document.addEventListener('keydown', function(ev){
  var tg = ev.target.tagName; if (tg === 'INPUT' || tg === 'TEXTAREA' || ev.metaKey || ev.ctrlKey || ev.altKey) return;
  var k = (ev.key || '').toLowerCase();
  if (dlg && dlg.open) return;
  if (k === 'a' || k === 'v'){ var bt = $('.ctl-boutons .' + (k === 'a' ? 'achat' : 'vente')); if (bt) bt.click(); }
});
setInterval(function(){ if (sensCtl) controler(); }, 20000);
function prixParDefaut(){ var el = $('#ctl-prix'); if (el && (PX.prix || CTX.prix)){ el.placeholder = fpx(PX.prix || CTX.prix, 2); el.title = CFG.titrePrix || 'Prix XAU/USD en direct (XAUS) : tu peux le remplacer par celui de ta plateforme'; } }

/* Prix XAU/USD en direct : même source (XAUS) que la référence de l'analyse */
var PX = {prix: (CTX.trader && CTX.trader.ref) || CTX.prix, t: null, live: false};
function affichePrix(){
  var el = $('#px-live'), bg = $('#px-badge'), ag = $('#px-age');
  if (el && PX.prix) el.textContent = fpx(PX.prix, 2);
  var tp = $('#tr-px'); if (tp && PX.prix) tp.textContent = fpx(PX.prix, 2);
  [bg, $('#tr-badge')].forEach(function(x){ if (x){ x.textContent = PX.live ? 'LIVE' : 'DIFFÉRÉ'; x.className = 'fr ' + (PX.live ? 'live' : 'differe'); } });
  if (ag) ag.textContent = PX.t ? 'il y a ' + Math.max(0, Math.round((Date.now() - PX.t) / 1000)) + ' s · ' + (PX.src || CFG.src || 'XAUS') : 'référence de l’analyse';
  document.querySelectorAll('.niv-c td.dist').forEach(function(td){
    var v = parseFloat(td.getAttribute('data-v')), d = v - PX.prix;
    td.textContent = (d > 0 ? '+' : '') + nbFr(d, 1); td.className = 'num dist flat';
  });
  var cp = $('#ctl-prix'); if (cp) cp.placeholder = fpx(PX.prix, 2) + (PX.live ? ' (live)' : '');
  majTrader();
}
function majPrixListe(i){
  var L = CFG.live || [];
  if (i >= L.length){ PX.live = false; affichePrix(); return; }
  var s = L[i];
  fetch(s.url, {cache: 'no-store'})
    .then(function(r){ if (!r.ok) throw 0; return r.json(); })
    .then(function(j){
      var v = j; s.chemin.forEach(function(k){ v = (v == null) ? v : (k === '*' ? v[Object.keys(v)[0]] : v[k]); });
      var p = Number(v) * ECH, ref = (CTX.trader && CTX.trader.ref) || CTX.prix;
      if (!(p > 0) || (ref && Math.abs(p / ref - 1) > 0.02)) throw 0;  /* garde-fou : prix aberrant */
      PX = {prix: p, t: Date.now(), live: true, src: s.nom}; affichePrix();
    })
    .catch(function(){ majPrixListe(i + 1); });
}
function majPrix(){
  if (!window.fetch) return;
  if (CFG.live) return majPrixListe(0);
  fetch('https://xaus.com/api/v1/spot?compact=1', {cache: 'no-store'})
    .then(function(r){ if (!r.ok) throw 0; return r.json(); })
    .then(function(j){
      var p = Number(j.spot_usd_oz); if (!(p > 0)) throw 0;
      var st = j.data_state || {};
      PX = {prix: p, t: new Date(st.as_of || j.price_as_of || j.updated_at || Date.now()).getTime(), live: st.status !== 'stale', src: 'XAUS'};
      affichePrix();
    })
    .catch(function(){
      fetch('https://api.goldprice.dev/v1/prices?symbol=XAU-USD-SPOT', {cache: 'no-store'})
        .then(function(r){ if (!r.ok) throw 0; return r.json(); })
        .then(function(j){ var p = Number(((j.symbols || [])[0] || {}).price); if (!(p > 0)) throw 0;
          PX = {prix: p, t: Date.now(), live: true, src: 'goldprice.dev'}; affichePrix(); })
        .catch(function(){ PX.live = false; affichePrix(); });
    });
}

/* Fiche Trader : signal et action recalculés en direct */
function poseTuile(el, val, sub, cls){
  if (!el) return;
  el.className = 'tu ' + cls + (el.id === 'tr-action' ? ' large' : '');
  el.querySelector('b').textContent = val; el.querySelector('small').textContent = sub || '';
}
function majTrader(){
  var T = CTX.trader || {}, sig = $('#tr-signal'), act = $('#tr-action'), nw = $('#tr-news');
  if (!sig || !act) return;
  var px = PX.prix, now = Date.now(), e = prochain(now), A = CTX.avert || 30;
  if (nw){
    if (e){ var dn = e.ts - now; nw.querySelector('small').textContent = dn > 0 ? 'dans ' + (dn > 86400000 ? Math.floor(dn / 86400000) + ' j ' + hms(dn % 86400000) : hms(dn)) : 'publiée';
            nw.className = 'tu ' + (dn > 0 && dn <= A * 60000 ? 'warn' : ''); }
  }
  if (!ouvert()){
    var ny = parties('America/New_York'), weekend = CFG.fx || ny.j === 'Sat' || (ny.j === 'Fri' && ny.h >= 17) || (ny.j === 'Sun' && ny.h < 18);
    poseTuile(sig, 'aucun', 'marché fermé', 'flat');
    poseTuile(act, 'Marché fermé', weekend ? 'réouverture dimanche soir (minuit, heure de Paris)' : 'pause quotidienne d’une heure : réouverture à minuit (heure de Paris)', 'flat');
    return;
  }
  if (e){
    var m = (e.ts - now) / 60000;
    if (m <= A && m >= -10){
      poseTuile(sig, 'aucun', 'annonce majeure', 'warn');
      poseTuile(act, m >= 0 ? 'Annonce forte dans ' + Math.ceil(m) + ' min : pas d’entrée' : 'Annonce forte publiée : attendre', e.nom, 'warn');
      return;
    }
  }
  var sens = T.sens || 0, z = T.zone;
  if (!sens || !z){
    var msg = {attente: 'Attendre : pas d’avantage net', range: 'Jouer les extrémités du range', compression_annonce: 'Attendre la cassure après l’annonce',
               divergence_haussiere: 'Attendre un CHoCH haussier en 1 h', divergence_baissiere: 'Attendre un CHoCH baissier en 1 h'}[T.cas] || 'Attendre un setup clair';
    poseTuile(sig, 'aucun', '', 'flat'); poseTuile(act, msg, T.setup || '', 'warn'); return;
  }
  if ((px - T.stop) * sens < 0){
    poseTuile(sig, 'aucun', '', 'flat'); poseTuile(act, 'Setup invalidé', 'prix au-delà du stop ' + fpx(T.stop, 1) + ' : attendre le prochain playbook', 'warn'); return;
  }
  var tol = 0.5;
  if (px >= z.bas - tol && px <= z.haut + tol){
    var c = T.confirmations_presentes || [];
    if (c.length){
      poseTuile(sig, sens > 0 ? 'ACHAT' : 'VENTE', 'confirmation : ' + c.join(', '), sens > 0 ? 'up' : 'down');
      poseTuile(act, 'Signal présent : vérifie le contrôle et exécute ton plan', 'confirmation sur la dernière bougie 15 min', sens > 0 ? 'up' : 'down');
    } else {
      poseTuile(sig, 'en attente', 'prix dans la zone', 'warn');
      poseTuile(act, 'Attendre la confirmation', 'bougie 15 min de rejet (avalement, pin bar) ou ' + (sens > 0 ? 'HL' : 'LH') + ' en 15 min', 'warn');
    }
    return;
  }
  var ecart = sens > 0 ? px - z.haut : z.bas - px;
  if (ecart > 0){
    poseTuile(sig, 'aucun', '', 'flat');
    poseTuile(act, 'Attendre un retour dans la zone ' + fpx(z.bas, 1) + '–' + fpx(z.haut, 1), 'encore ' + nbFr(ecart, 1) + ' ' + UD + ' · ne pas courir après le prix', 'warn');
  } else {
    poseTuile(sig, 'en attente', 'prix au-delà de la zone, stop intact', 'warn');
    poseTuile(act, 'Attendre une reprise de la zone', 'clôture 15 min de retour dans ' + fpx(z.bas, 1) + '–' + fpx(z.haut, 1), 'warn');
  }
}

/* Modes Trader (simple) et Analyst (complet) */
function appliquerMode(m){
  document.body.classList.toggle('mode-trader', m === 'trader');
  var bm = $('#btn-mode'); if (bm) bm.textContent = 'Mode : ' + (m === 'trader' ? 'Trader' : 'Analyst');
  ecrire('mode-or', m);
}
var bMode = $('#btn-mode');
if (bMode) bMode.addEventListener('click', function(){ appliquerMode(document.body.classList.contains('mode-trader') ? 'analyst' : 'trader'); });
appliquerMode(lire('mode-or', 'trader'));

/* Badges « il y a X min » */
function majBadges(){
  document.querySelectorAll('.fr.rel').forEach(function(el){
    var t = new Date(el.getAttribute('data-t')).getTime(); if (!t) return;
    var m = Math.max(0, Math.round((Date.now() - t) / 60000));
    el.textContent = 'il y a ' + (m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + pad(m % 60));
    el.classList.toggle('differe', m > 45);
  });
}

/* Masque le texte d'attente des flux en direct une fois chargés */
function fluxCharges(){ document.querySelectorAll('.tv').forEach(function(el){ if (el.querySelector('iframe')) el.classList.add('charge'); }); }
setInterval(fluxCharges, 1500);

/* Accès pour les autres modules de la page (couche temps réel, journal) */
window.terminalOr = {ctx: function(){ return CTX; }, px: function(){ return PX; }, ouvert: ouvert,
  prochain: function(){ return prochain(Date.now()); }, bip: bip, onglet: activerOnglet, section: ouvrirSection};
function bouclePrix(){ majPrix(); setTimeout(bouclePrix, CFG.live ? 60000 : (document.hidden ? 30000 : 20000)); }
chargerEv(); chargerCtx(); if (!PX.prix) PX.prix = (CTX.trader && CTX.trader.ref) || CTX.prix; prixParDefaut(); majRappel(); affichePrix(); bouclePrix(); activerOnglet(onglet); rendreCarte(); majBoutons(); tick(); setInterval(tick, 1000);
})();
"""


METHODE = [
    ("Le biais fondamental", [
        "Neuf règles votent chacune -1, 0 ou +1 à partir des variations sur 5 séances : taux réel 10 ans, dollar, "
        "taux 2 ans, défiance envers les actifs US, pétrole, positionnement des fonds, flux ETF, liquidité nette et "
        "tension sur l'or physique. Score de +2 ou plus : haussier. -2 ou moins : baissier. Sinon : neutre.",
        "Le biais indique dans quel sens le vent souffle. Il ne donne ni le point d'entrée ni le moment : c'est le rôle "
        "de ton analyse technique."]),
    ("Le régime de marché", [
        "Le terminal compare les corrélations sur 20 jours et les mouvements récents pour identifier ce qui pilote l'or : "
        "taux et dollar, flux et banques centrales, refuge, fuite vers la qualité, défiance envers les actifs US ou "
        "liquidation. Le régime dit quels indicateurs écouter en priorité."]),
    ("La décomposition du mouvement", [
        "Une régression sur 60 jours estime la sensibilité de l'or au dollar, au taux 10 ans et au pétrole. Appliquée "
        "à la dernière séance, elle donne le mouvement que ces trois facteurs expliquent. L'écart restant vient de ce "
        "que le modèle ne voit pas : achats physiques, banques centrales, géopolitique, positionnement."]),
    ("Les σ (écarts-types)", [
        "Un mouvement de 2 σ est deux fois plus grand que la variation quotidienne habituelle des 60 derniers jours. "
        "C'est la façon la plus simple de comparer un mouvement de taux et un mouvement de pétrole."]),
    ("Les probabilités Fed", [
        "Les futures fed funds cotent le taux moyen attendu chaque mois. En comparant les mois avant et après chaque "
        "réunion, on en déduit le changement de taux attendu, puis une probabilité de hausse ou de baisse de 25 pb. "
        "Méthode proche de celle du CME FedWatch, donc des écarts de quelques points sont normaux."]),
    ("La liquidité nette", [
        "Bilan de la Fed moins le compte du Trésor et le reverse repo : c'est l'argent réellement disponible dans le "
        "système financier. Sa hausse soutient les actifs, sa baisse les pénalise, avec un effet plus lent que les taux."]),
    ("La structure du marché de l'or", [
        "Normalement, un contrat lointain coûte plus cher qu'un contrat proche, de l'ordre du taux d'intérêt (SOFR). "
        "Si l'écart est nettement plus faible, c'est que l'or physique est rare et cher à emprunter : signe de demande "
        "physique forte, souvent liée aux banques centrales ou à l'Asie."]),
    ("Les niveaux de séance", [
        "Plus haut, plus bas et clôture de la veille ; pivots classiques (P = (haut + bas + clôture) / 3) ; VWAP, le "
        "prix moyen pondéré par les volumes du jour ; ATR 14 jours, l'amplitude quotidienne moyenne. Ces niveaux sont en "
        "future COMEX, puis convertis en XAU/USD spot grâce à l'écart future-spot mesuré à chaque mise à jour. "
        "DECALAGE_CFD permet d'ajouter le petit écart propre à ton broker."]),
    ("Le mode Trader", [
        "La page principale résume tout en une fiche : Bias (le fondamental), Signal (y a-t-il une entrée maintenant ?), "
        "Action (ce qu'il faut faire), Setup (le playbook), Entry zone (la meilleure zone de confluence dans le sens du "
        "playbook), Confirmation à attendre, Stop (au-delà de la zone, ou derrière le dernier sommet ou creux 1 h), TP1 et "
        "TP2 (zones suivantes), R:R (spread compris) et la prochaine news.",
        "Le biais n'est pas un signal : un biais baissier avec le prix loin de la zone donne « Signal : aucun, Action : "
        "attendre un retour dans la zone ». Le signal n'apparaît que quand le prix est dans la zone et qu'une confirmation "
        "est présente (bougie de rejet, balayage de liquidité, CHoCH en 15 min). Trente minutes avant une annonce forte, "
        "tout setup est à éviter. Le bouton Mode passe de la vue Trader (simple) à la vue Analyst (complète)."]),
    ("Un seul prix de référence", [
        "Le prix XAU/USD affiché en haut vient de XAUS (spot, mis à jour chaque minute) et sert partout : fiche Trader, "
        "contrôle, distances aux niveaux. Les analyses sont calculées sur le future COMEX, puis converties en spot avec "
        "l'écart mesuré au même instant grâce à l'historique minute par minute de XAUS. Le graphique TradingView reste un "
        "flux séparé (OANDA), dont le prix peut différer de quelques centimes.",
        "Badges : LIVE = en direct ; « il y a X min » = relevé du robot (toutes les 15 min) ; DAILY = donnée publiée une "
        "fois par jour ; WEEKLY = une fois par semaine. DIFFÉRÉ signale que le direct est momentanément indisponible."]),
    ("Intermarket et Gold Relative Strength", [
        "L'or est comparé au dollar (DXY), au taux 2 ans et au taux réel 10 ans, sur 1 h, 4 h, 1 jour et 5 jours. Si les "
        "moteurs vont dans le même sens et que l'or suit : CONFIRMED. S'il va à l'opposé : DIVERGENCE, souvent le signal "
        "le plus intéressant (demande ou offre de fond). Sinon : MIXED.",
        "Le Gold Relative Strength (-100 à +100) mesure l'écart entre ce que l'or a fait et ce que le dollar et les taux "
        "expliquent, normalisé par la volatilité. Au-dessus de +25, l'or est plus fort que ses moteurs ; sous -25, plus faible."]),
    ("Le moteur de régimes et l'Event Reaction Engine", [
        "Six forces sont mesurées : taux et dollar, appétit pour le risque, inflation, liquidité, stress financier, flux. "
        "Chacune a une intensité de 0 à 100 et un effet sur l'or ; la plus intense est le régime dominant.",
        "Après chaque CPI, NFP, PCE ou décision de la Fed, le terminal affiche le consensus, le réel, le sens de la surprise "
        "et la réaction du dollar, du taux 2 ans et de l'or à 15 min et 1 h, puis indique si la réaction est conforme, "
        "inverse ou absente."]),
    ("L'analyse technique retenue, et pourquoi", [
        "Le terminal ne garde que ce qui a fait ses preuves ou que les professionnels surveillent réellement. La tendance "
        "et le momentum sur 1 à 6 mois sont l'effet technique le mieux documenté par la recherche, sur l'or comme sur les "
        "autres marchés. La volatilité est persistante : une période comprimée précède souvent une expansion.",
        "Les niveaux comptent parce que tout le monde les regarde : VWAP et ses bandes (référence d'exécution des "
        "institutions), profil de volume, plus haut et plus bas de la veille et de la semaine, chiffres ronds, poches de "
        "liquidité. La structure de marché (sommets et creux, cassures BOS et CHoCH) donne les niveaux d'invalidation. Le "
        "range asiatique et les fixings de Londres concentrent les flux propres à l'or.",
        "Les croisements d'indicateurs et les figures de chandeliers pris isolément n'ont pas d'avantage démontré : le "
        "RSI n'est utilisé que comme mesure d'extension."]),
    ("Liquidité, FVG, order blocks, OTE, premium / discount", [
        "Outils de localisation très utilisés en trading intraday. Les FVG sont les trous laissés par une bougie très "
        "directionnelle, que le prix revient souvent combler. Les order blocks sont la dernière bougie opposée avant une "
        "impulsion qui a cassé la structure. La zone OTE est le retracement de 61,8 à 78,6 % de la dernière impulsion. "
        "Premium et discount situent le prix dans le range 1 h. Les sommets et creux égaux sont de la liquidité évidente, "
        "et un balayage est une mèche qui perce un de ces niveaux puis se referme de l'autre côté.",
        "Leur efficacité n'est pas démontrée isolément : ils entrent dans les zones de confluence avec un poids modéré, "
        "et le contrôle avant l'entrée les utilise comme confirmations, jamais comme signal unique."]),
    ("Le playbook technico-fondamental", [
        "Le fondamental (biais) donne le sens du vent, la technique (score de -1 à +1 : tendance, momentum, structure, "
        "position au VWAP) dit si le prix le suit. Les neuf combinaisons de la matrice donnent le type de trade qui a un "
        "avantage : acheter dans la tendance quand les deux sont haussiers (depuis 2022, acheter la cassure a mieux marché qu'attendre un repli), vendre seulement en tendance baissière nette et à taille réduite quand les deux sont baissiers, "
        "attendre un changement de structure en cas de divergence, jouer les extrémités en range, attendre la cassure "
        "quand la volatilité est comprimée avant une annonce.",
        "Chaque playbook donne une zone d'entrée, un déclencheur, des objectifs et un niveau d'invalidation. Le contrôle "
        "avant l'entrée vérifie que ton trade va dans son sens et part d'une zone de confluence."]),
    ("Les zones de confluence", [
        "Tous les niveaux proches du prix (veille, VWAP et bandes, profil de volume, pivots, moyennes 20 et 50 en 1 h et "
        "4 h, derniers sommets et creux, range asiatique, poches de liquidité, chiffres ronds) sont regroupés quand ils "
        "se superposent à moins de 6 % de l'ATR. Chaque niveau a un poids selon son importance ; une zone de score 5 ou "
        "plus rassemble plusieurs repères majeurs. Une entrée loin de toute zone déclenche une vigilance."]),
    ("La vue de marché (où va le marché)", [
        "Un score de -1 à +1 combine quatre composantes : le biais fondamental (35 %), le score technique (35 % : tendance "
        "multi-unités, momentum, structure, position au VWAP), le momentum du jour, c'est-à-dire la position face au VWAP et la variation depuis l'ouverture "
        "(15 %), et le sentiment : positionnement et flux des fonds, ETF, ton des titres, demande de fond (15 %).",
        "Au-dessus de +0,2 la vue est haussière, sous -0,2 baissière, entre les deux neutre. Mesurée sur 1 241 prévisions (automne 2026, or en baisse), elle a vu juste 58 % du temps, "
        "exactement comme « toujours vendre » : c'est un contexte, pas un signal.",
        "La fourchette probable vient de la volatilité réellement observée à ces heures-là sur 60 jours : le prix y reste "
        "environ deux fois sur trois. Les scénarios s'appuient sur les niveaux de séance les plus proches."]),
    ("Le contrôle avant l'entrée", [
        "Il vérifie ton idée de trade contre le contexte : zone news (NON), trade contre tout "
        "(NON), contre le biais, la vue ou la tendance (ATTENTION), amplitude du jour déjà faite, niveau opposé trop proche, "
        "stop trop serré ou rapport gain / risque inférieur à 1 (ATTENTION). Avec un stop, il calcule la taille de position "
        "à partir de la taille de ton compte et de ton risque par trade, modifiables avec le bouton « Réglages » en haut de la page.",
        "Sans stop ni objectif saisis, il propose des niveaux de référence : stop derrière le niveau de protection le plus "
        "proche (au moins 0,15 ATR, marge de 0,05 ATR plus le spread), objectif sur le prochain niveau dans le sens du trade. "
        "Le spread de ton broker est compté dans le risque et retiré du gain.",
        "Le repère statistique suppose un marché sans avantage (marche au hasard) : l'objectif est alors atteint avant le "
        "stop dans une proportion égale à risque / (risque + gain). C'est le taux de réussite minimum que ton setup doit "
        "dépasser pour être rentable à ce ratio. La probabilité de toucher l'objectif dans les 4 heures vient de la "
        "volatilité observée à ces heures-là.",
        "La note (A, B, C, D) résume le contrôle : D dès qu'un point est bloquant, puis selon le nombre de points favorables "
        "et de vigilances, et le rapport gain / risque.",
        "Ce n'est pas un signal d'entrée : il te dit si les conditions sont réunies, ta stratégie décide du reste."]),
    ("L'analyste IA", [
        "Si une clé est configurée (Gemini gratuit ou Claude payant), l'IA reçoit le relevé complet du terminal et "
        "rédige une analyse : "
        "lecture du marché, avis sur la vue du terminal, forces en présence, scénarios sur les annonces, conditions pour un "
        "achat et pour une vente, points de vigilance. Nouvelle analyse toutes les 2 heures de 7 h à 23 h en semaine, et "
        "aussitôt après une annonce forte ou un changement de direction de la vue. Ses conditions d'achat ou de vente "
        "s'affichent dans le contrôle avant l'entrée. Au plus IA_MAX_JOUR analyses par jour, pour rester dans le "
        "quota gratuit de Gemini."]),
    ("La matrice de tendance", [
        "Pour chaque unité de temps : +1 si le prix est au-dessus de la moyenne 20, elle-même au-dessus de la 50 et en "
        "hausse ; +1 si les deux derniers sommets et creux montent. Le total va de -2 (baissière) à +2 (haussière)."]),
    ("Les profils de volatilité et de volume", [
        "Le profil de volatilité donne l'amplitude moyenne de chaque tranche de 15 minutes sur 60 jours : il montre quand "
        "l'or bouge assez pour scalper. Le profil de volume répartit le volume de chaque bougie sur sa plage de prix pour "
        "trouver le POC (prix le plus échangé) et la zone de valeur (70 % des échanges)."]),
    ("L'écart future-spot", [
        "Les données de marché gratuites viennent du future COMEX, qui cote au-dessus de l'or spot du coût de portage "
        "jusqu'à son échéance. Le terminal estime cet écart avec la courbe des futures et le retire de tous les niveaux, "
        "pour qu'ils correspondent à ton XAU/USD. DECALAGE_CFD corrige le petit écart restant propre à ton broker."]),
    ("Les carnets OANDA", [
        "OANDA publie, par tranche de prix, la répartition des ordres en attente et des positions ouvertes de ses clients "
        "sur XAU/USD. Au-dessus du prix, les ordres d'achat sont surtout des stops : ce sont des poches de liquidité, "
        "souvent visées par les mouvements rapides. En dessous, les ordres de vente sont les stops des acheteurs. Les "
        "ordres limites forment des murs qui freinent le prix.",
        "Le carnet de positions montre où la foule est entrée : quand plus de 65 % des traders sont d'un côté, le "
        "terminal y voit un signal contrarien. Les traders piégés en perte ont tendance à sortir à leur prix d'entrée, "
        "ce qui crée des zones de réaction. Le contrôle avant l'entrée t'avertit si ton stop est juste avant une poche "
        "de stops, là où les chasses aux stops frappent."]),
    ("La confirmation intermarché", [
        "Les sensibilités de l'or au dollar et au taux 10 ans, mesurées sur 60 jours, sont appliquées aux mouvements de "
        "la dernière heure et des 4 dernières heures. L'écart entre le mouvement réel et le mouvement attendu révèle une "
        "force ou une faiblesse que les graphiques seuls ne montrent pas."]),
    ("Le suivi des prévisions", [
        "Chaque heure de marché, la vue est enregistrée ; 4 heures plus tard, le terminal vérifie la direction et si le prix "
        "est resté dans la fourchette. L'historique est conservé entre deux mises à jour et publié avec le site "
        "(historique.json). Une vue qui ne dépasse pas nettement 50 % après 50 prévisions ne doit pas guider tes trades."]),
    ("Les limites", [
        "Les cotations TradingView sont en direct ; les analyses reposent sur Yahoo (environ 10 min de décalage) et sont "
        "recalculées toutes les 15 min. La FRED et le Trésor ont un jour ouvré de décalage, le COT reflète le mardi "
        "précédent. Les options sur l'or, le flux d'ordres du COMEX, les achats des banques centrales et la prime de "
        "Shanghai ne sont pas disponibles gratuitement.",
        "Ce terminal est un outil d'aide à la lecture du marché, pas un conseil en investissement."]),
]
