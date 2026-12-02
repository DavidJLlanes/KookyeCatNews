import html, json, os, shutil, sys, time
from email.utils import formatdate
from db import connect, load_config
from pages import build_pages
import seo, indexnow, comments as comm
from seo import SECTIONS, sections_of, cut, title_tag, asset_ver, ld_home, ld_article, ld_list, iso, iso_colon

CSS = r"""
@font-face{font-family:"Archivo";font-weight:800;font-display:swap;src:url(/assets/fonts/archivo-latin-800-normal.woff2) format("woff2")}
@font-face{font-family:"JetBrains Mono";font-weight:400;font-display:swap;src:url(/assets/fonts/jetbrains-mono-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"JetBrains Mono";font-weight:700;font-display:swap;src:url(/assets/fonts/jetbrains-mono-latin-700-normal.woff2) format("woff2")}
:root{--bg:#000;--panel:#090b10;--line:#182034;--fg:#eef2fb;--mut:#98a4bc;--blue:#0a6cff;--blue-d:#003a99;--cyan:#2fd0ff;--warn:#ffb020;--max:1120px;
 --hi:#fff;--deep:#05070b;--dek:#cfd8ea;--dim:#445;--faint:#6d7893;--headbg:#000;
 --head:"Archivo",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;--body:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
[data-theme=light]{--bg:#f3f5fa;--panel:#fff;--line:#d6dcea;--fg:#12182b;--mut:#56627f;--blue-d:#a9c9ff;--cyan:#0a5fd6;--hi:#0a0f1c;--deep:#e8ecf5;--dek:#34405c;--dim:#a2acc2;--faint:#6b7691;--headbg:#fff}
*{box-sizing:border-box}html{color-scheme:dark;scroll-behavior:smooth}[data-theme=light]{color-scheme:light}
body{margin:0;background:var(--bg);color:var(--fg);font:400 17px/1.75 var(--body);-webkit-font-smoothing:antialiased}
img,video{max-width:100%}a{color:var(--cyan)}a:hover{color:var(--hi)}
.skip{position:absolute;left:-999px;top:0}.skip:focus{left:8px;top:8px;background:#fff;color:#000;padding:.5rem 1rem;z-index:100}
.wrap{max-width:var(--max);margin:0 auto;padding:0 1.25rem}
.mut{color:var(--mut)}
/* cabecera */
.site-head{position:sticky;top:0;z-index:50;background:var(--headbg);border-bottom:1px solid var(--line)}
.site-head .wrap{display:flex;align-items:center;gap:1rem;height:64px}
.brand{display:flex;align-items:center;gap:.65rem;color:var(--hi);text-decoration:none;font:800 1.2rem/1 var(--head);letter-spacing:-.01em;white-space:nowrap}
.brand img{height:42px;width:auto;display:block}.brand b{color:var(--blue)}
.nav{margin-left:auto;display:flex;gap:1.2rem;font:700 .74rem var(--mono);text-transform:uppercase;letter-spacing:.08em}
.nav a{color:var(--mut);text-decoration:none}.nav a:hover{color:var(--hi)}
@media(max-width:520px){.nav .opt{display:none}.brand{font-size:1.05rem;gap:.5rem}.brand img{height:36px}.site-head .wrap{gap:.6rem}}
/* hero */
.hero{position:relative;isolation:isolate;overflow:hidden;background:var(--bg);border-bottom:1px solid var(--line);padding:clamp(1.8rem,6vw,4rem) 0 clamp(1.6rem,5vw,3.2rem);text-align:center}
.hero::before{content:"";position:absolute;inset:0;z-index:-2;background:radial-gradient(60% 70% at 50% 0%,rgba(10,108,255,.42),rgba(0,58,153,.12) 55%,transparent 80%),radial-gradient(40% 50% at 85% 100%,rgba(47,208,255,.14),transparent 70%)}
.hero::after{content:"";position:absolute;inset:0;z-index:-1;opacity:.5;background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:44px 44px;-webkit-mask-image:linear-gradient(180deg,#000,transparent 85%);mask-image:linear-gradient(180deg,#000,transparent 85%)}
.eyebrow{font:700 .74rem var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--cyan)}
.hero-title{margin:.7rem 0 0;font:800 clamp(2.6rem,15.5vw,5.6rem)/.88 var(--head);letter-spacing:-.045em;text-transform:uppercase;color:var(--hi);display:flex;flex-direction:column;align-items:center;gap:.04em}
.hero-title span{display:block;white-space:nowrap}
.hero-title .g{color:var(--blue);text-shadow:.045em .045em 0 var(--blue-d),0 0 .5em rgba(10,108,255,.45)}
@media(min-width:760px){.hero-title{flex-direction:row;justify-content:center;gap:.22em;line-height:.9;font-size:clamp(4rem,9vw,7rem)}}
.hero h1{font:400 clamp(1rem,2.6vw,1.35rem)/1.5 var(--mono);color:var(--mut);margin:1.2rem auto 0;max-width:40rem;letter-spacing:0;text-wrap:balance}
.hero h1 b{color:var(--fg);font-weight:700}
.btn{display:inline-block;background:var(--blue);color:#fff;padding:.7rem 1.1rem;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none;box-shadow:5px 5px 0 var(--blue-d);transition:transform .12s,box-shadow .12s}
.btn:hover{color:#fff;transform:translate(-2px,-2px);box-shadow:7px 7px 0 var(--blue-d)}
/* portada */
h1,h2,h3{font-family:var(--head);font-weight:800;letter-spacing:-.015em;line-height:1.1}
.sec-title{font:700 .78rem var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--mut);margin:2.4rem 0 1.1rem;display:flex;align-items:center;gap:.7rem}
.sec-title::after{content:"";flex:1;height:1px;background:var(--line)}
.grid{display:grid;gap:1.4rem;grid-template-columns:1fr;padding-bottom:3rem}
@media(min-width:760px){.grid{grid-template-columns:repeat(2,1fr)}.card.feat{grid-column:1/-1}}
.card{background:var(--panel);border:1px solid var(--line);padding:1.3rem 1.4rem 1.2rem;position:relative;transition:transform .12s,box-shadow .12s,border-color .12s}
.card:hover{transform:translate(-3px,-3px);box-shadow:6px 6px 0 var(--blue);border-color:var(--blue)}
.card h2{margin:.5rem 0 .6rem;font-size:1.28rem}.card.feat h2{font-size:clamp(1.6rem,3.2vw,2.3rem)}
.card h2 a{color:var(--hi);text-decoration:none}.card h2 a::after{content:"";position:absolute;inset:0}
.card p{margin:0;color:var(--mut);font-size:.98rem;line-height:1.6}
.meta{font:400 .74rem/1.4 var(--mono);color:var(--mut);display:flex;flex-wrap:wrap;gap:.35rem .9rem;align-items:center;text-transform:uppercase;letter-spacing:.05em}
.tag{display:inline-block;background:var(--warn);color:#000;padding:.05rem .45rem;font:700 .68rem var(--mono);letter-spacing:.08em;text-transform:uppercase;vertical-align:middle}
.empty{padding:3rem 0;color:var(--mut)}
/* imágenes */
.thumb{display:block;margin:-1.3rem -1.4rem 1rem;aspect-ratio:16/9;overflow:hidden;background:var(--deep)}
.thumb img{width:100%;height:100%;object-fit:cover;object-position:50% 25%;display:block;transition:transform .3s}
.card:hover .thumb img{transform:scale(1.03)}
.card.feat.has{padding:0;display:grid;border-color:var(--line);overflow:hidden}
.card.feat.has>*{grid-area:1/1}
.card.feat.has .thumb{margin:0;aspect-ratio:auto;min-height:clamp(380px,62vw,560px);height:100%}
.card.feat.has .fb{position:relative;z-index:2;align-self:end;padding:4.5rem clamp(1.1rem,3vw,2rem) clamp(1.1rem,2.6vw,1.8rem);background:linear-gradient(180deg,transparent,rgba(0,0,0,.78) 45%,rgba(0,0,0,.92));color:#fff;pointer-events:none}
.card.feat.has .fb a,.card.feat.has .fb h2 a{pointer-events:auto}
.card.feat.has h2{font-size:clamp(1.85rem,4.6vw,3.2rem);line-height:1.04;margin:.55rem 0 .7rem;letter-spacing:-.025em;max-width:22ch}
.card.feat.has h2 a,.card.feat.has p,.card.feat.has .meta{color:#fff}
.card.feat.has p{max-width:60ch;color:#dbe3f2;font-size:1.02rem}
.card.feat.has .meta{color:#c4cee3}
.card.feat.has .thumb img{object-position:50% 22%}
figure.pic{margin:1.6rem 0}figure.pic img{width:100%;height:auto;display:block;border:1px solid var(--line);background:var(--deep)}
figure.pic figcaption{font:400 .72rem/1.5 var(--mono);color:var(--mut);margin-top:.5rem;text-transform:uppercase;letter-spacing:.05em}
figure.pic figcaption a{color:var(--mut)}
.top{list-style:none;margin:0 0 .5rem;padding:0;display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(250px,1fr))}
.top a{display:flex;flex-direction:column;gap:.5rem;height:100%;background:linear-gradient(135deg,var(--panel),var(--bg));border:1px solid var(--line);border-top:3px solid var(--blue);padding:1rem 1.1rem 1.05rem;color:var(--hi);text-decoration:none;transition:transform .12s,box-shadow .12s,border-color .12s}
.top a:hover{transform:translate(-3px,-3px);box-shadow:5px 5px 0 var(--blue);border-color:var(--blue)}
.top .rk{font:800 2.8rem/.9 var(--head);color:var(--blue);letter-spacing:-.04em}
.top .tt{font:800 1.08rem/1.25 var(--head)}
.top .sc{font:700 .72rem var(--mono);color:var(--cyan);text-transform:uppercase;letter-spacing:.06em;margin-top:auto}
.chips{display:flex;flex-wrap:wrap;gap:.5rem;margin:0}
.chip{display:inline-block;border:1px solid var(--line);color:var(--mut);padding:.3rem .7rem;font:700 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none}
.chip:hover{color:var(--hi);border-color:var(--blue)}
.sections{padding:1rem 0 0}
.pager{display:flex;justify-content:space-between;gap:1rem;padding:0 0 3rem;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.06em}
.pager a{color:var(--cyan);text-decoration:none}.pager .off{color:var(--dim)}
.more{padding:0 0 3rem}
.related{margin:2.2rem 0 1rem}.related h2{margin:0 0 .6rem;font:700 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.related ul{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.related a{display:block;border:1px solid var(--line);background:var(--panel);padding:.7rem 1rem;color:var(--hi);text-decoration:none;font:800 1rem/1.3 var(--head)}
.related a:hover{border-color:var(--blue)}
.intro{max-width:46rem;color:var(--mut);margin:.2rem 0 0}
.lead-title{font:800 clamp(1.8rem,5vw,2.8rem)/1.1 var(--head);margin:1.6rem 0 .4rem;letter-spacing:-.02em}
/* interacción */
.interact{margin:2rem 0 1rem;border-top:1px solid var(--line);padding-top:1.4rem}
.doc .interact h2{margin:0 0 .7rem;font:700 .78rem/1.4 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.react{display:flex;flex-wrap:wrap;gap:.6rem;margin-bottom:1.6rem}
.react button{background:var(--panel);color:var(--fg);border:1px solid var(--line);padding:.5rem .8rem;font:700 .85rem var(--mono);cursor:pointer;display:inline-flex;gap:.5rem;align-items:center;transition:transform .12s,box-shadow .12s,border-color .12s}
.react button:hover{border-color:var(--blue);transform:translate(-2px,-2px);box-shadow:4px 4px 0 var(--blue-d)}
.react button[aria-pressed=true]{background:var(--blue);border-color:var(--blue);box-shadow:4px 4px 0 var(--blue-d)}
.react .e{font-size:1.1rem;line-height:1}.react b{font-weight:700;min-width:1ch}
.poll{border:1px solid var(--line);background:var(--panel);padding:1.1rem 1.2rem;margin-bottom:1.6rem}
.poll p{margin:0 0 .8rem;font:800 1.15rem/1.3 var(--head)}
.poll [data-opt]{position:relative;display:flex;justify-content:space-between;gap:1rem;width:100%;text-align:left;background:var(--deep);color:var(--fg);border:1px solid var(--line);padding:.7rem .9rem;margin-top:.5rem;font:400 .92rem var(--body);cursor:pointer;overflow:hidden}
.poll [data-opt]:not(:disabled):hover{border-color:var(--blue)}
.poll [data-opt]:disabled{cursor:default;opacity:1}
.poll .bar{position:absolute;left:0;top:0;bottom:0;width:0;background:rgba(10,108,255,.35);transition:width .5s;z-index:0}
.poll [data-opt][aria-pressed=true]{border-color:var(--blue)}
.poll .lab,.poll .pct{position:relative;z-index:1}.poll .pct{font:700 .85rem var(--mono)}
.poll .total{margin:.6rem 0 0;font:400 .74rem var(--mono);color:var(--mut)}
.share{display:flex;flex-wrap:wrap;gap:.5rem .7rem;align-items:center}
.share a,.share button{background:transparent;color:var(--mut);border:1px solid var(--line);padding:.4rem .75rem;font:700 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none;cursor:pointer}
.share a:hover,.share button:hover{color:var(--hi);border-color:var(--blue)}
/* artículo y páginas */
.doc{max-width:760px;margin:0 auto;padding:2.4rem 1.25rem 3.5rem}
.doc h1{font-size:clamp(1.9rem,5vw,2.9rem);margin:.4rem 0 .9rem}
.doc .dek{font:400 1.18rem/1.55 var(--body);color:var(--dek);margin:0 0 1.1rem}
.doc h2{font-size:1.4rem;margin:2rem 0 .6rem}.doc h3{font-size:1.1rem;margin:1.6rem 0 .4rem}
.doc .body p{margin:0 0 1.15rem;max-width:66ch}.doc .body{font-size:1.06rem}
.doc .body>p:first-of-type{font-size:1.16em;line-height:1.65;color:var(--hi)}.doc li{margin:.3rem 0}
.doc .big{font:700 1.2rem var(--mono)}
.cols{columns:2;column-gap:2rem;padding-left:1.2rem}@media(max-width:520px){.cols{columns:1}}
.crumbs{font:700 .74rem var(--mono);text-transform:uppercase;letter-spacing:.08em}.crumbs a{color:var(--mut);text-decoration:none}.crumbs a:hover{color:var(--hi)}
.srcbox{margin:2.2rem 0 1rem;border:1px solid var(--line);border-left:4px solid var(--blue);background:var(--panel);padding:1rem 1.2rem}
.comments{margin:2.4rem 0 1rem;padding-top:1.4rem;border-top:1px solid var(--line)}.comments h2{margin:0 0 .6rem;font:700 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}.comments .note{margin:.2rem 0 1rem}#remark42{min-height:6rem}
.srcbox h2{margin:0 0 .5rem;font:700 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--mut)}
.srcbox ul{margin:0;padding-left:1.1rem}
.note{font:400 .82rem/1.6 var(--mono);color:var(--mut)}
.note a{color:var(--cyan)}
/* pie */
.site-foot{border-top:1px solid var(--line);background:var(--panel);padding:2rem 0 2.4rem;margin-top:1rem}
.foot{display:flex;flex-wrap:wrap;gap:1.5rem 2.5rem;align-items:center;justify-content:space-between}
.foot img{height:56px;width:auto;display:block}
.foot nav{display:flex;flex-wrap:wrap;gap:.5rem 1.3rem;font:400 .8rem var(--mono)}.foot nav a{color:var(--mut);text-decoration:none}.foot nav a:hover{color:var(--hi)}
.copy-line{margin:1.2rem 0 0;font:400 .74rem/1.6 var(--mono);color:var(--faint)}
:focus-visible{outline:2px solid var(--cyan);outline-offset:3px}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.grid .card{animation:rise .45s ease backwards}
.grid .card:first-child{animation:none}.grid .card:nth-child(2){animation-delay:.05s}.grid .card:nth-child(3){animation-delay:.1s}.grid .card:nth-child(4){animation-delay:.15s}.grid .card:nth-child(n+5){animation-delay:.2s}
.related a:hover,.sres a:hover{transform:translate(-2px,-2px);box-shadow:4px 4px 0 var(--blue-d)}.related a,.sres a{transition:transform .12s,box-shadow .12s,border-color .12s}
.chip,.tabs a,.share a,.share button{transition:color .12s,border-color .12s,transform .12s}.chip:hover,.tabs a:hover{transform:translateY(-1px)}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
/* plataformas, pestañas, buscador, extras */
.plat{display:inline-block;color:#fff;padding:.05rem .45rem;font:700 .68rem var(--mono);letter-spacing:.08em;text-transform:uppercase;vertical-align:middle;background:#596580;text-decoration:none}
.p-nintendo{background:#c9363e}.p-playstation{background:#2563c9}.p-xbox{background:#2f8f3a}.p-pc{background:#5b6882}.p-rumores{background:var(--warn);color:#000}
a.chip.p-nintendo,a.chip.p-playstation,a.chip.p-xbox,a.chip.p-pc,a.chip.p-rumores{background:transparent;color:var(--mut);border-left:4px solid #596580}
a.chip.p-nintendo{border-left-color:#c9363e}a.chip.p-playstation{border-left-color:#2563c9}a.chip.p-xbox{border-left-color:#2f8f3a}a.chip.p-rumores{border-left-color:var(--warn)}
.tabs{display:flex;flex-wrap:wrap;gap:.5rem;padding:1.2rem 0 0}
.tabs a{display:inline-block;border:1px solid var(--line);color:var(--mut);padding:.4rem .85rem;font:700 .72rem var(--mono);text-transform:uppercase;letter-spacing:.06em;text-decoration:none}
.tabs a:hover{color:var(--hi);border-color:var(--blue)}
.tabs a[aria-current=true]{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:3px 3px 0 var(--blue-d)}
.tabs .ml{margin-left:auto}
.nofilter{padding:2rem 0;color:var(--mut)}
.card[hidden]{display:none}
.read{white-space:nowrap}
.empty{text-align:center}.empty img{display:block;margin:0 auto 1rem;width:120px;height:auto;opacity:.95}
.nav .ico{background:none;border:0;padding:0;color:var(--mut);font:inherit;text-transform:inherit;letter-spacing:inherit;cursor:pointer}
.nav .ico:hover{color:var(--hi)}
#theme::before{content:"☾ Oscuro"}[data-theme=light] #theme::before{content:"☀ Claro"}
@media(max-width:520px){#theme::before{content:"☾"}[data-theme=light] #theme::before{content:"☀"}#theme{font-size:1.25rem;line-height:1;padding:.2rem .1rem}.nav{gap:1rem;align-items:center}}
.sform{display:flex;gap:.6rem;margin:1.4rem 0 .6rem}
.sform input{flex:1;min-width:0;background:var(--panel);color:var(--fg);border:1px solid var(--line);padding:.8rem 1rem;font:400 1rem var(--body)}
.sform input:focus{border-color:var(--blue);outline:none}
.sform button{background:var(--blue);color:#fff;border:0;padding:0 1.2rem;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.06em;cursor:pointer;box-shadow:4px 4px 0 var(--blue-d)}
.sres{list-style:none;margin:1.2rem 0 3rem;padding:0;display:grid;gap:.7rem}
.sres a{display:block;background:var(--panel);border:1px solid var(--line);padding:.9rem 1.1rem;text-decoration:none;color:var(--hi)}
.sres a:hover{border-color:var(--blue)}.sres b{font:800 1.1rem/1.3 var(--head);display:block}.sres span{color:var(--mut);font-size:.92rem;line-height:1.5}
.sres mark{background:rgba(10,108,255,.3);color:inherit;padding:0 .1em}
#progress{position:fixed;left:0;top:0;height:3px;width:100%;background:var(--blue);transform:scaleX(0);transform-origin:0 50%;z-index:90;pointer-events:none}
#totop{position:fixed;right:1rem;bottom:1rem;z-index:80;width:44px;height:44px;border:1px solid var(--line);background:var(--panel);color:var(--hi);font:700 1.1rem var(--mono);cursor:pointer;opacity:0;pointer-events:none;transition:opacity .2s,transform .12s}
#totop.on{opacity:1;pointer-events:auto}#totop:hover{border-color:var(--blue);transform:translate(-2px,-2px);box-shadow:3px 3px 0 var(--blue)}
#fresh{position:fixed;left:50%;bottom:1rem;transform:translateX(-50%);z-index:85;background:var(--blue);color:#fff;border:0;padding:.75rem 1.1rem;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.05em;cursor:pointer;box-shadow:5px 5px 0 var(--blue-d)}
.next{display:grid;margin:2.2rem 0 0;border:1px solid var(--line);background:var(--panel);text-decoration:none;color:var(--hi);position:relative;transition:transform .12s,box-shadow .12s,border-color .12s}
.next:hover{transform:translate(-3px,-3px);box-shadow:6px 6px 0 var(--blue);border-color:var(--blue)}
.next .thumb{margin:0}.next .nb{padding:1.1rem 1.3rem 1.2rem}
.next small{font:700 .72rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--cyan)}
.next b{color:var(--hi);display:block;font:800 1.4rem/1.2 var(--head);margin:.4rem 0 .5rem}.next span{color:var(--mut);font-size:.96rem;line-height:1.55;display:block}
@media(min-width:760px){.next.has{grid-template-columns:1fr 1.2fr}.next.has .thumb{height:100%;aspect-ratio:auto}}
/* El Duelo del Gato */
.duel{border:1px solid var(--line);border-top:3px solid var(--blue);background:linear-gradient(160deg,var(--panel),var(--bg));padding:1.1rem 1.2rem 1.2rem;margin-bottom:1.8rem}
.duel .dh{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap;margin-bottom:.8rem}
.duel .dh span{font:800 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--cyan)}
.duel .dh small{font:400 .74rem var(--mono);color:var(--mut);margin-left:auto}
.duel .dq{font:800 clamp(1.25rem,3.4vw,1.7rem)/1.2 var(--head);color:var(--hi);margin:0 0 1rem;letter-spacing:-.01em}
.duel .opts{display:grid;gap:.7rem;position:relative}
@media(min-width:640px){.duel .opts{grid-template-columns:1fr 1fr;gap:1rem}}
.duel [data-opt]{margin:0;display:grid;grid-template-columns:1fr auto;align-items:start;gap:.2rem .8rem;padding:1rem 1.1rem;min-height:7.5rem}
.duel [data-opt]:nth-of-type(2) .bar{background:rgba(255,176,32,.32)}
.duel .poll [data-opt].lead .bar,.duel.voted [data-opt].lead .bar{opacity:1}
.duel .lab{display:block}.duel .lab b{display:block;font:800 1.15rem/1.2 var(--head);color:var(--hi);margin-bottom:.35rem}
.duel .lab em{display:block;font:400 .9rem/1.5 var(--body);font-style:normal;color:var(--mut)}
.duel .pct{font:800 1.6rem/1 var(--head);color:var(--hi)}
.duel .vs{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:2;background:var(--blue);color:#fff;font:800 .8rem var(--mono);padding:.35rem .5rem;border:2px solid var(--bg);display:none}
@media(min-width:640px){.duel .vs{display:block}}
.duel .total{margin:.8rem 0 0;font:400 .76rem var(--mono);color:var(--mut)}
.duel .dc{display:flex;gap:.7rem;flex-wrap:wrap;align-items:center;margin-top:.8rem;font:400 .74rem var(--mono);color:var(--mut)}
.duel .dc a{color:var(--cyan)}
.duel-tag{display:inline-block;background:var(--blue);color:#fff;padding:.05rem .45rem;font:700 .68rem var(--mono);letter-spacing:.08em;text-transform:uppercase;vertical-align:middle}
.dday{display:grid;gap:.9rem;border:1px solid var(--line);border-top:3px solid var(--blue);background:linear-gradient(160deg,var(--panel),var(--bg));padding:1.1rem 1.2rem;text-decoration:none;color:var(--hi);transition:transform .12s,box-shadow .12s,border-color .12s;margin-bottom:.5rem}
.dday:hover{transform:translate(-3px,-3px);box-shadow:6px 6px 0 var(--blue);border-color:var(--blue)}
.dday .dtop{display:flex;gap:.7rem;align-items:center;font:800 clamp(1.15rem,3vw,1.5rem)/1.2 var(--head)}
.dday .dsides{display:grid;gap:.6rem;position:relative}
@media(min-width:640px){.dday .dsides{grid-template-columns:1fr 1fr;gap:1rem}}
.dday .dsides>span:not(.vs){background:var(--deep);border:1px solid var(--line);padding:.8rem 1rem}
.dday .dsides b{display:block;font:800 1.05rem/1.2 var(--head);margin-bottom:.25rem}
.dday .dsides em{font:400 .88rem/1.5 var(--body);font-style:normal;color:var(--mut)}
.dday .vs{display:none;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);background:var(--blue);color:#fff;font:800 .78rem var(--mono);padding:.3rem .45rem;border:2px solid var(--bg)}
@media(min-width:640px){.dday .vs{display:block}}
.dday .dgo{font:700 .76rem var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--cyan)}
/* predicción de rumores y marcador */
.tag.ok{background:#2f8f3a;color:#fff}.tag.no{background:#c9363e;color:#fff}
.pred{border-top:3px solid var(--warn)}
.pred .dh{margin-bottom:.5rem}.pred .dh span{font:800 .78rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--warn)}
.pred .pq{font:800 1.3rem/1.25 var(--head);color:var(--hi);margin-bottom:.7rem}
.verdict{font:700 .9rem/1.4 var(--mono)!important;margin:.8rem 0 0!important;padding:.6rem .8rem;border-left:4px solid}
.verdict.ok{border-color:#2f8f3a;background:rgba(47,143,58,.12);color:var(--fg)}.verdict.no{border-color:#c9363e;background:rgba(201,54,62,.12);color:var(--fg)}
.poll [data-opt].right{border-color:#2f8f3a}.poll [data-opt].right .bar{background:rgba(47,143,58,.45)}.poll [data-opt].right .lab::after{content:" ✔";color:#3ab43a}
.score{border:1px solid var(--line);background:var(--panel);padding:1.1rem 1.2rem}
.score ol{list-style:none;margin:0 0 .7rem;padding:0;display:grid;gap:.6rem}
.sb{display:grid;grid-template-columns:11rem 1fr 3.5rem;gap:.8rem;align-items:center}
.sb .sn{font:800 .95rem var(--head);color:var(--hi);white-space:nowrap}
.sb .sbar{display:block;height:14px;background:var(--deep);border:1px solid var(--line)}
.sb .sbar i{display:block;height:100%;background:#5b6882;transition:width .6s}
.sb.b-nintendo .sbar i{background:#c9363e}.sb.b-playstation .sbar i{background:#2563c9}.sb.b-xbox .sbar i{background:#2f8f3a}
.sb.lead .sn::after{content:" · líder";font:700 .68rem var(--mono);color:var(--cyan);letter-spacing:.08em;text-transform:uppercase}
.sb .sv{font:800 1rem var(--mono);text-align:right;color:var(--hi)}
@media(max-width:520px){.sb{grid-template-columns:7.6rem 1fr 2.4rem;gap:.5rem}.sb.lead .sn::after{content:" ★"}}
/* menú hamburguesa */
.site-head .wrap{position:relative}
.nav .q{display:inline}
.menu{margin-left:.9rem}
.menu summary{list-style:none;cursor:pointer;width:44px;height:44px;display:grid;place-items:center;border:1px solid var(--line);background:var(--panel);transition:border-color .12s,transform .12s}
.menu summary::-webkit-details-marker{display:none}
.menu summary:hover,.menu[open] summary{border-color:var(--blue)}
.bars{display:grid;gap:5px;width:20px}.bars i{display:block;height:2px;background:var(--hi);transition:transform .2s,opacity .2s}
.menu[open] .bars i:nth-child(1){transform:translateY(7px) rotate(45deg)}.menu[open] .bars i:nth-child(2){opacity:0}.menu[open] .bars i:nth-child(3){transform:translateY(-7px) rotate(-45deg)}
.mpanel{position:absolute;right:1.25rem;top:calc(100% + 8px);width:min(320px,calc(100vw - 2.5rem));background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--blue);box-shadow:8px 8px 0 var(--blue-d);padding:.6rem;display:grid;gap:.15rem;z-index:60;animation:rise .18s ease}
.mpanel a{display:flex;justify-content:space-between;align-items:center;gap:.6rem;color:var(--fg);text-decoration:none;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.07em;padding:.85rem .8rem;border:1px solid transparent}
.mpanel a:hover{background:var(--deep);border-color:var(--line);color:var(--hi)}
.mpanel{max-height:calc(100vh - 84px);max-height:calc(100dvh - 84px);overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:var(--blue-d) transparent;-webkit-overflow-scrolling:touch}
.mpanel a{padding:.72rem .8rem}
.mpanel hr{border:0;border-top:1px solid var(--line);margin:.4rem 0;width:100%}
.mpanel a.hot{background:linear-gradient(90deg,rgba(10,108,255,.22),transparent);border-color:var(--blue);color:var(--hi)}
.mpanel em{font:700 .62rem var(--mono);background:var(--warn);color:#000;padding:.1rem .4rem;font-style:normal;letter-spacing:.08em}
@media(max-width:420px){.nav .q{display:none}}
/* promo en portada */
.dpromo{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin:1.6rem 0 .4rem;padding:1.1rem 1.3rem;text-decoration:none;color:#fff;border:1px solid var(--blue);background:linear-gradient(110deg,#0a3fb3 0%,#0a6cff 55%,#2fd0ff 130%);box-shadow:6px 6px 0 var(--blue-d);transition:transform .12s,box-shadow .12s}
.dpromo:hover{transform:translate(-3px,-3px);box-shadow:9px 9px 0 var(--blue-d);color:#fff}
.dp-t{display:grid;gap:.25rem}.dp-t em{font:700 .66rem var(--mono);background:var(--warn);color:#000;padding:.1rem .45rem;letter-spacing:.1em;text-transform:uppercase;justify-self:start;font-style:normal}
.dp-t b{font:800 clamp(1.15rem,3vw,1.6rem)/1.15 var(--head)}.dp-t span{font-size:.92rem;opacity:.92;line-height:1.45}
.dp-go{font:800 .85rem var(--mono);text-transform:uppercase;letter-spacing:.06em;white-space:nowrap}
@media(max-width:520px){.dpromo{flex-direction:column;align-items:flex-start}}
/* página de desarrolladoras */
.dhero{position:relative;isolation:isolate;overflow:hidden;padding:clamp(2.2rem,7vw,4.5rem) 0 clamp(1.6rem,4vw,2.6rem);text-align:center;border-bottom:1px solid var(--line)}
.dhero::before{content:"";position:absolute;inset:-20%;z-index:-2;background:conic-gradient(from 200deg at 50% 0%,rgba(10,108,255,.5),rgba(47,208,255,.18),rgba(255,176,32,.16),rgba(10,108,255,.5));filter:blur(70px);opacity:.55}
.dhero::after{content:"";position:absolute;inset:0;z-index:-1;opacity:.45;background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:40px 40px;-webkit-mask-image:linear-gradient(180deg,#000,transparent 90%);mask-image:linear-gradient(180deg,#000,transparent 90%)}
.dhero h1{font:800 clamp(2.4rem,9vw,5.6rem)/.95 var(--head);letter-spacing:-.04em;text-transform:uppercase;margin:.7rem 0 0;color:var(--hi)}
.dhero h1 span{display:block;background:linear-gradient(90deg,var(--cyan),var(--blue) 50%,#8a5cff);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 28px rgba(10,108,255,.45))}
.dlead{max-width:36rem;margin:1.2rem auto 0;color:var(--mut);font:400 1rem/1.6 var(--mono)}
.meter{display:flex;align-items:center;justify-content:center;gap:.9rem;flex-wrap:wrap;margin:1.5rem auto 0;font:700 .8rem var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mut)}
.meter b{color:var(--hi)}.mbar{display:block;width:min(260px,60vw);height:12px;background:var(--deep);border:1px solid var(--line);position:relative}
.mbar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--blue),var(--cyan));transition:width .6s cubic-bezier(.2,.8,.2,1)}
.dfin{margin:1rem 0 0;font:700 .9rem var(--mono);color:var(--hi);animation:rise .4s ease}.dfin a{color:var(--cyan)}
.podium{display:grid;grid-template-columns:1fr 1.12fr 1fr;gap:clamp(.5rem,2vw,1.2rem);align-items:end;margin:2.2rem 0 .6rem}
.pod{position:relative;text-align:center;padding:1.3rem .8rem 1.1rem;border:1px solid var(--line);background:linear-gradient(180deg,var(--panel),var(--bg));border-top:4px solid var(--m);transition:transform .15s}
.pod:hover{transform:translateY(-4px)}
.pod.p1{--m:#ffd24a;padding-top:1.9rem;box-shadow:0 0 0 1px rgba(255,210,74,.25),0 18px 50px -18px rgba(255,210,74,.45)}.pod.p2{--m:#c9d1e0}.pod.p3{--m:#d98a4e}
.pod .medal{position:absolute;left:50%;top:-1.05rem;transform:translateX(-50%);background:var(--m);color:#000;font:800 .85rem var(--head);padding:.15rem .7rem;letter-spacing:.04em}
.pod .emb{margin:0 auto .6rem;width:clamp(48px,9vw,76px);height:clamp(48px,9vw,76px)}
.pod b{display:block;font:800 clamp(.85rem,2.2vw,1.15rem)/1.2 var(--head);color:var(--hi)}
.pod .pa{display:block;font:800 clamp(1.5rem,4.5vw,2.4rem)/1.1 var(--head);color:var(--m);margin-top:.3rem}
.pod small{font:400 .7rem var(--mono);color:var(--mut);text-transform:uppercase;letter-spacing:.06em}
.dtools{display:flex;gap:.5rem;flex-wrap:wrap;margin:1.6rem 0 1.2rem}
.dtools button{background:transparent;border:1px solid var(--line);color:var(--mut);padding:.45rem .9rem;font:700 .74rem var(--mono);text-transform:uppercase;letter-spacing:.06em;cursor:pointer;transition:color .12s,border-color .12s}
.dtools button:hover{color:var(--hi);border-color:var(--blue)}
.dtools button[aria-pressed=true]{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:3px 3px 0 var(--blue-d)}
.dgrid{display:grid;gap:1.1rem;grid-template-columns:1fr;padding-bottom:1rem}
@media(min-width:620px){.dgrid{grid-template-columns:repeat(2,1fr)}}
@media(min-width:980px){.dgrid{grid-template-columns:repeat(3,1fr)}}
@media(min-width:1180px){.dgrid{grid-template-columns:repeat(4,1fr)}.wrap.dwide{max-width:1240px}}
.dev{position:relative;display:flex;flex-direction:column;gap:.35rem;padding:1.2rem 1.1rem 1.1rem;background:linear-gradient(170deg,hsl(var(--h) 60% 14% / .55),var(--panel) 42%);border:1px solid var(--line);border-top:3px solid hsl(var(--h) 90% 58%);transition:transform .14s,box-shadow .14s,border-color .14s}
[data-theme=light] .dev{background:linear-gradient(170deg,hsl(var(--h) 90% 94%),var(--panel) 42%)}
.dev:hover{transform:translate(-3px,-3px);box-shadow:6px 6px 0 hsl(var(--h) 85% 42%);border-color:hsl(var(--h) 85% 55%)}
.dev.flash{animation:flash .9s ease}
@keyframes flash{0%{box-shadow:0 0 0 0 hsl(var(--h) 90% 60% / .9)}100%{box-shadow:0 0 0 22px hsl(var(--h) 90% 60% / 0)}}
.dev .rk{position:absolute;right:.9rem;top:.8rem;font:800 1.5rem/1 var(--head);color:var(--mut);letter-spacing:-.03em}
.dev .rk:empty{display:none}
.dev.r1 .rk{color:#ffd24a}.dev.r2 .rk{color:#c9d1e0}.dev.r3 .rk{color:#d98a4e}
.emb{display:grid;place-items:center;width:64px;height:64px;flex:none;position:relative}
.emb.mono{background:linear-gradient(135deg,hsl(var(--h) 88% 58%),hsl(calc(var(--h) + 38) 85% 36%));box-shadow:4px 4px 0 hsl(var(--h) 80% 22%),inset 0 0 0 2px rgba(255,255,255,.18);overflow:hidden}
.emb.mono::before{content:"";position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.07) 0 4px,transparent 4px 8px),repeating-linear-gradient(90deg,rgba(0,0,0,.08) 0 4px,transparent 4px 8px)}
.emb.mono b{position:relative;font:800 1.5rem/1 var(--head);color:#fff;letter-spacing:-.03em;text-shadow:0 2px 0 rgba(0,0,0,.28)}
.emb.logo{background:#fff;padding:8px;box-shadow:4px 4px 0 hsl(var(--h) 80% 30%)}.emb.logo img{width:100%;height:100%;object-fit:contain}
.dev h3{margin:.7rem 0 0;font:800 1.2rem/1.15 var(--head);color:var(--hi);letter-spacing:-.01em;padding-right:2.2rem}
.dev .dm{margin:0;font:400 .76rem var(--mono);color:var(--mut);text-transform:uppercase;letter-spacing:.05em}
.dev .dk{margin:.1rem 0 .5rem;font:400 .86rem/1.45 var(--body);color:var(--dek);min-height:2.5em}
.dsc{display:flex;align-items:center;gap:.9rem;margin-top:auto;padding-top:.4rem}
.ring{--p:0;width:68px;height:68px;border-radius:50%;flex:none;display:grid;place-items:center;background:conic-gradient(hsl(var(--h) 92% 60%) calc(var(--p) * 1%),var(--deep) 0);transition:background .5s;position:relative}
.ring::before{content:"";position:absolute;inset:7px;border-radius:50%;background:var(--panel)}
.ring b{position:relative;font:800 1.35rem/1 var(--head);color:var(--hi)}
.dst{font:400 .78rem var(--mono);color:var(--mut);flex:1}.dst .n{font-weight:700;color:var(--hi)}
.bw{display:block;height:6px;margin-top:.45rem;background:var(--deep);border:1px solid var(--line)}.bw i{display:block;height:100%;width:0;background:hsl(var(--h) 90% 58%);transition:width .6s}
.rate{display:grid;grid-template-columns:repeat(5,1fr);gap:.4rem;margin-top:.7rem}
.rate button{height:42px;background:var(--deep);border:1px solid var(--line);color:var(--fg);font:800 1rem var(--head);cursor:pointer;transition:transform .1s,background .12s,border-color .12s,color .12s}
.rate button:hover{border-color:hsl(calc(var(--k) * 12 - 12) 85% 52%);color:var(--hi);transform:translateY(-2px)}
.rate button[aria-pressed=true]{background:hsl(calc(var(--k) * 12 - 12) 82% 46%);border-color:hsl(calc(var(--k) * 12 - 12) 82% 60%);color:#fff;transform:translateY(-2px) scale(1.06);box-shadow:0 6px 18px -6px hsl(calc(var(--k) * 12 - 12) 90% 50%)}
.dev .ok{margin-top:.6rem;background:var(--blue);color:#fff;border:0;padding:.75rem;font:800 .8rem var(--mono);text-transform:uppercase;letter-spacing:.06em;cursor:pointer;box-shadow:4px 4px 0 var(--blue-d);animation:rise .2s ease}
.dev .ok:hover{transform:translate(-2px,-2px);box-shadow:6px 6px 0 var(--blue-d)}.dev .ok:disabled{opacity:.6;cursor:wait}
.dev .mine{margin:.7rem 0 0;padding:.55rem .7rem;font:700 .78rem var(--mono);text-transform:uppercase;letter-spacing:.05em;background:var(--deep);border-left:4px solid hsl(var(--h) 90% 58%);color:var(--fg)}
.dev .mine b{color:hsl(var(--h) 92% 66%)}[data-theme=light] .dev .mine b{color:hsl(var(--h) 80% 38%)}
.dmeth{margin:1.2rem 0 3rem}
@media(max-width:620px){.podium{grid-template-columns:1fr 1fr 1fr}.pod{padding:1.2rem .4rem .9rem}.pod small{display:none}}
@media(prefers-reduced-motion:reduce){.dev.flash{animation:none}.mpanel{animation:none}}
/* Steam y estudios */
.sintro{font:400 1.05rem/1.6 var(--body);color:var(--dek);margin:1.8rem 0 1rem;max-width:46rem}
.slist{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.slist li{display:grid;grid-template-columns:2.6rem 1fr auto;align-items:center;gap:.9rem;padding:.8rem 1rem;background:var(--panel);border:1px solid var(--line);transition:border-color .12s,transform .12s}
.slist li:hover{border-color:var(--blue);transform:translateX(3px)}
.slist .n{font:800 1.3rem var(--head);color:var(--mut)}.slist li:nth-child(-n+3) .n{color:var(--warn)}
.slist .gname{font:700 1rem/1.3 var(--head);color:var(--hi);text-decoration:none}.slist .gname:hover{color:var(--cyan)}
.slist .pr{display:flex;align-items:center;gap:.6rem;font:400 .85rem var(--mono);white-space:nowrap}.slist .pr s{color:var(--mut)}.slist .pr b{color:var(--hi);font-size:1rem}
.slist .pct{background:var(--ok,#1f9d55);color:#fff;font:800 .85rem var(--mono);padding:.15rem .45rem}
.stnav{display:flex;gap:.5rem;flex-wrap:wrap;margin:1.6rem 0 3rem}.stnav a{border:1px solid var(--line);padding:.5rem .9rem;color:var(--mut);text-decoration:none;font:700 .74rem var(--mono);text-transform:uppercase;letter-spacing:.06em}
.stnav a:hover,.stnav a[aria-current]{border-color:var(--blue);color:var(--hi)}
@media(max-width:520px){.slist li{grid-template-columns:2rem 1fr}.slist .pr{grid-column:2;flex-wrap:wrap}}
.dpromo-lnk{display:inline-block;margin-top:.8rem;font:800 .85rem var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--cyan);text-decoration:none}
.dhero .emb{margin:0 auto 1rem;width:84px;height:84px}
.sharebtn{margin-top:1rem;background:transparent;border:1px solid var(--blue);color:var(--hi);padding:.55rem 1rem;font:800 .75rem var(--mono);text-transform:uppercase;letter-spacing:.06em;cursor:pointer}.sharebtn:hover{background:var(--blue);color:#fff}
/* compra con afiliación */
.buy{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}.buy .bl{font:700 .66rem var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mut)}
.buy .b{font:800 .72rem var(--mono);text-transform:uppercase;letter-spacing:.05em;padding:.4rem .7rem;text-decoration:none;color:#fff;border:1px solid transparent;transition:transform .1s}
.buy .b:hover{transform:translateY(-2px)}.buy .ig{background:#ff5400}.buy .am{background:#ffb020;color:#111}
.slist li .buy{grid-column:2 / -1}
.buybox{display:flex;align-items:center;gap:1rem;flex-wrap:wrap;margin:1.2rem 0 0;padding:.9rem 1.1rem;background:var(--panel);border:1px solid var(--line);border-left:4px solid #ff5400}
.buybox b{font:800 1.05rem var(--head);color:var(--hi)}.buybox small{flex-basis:100%;font:400 .72rem var(--mono);color:var(--mut)}
.efe{list-style:none;margin:.6rem 0 1.4rem;padding:0;display:grid;gap:.4rem}
.efe li{padding:.7rem 1rem;background:var(--panel);border:1px solid var(--line);font:400 .95rem/1.5 var(--body);color:var(--dek)}
.efe li b{font:800 .95rem var(--head);color:var(--hi);margin-right:.3rem}.efe li span{font:400 .8rem var(--mono);color:var(--mut);margin-right:.3rem}
.efe.today li{border-left:4px solid var(--blue);font-size:1.05rem}.efe-m{font:800 1.1rem var(--head);color:var(--hi);margin:1.6rem 0 .2rem;text-transform:capitalize}
.ficha{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.6rem;margin:1.2rem 0 .4rem}
.ficha div{background:var(--panel);border:1px solid var(--line);padding:.7rem .9rem}.ficha dt{font:700 .66rem var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mut)}
.ficha dd{margin:.2rem 0 0;font:700 .95rem/1.35 var(--head);color:var(--hi)}
.calist{list-style:none;margin:.4rem 0 1rem;padding:0;display:grid;gap:.45rem}
.calist li{display:grid;grid-template-columns:4.2rem 1fr;gap:.9rem;align-items:center;padding:.75rem 1rem;background:var(--panel);border:1px solid var(--line)}
.calist li:hover{border-color:var(--blue)}.calist .cd{font:800 .9rem var(--head);color:var(--cyan);text-transform:uppercase}
.calist .cn{font:700 1rem/1.3 var(--head);color:var(--hi)}.calist .cn a{color:inherit;text-decoration:none}.calist .cn a:hover{color:var(--cyan)}
.calist .cn small{display:block;font:400 .75rem var(--mono);color:var(--mut);margin-top:.15rem}.calist li .buy{grid-column:2}
.efe .share{display:flex;gap:.4rem;flex-wrap:wrap;margin-top:.55rem}
.efe .share a,.efe .share button{font:700 .66rem var(--mono);text-transform:uppercase;letter-spacing:.06em;padding:.3rem .6rem;border:1px solid var(--line);background:transparent;color:var(--mut);text-decoration:none;cursor:pointer;transition:color .12s,border-color .12s}
.efe .share a:hover,.efe .share button:hover{color:var(--hi);border-color:var(--blue)}.efe .share button[hidden]{display:none}
.efe li:target{border-color:var(--blue);box-shadow:0 0 0 3px rgba(10,108,255,.3)}
/* calendario mensual */
.calwrap{margin:1rem 0 2rem;padding:1.1rem;background:linear-gradient(160deg,#0b1226,#070a14 60%);border:1px solid var(--line);position:relative;overflow:hidden}
.calwrap:before{content:"";position:absolute;inset:-40% -20% auto auto;width:60%;height:80%;background:radial-gradient(closest-side,rgba(0,150,255,.16),transparent);pointer-events:none}
.cal-nav{display:none;align-items:center;justify-content:space-between;gap:1rem;margin-bottom:1rem;position:relative}
.calwrap.js .cal-nav{display:flex}.cal-nav b{font:800 1.5rem var(--head);color:var(--hi);text-transform:capitalize;text-align:center;flex:1}
.cal-nav b small{display:block;font:700 .68rem var(--mono);letter-spacing:.14em;color:var(--cyan);text-transform:uppercase;margin-top:.15rem}
.cal-nav button{width:46px;height:46px;border-radius:50%;background:rgba(255,255,255,.04);border:1px solid var(--line);color:var(--hi);font:800 1.1rem var(--mono);cursor:pointer;transition:all .15s}
.cal-nav button:hover:not(:disabled){border-color:var(--cyan);box-shadow:0 0 0 3px rgba(0,200,255,.15);transform:scale(1.06)}.cal-nav button:disabled{opacity:.3;cursor:default}
.calwrap.js .cal-month:not(.on){display:none}.cal-month{position:relative;animation:calin .25s ease}@keyframes calin{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.cal-month h3{font:800 1.2rem var(--head);color:var(--hi);margin:1.2rem 0 .6rem}.calwrap.js .cal-month h3{display:none}
.cal-grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}
.cal-wd{font:700 .7rem var(--mono);letter-spacing:.12em;text-align:center;color:var(--mut);padding:.35rem 0}.cal-wd.we{color:#7a8fd6}
.cal-day{min-height:6.2rem;padding:.45rem .5rem;background:rgba(255,255,255,.025);border:1px solid rgba(255,255,255,.06);border-radius:8px;font:400 .76rem/1.3 var(--body);overflow:hidden;transition:transform .12s,border-color .12s,background .12s}
.cal-day.we{background:rgba(120,140,255,.05)}.cal-day.empty{background:transparent;border-color:transparent}.cal-day.past{opacity:.45}
.cal-day.has{background:linear-gradient(160deg,rgba(0,110,255,.22),rgba(0,200,255,.06));border-color:rgba(0,170,255,.45)}
.cal-day.has:hover{transform:translateY(-2px);border-color:var(--cyan);box-shadow:0 6px 18px rgba(0,120,255,.25)}
.cal-day.today{box-shadow:0 0 0 2px var(--cyan),0 0 18px rgba(0,200,255,.35)}.cal-day.today .dn:after{content:"HOY";margin-left:.4rem;padding:.05rem .35rem;background:var(--cyan);color:#001;border-radius:4px;font-size:.6rem}
.cal-day .dn{display:block;font:800 .8rem var(--mono);color:var(--mut);margin-bottom:.3rem}.cal-day.has .dn{color:var(--hi)}.cal-day .dn i{display:none;font-style:normal;color:var(--cyan)}
.cal-day ul{list-style:none;margin:0;padding:0;display:grid;gap:.25rem}.cal-day li{display:flex;flex-direction:column;padding:.2rem .35rem;background:rgba(0,0,0,.35);border-left:3px solid var(--cyan);border-radius:3px;color:var(--hi);overflow-wrap:anywhere;font-weight:600}
.cal-day li small{font:600 .62rem var(--mono);color:#8fb4ff;letter-spacing:.04em}.cal-day a{color:var(--hi);text-decoration:none}.cal-day a:hover{color:var(--cyan)}
.cal-day details summary{cursor:pointer;color:var(--cyan);font:700 .7rem var(--mono);margin-top:.3rem}.cal-day details ul{margin-top:.25rem}
@media(max-width:700px){.calwrap{padding:.7rem}.cal-grid{grid-template-columns:1fr}.cal-wd{display:none}.cal-day.empty,.cal-day.none{display:none}.cal-day.today.none{display:grid}.cal-day{min-height:0;display:grid;grid-template-columns:4.8rem 1fr;gap:.7rem;align-items:start}.cal-day .dn{margin:0;font-size:.9rem}.cal-day .dn i{display:block;font-size:.7rem}.cal-day.today .dn:after{display:block;margin:.2rem 0 0;width:fit-content}.cal-day li{font-size:.95rem}.cal-nav b{font-size:1.25rem}}
/* refresh visual (referencias Inspo: bento, superficies con degradado, brillo suave) */
.grid{gap:1.1rem}
@media(min-width:1000px){.grid{grid-template-columns:repeat(6,1fr)}.grid .card{grid-column:span 2}.grid .card.feat{grid-column:span 4;grid-row:span 2}.grid .card.feat+.card{grid-column:span 2}}
.card{border-radius:14px;overflow:hidden;background:linear-gradient(165deg,color-mix(in srgb,var(--panel) 88%,var(--blue) 12%),var(--panel) 55%);border-color:color-mix(in srgb,var(--line) 80%,var(--blue) 20%)}
.card:hover{transform:translateY(-4px);box-shadow:0 14px 34px -10px rgba(10,108,255,.55),0 0 0 1px var(--blue);border-color:var(--blue)}
.card .thumb{border-radius:0;margin-bottom:1rem}.card.feat .thumb{aspect-ratio:2/1}
.card.feat{background:linear-gradient(150deg,color-mix(in srgb,var(--panel) 78%,var(--blue) 22%),var(--panel) 60%)}
.card.feat h2{letter-spacing:-.02em}
.card h2{letter-spacing:-.01em;line-height:1.2}
.tag{border-radius:999px;padding:.12rem .6rem}
.chip{border-radius:999px}
.top a{border-radius:14px;border-top-width:1px;background:linear-gradient(150deg,color-mix(in srgb,var(--panel) 82%,var(--blue) 18%),var(--bg))}
.top a:hover{transform:translateY(-4px);box-shadow:0 14px 34px -10px rgba(10,108,255,.55),0 0 0 1px var(--blue)}
.top .rk{background:linear-gradient(180deg,var(--cyan),var(--blue));-webkit-background-clip:text;background-clip:text;color:transparent}
.btn{border-radius:10px;box-shadow:0 8px 22px -6px rgba(10,108,255,.7)}.btn:hover{transform:translateY(-2px);box-shadow:0 12px 28px -6px rgba(10,108,255,.85)}
.hero{border-bottom-color:transparent}
/* toque premium: movimiento ease-out, cristal, grano fino, entrada escalonada */
:root{--ease:cubic-bezier(.22,1,.36,1)}
html{-webkit-tap-highlight-color:transparent;text-rendering:optimizeLegibility}
::selection{background:rgba(47,208,255,.35);color:#fff}
body{background-image:radial-gradient(70% 40% at 50% -5%,rgba(10,108,255,.10),transparent 70%);background-repeat:no-repeat}
.site-head{background:color-mix(in srgb,var(--headbg) 78%,transparent);-webkit-backdrop-filter:saturate(1.4) blur(14px);backdrop-filter:saturate(1.4) blur(14px);border-bottom-color:transparent;box-shadow:0 1px 0 rgba(255,255,255,.06),0 10px 30px -18px rgba(0,0,0,.8)}
.card,.top a,.btn,.chip,.nav a,.cal-day,.cal-nav button{transition-timing-function:var(--ease);transition-duration:.28s}
.card{box-shadow:0 1px 0 rgba(255,255,255,.05) inset,0 12px 28px -18px rgba(0,0,0,.9)}
.card .thumb img{transition:transform .7s var(--ease)}.card:hover .thumb img{transform:scale(1.045)}
.card h2,.lead-title,.dhero h1{text-wrap:balance}.card p{text-wrap:pretty}
.sec-title::after{background:linear-gradient(90deg,var(--line),transparent)}
.hero-title .g{background:linear-gradient(180deg,#5aa2ff,var(--blue));-webkit-background-clip:text;background-clip:text;color:transparent;text-shadow:none;filter:drop-shadow(0 0 .35em rgba(10,108,255,.5))}
[data-theme=light] .hero-title .g{background:none;color:var(--blue);filter:none;text-shadow:.045em .045em 0 var(--blue-d)}
body:after{content:"";position:fixed;inset:0;z-index:100;pointer-events:none;opacity:.035;mix-blend-mode:overlay;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
.hero .wrap>*{animation:rise .7s var(--ease) both}.hero .wrap>*:nth-child(2){animation-delay:.08s}.hero .wrap>*:nth-child(3){animation-delay:.16s}.hero .wrap>*:nth-child(n+4){animation-delay:.24s}
.grid>.card{animation:rise .6s var(--ease) both}.grid>.card:nth-child(2){animation-delay:.06s}.grid>.card:nth-child(3){animation-delay:.12s}.grid>.card:nth-child(4){animation-delay:.18s}.grid>.card:nth-child(n+5){animation-delay:.24s}
a,button,summary,[role=button]{cursor:pointer}
@media(hover:none){.card:hover,.top a:hover,.btn:hover,.cal-day.has:hover{transform:none;box-shadow:none}.card:hover .thumb img{transform:none}}
@media(prefers-reduced-motion:reduce){.hero .wrap>*,.grid>.card{animation:none!important}}
/* premium II: transiciones entre páginas, 404, lectura */
@view-transition{navigation:auto}
::view-transition-old(root),::view-transition-new(root){animation-duration:.25s;animation-timing-function:var(--ease)}
@keyframes imgin{from{opacity:0;filter:blur(10px);transform:scale(1.04)}to{opacity:1;filter:none;transform:none}}
.thumb img,.pic img{animation:imgin .6s var(--ease) both}
#progress{height:2px;background:linear-gradient(90deg,var(--blue),var(--cyan));box-shadow:0 0 10px rgba(47,208,255,.6)}
#totop{border-radius:50%;opacity:0;transform:translateY(10px);transition:opacity .3s var(--ease),transform .3s var(--ease),border-color .2s}#totop.on{transform:none}
.nf{text-align:center;padding:clamp(2.5rem,8vw,5rem) 0 4rem;position:relative;isolation:isolate}
.nf:before{content:"";position:absolute;inset:0;z-index:-1;background:radial-gradient(50% 55% at 50% 30%,rgba(10,108,255,.28),transparent 70%)}
.nf-m{display:block;margin:0 auto;animation:float 4s ease-in-out infinite}@keyframes float{50%{transform:translateY(-8px)}}
.nf-c{font:800 clamp(5rem,22vw,10rem)/.9 var(--head);margin:.2rem 0 0;letter-spacing:-.06em;background:linear-gradient(180deg,#5aa2ff,var(--blue) 60%,transparent);-webkit-background-clip:text;background-clip:text;color:transparent}
.nf h1{font:800 clamp(1.5rem,4vw,2.2rem) var(--head);color:var(--hi);margin:.6rem 0 .5rem;text-wrap:balance}.nf p{color:var(--mut)}
.nf-l{list-style:none;margin:1.8rem 0 0;padding:0;display:flex;flex-wrap:wrap;gap:.6rem;justify-content:center}
.nf-l a{display:inline-block;padding:.5rem .9rem;border:1px solid var(--line);border-radius:999px;color:var(--fg);text-decoration:none;font:700 .74rem var(--mono);letter-spacing:.06em;text-transform:uppercase;transition:all .25s var(--ease)}.nf-l a:hover{border-color:var(--cyan);color:var(--hi);transform:translateY(-2px)}
.opin{margin:1.6rem 0 1.4rem;max-width:66ch;padding:1rem 1.2rem 1.05rem;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--cyan);border-radius:0 12px 12px 0}.opin h2{margin:0 0 .4rem;font:700 .74rem var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--cyan)}.opin p{margin:0;font-size:1.04rem;line-height:1.65;color:var(--hi)}
.doc .body blockquote{margin:1.4rem 0;padding:.3rem 0 .3rem 1.2rem;border-left:3px solid var(--blue);font-size:1.12em;color:var(--hi);font-style:italic}
.doc .read .left{color:var(--cyan)}
.toc{display:none}
@media(min-width:1380px){.toc{display:block;position:fixed;left:calc(50% + 420px);top:7rem;width:200px;font:400 .78rem/1.4 var(--mono)}
.toc b{display:block;font:700 .66rem var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--mut);margin-bottom:.6rem}
.toc a{display:block;padding:.3rem 0 .3rem .8rem;border-left:2px solid var(--line);color:var(--mut);text-decoration:none;transition:all .25s var(--ease)}.toc a:hover{color:var(--hi)}.toc a.on{border-color:var(--cyan);color:var(--hi)}}
.selshare{position:absolute;z-index:120;transform:translate(-50%,-110%);background:var(--blue);color:#fff;border:0;border-radius:999px;padding:.45rem .9rem;font:700 .74rem var(--mono);letter-spacing:.06em;cursor:pointer;box-shadow:0 8px 22px -6px rgba(10,108,255,.8);animation:rise .2s var(--ease)}
/* modo claro cuidado */
[data-theme=light] body{background-image:radial-gradient(70% 40% at 50% -5%,rgba(10,108,255,.07),transparent 70%)}
[data-theme=light] .site-head{box-shadow:0 1px 0 rgba(16,24,40,.06),0 10px 30px -22px rgba(16,24,40,.3)}
[data-theme=light] .card{background:var(--panel);border-color:var(--line);box-shadow:0 1px 2px rgba(16,24,40,.05),0 14px 30px -20px rgba(16,24,40,.25)}
[data-theme=light] .card.feat{background:linear-gradient(150deg,#fff,#eef3ff)}
[data-theme=light] .card:hover,[data-theme=light] .top a:hover{box-shadow:0 18px 36px -16px rgba(10,95,214,.35),0 0 0 1px var(--blue)}
[data-theme=light] .top a{background:linear-gradient(150deg,#fff,#eef3ff)}
[data-theme=light] .cal-day{background:#fff;border-color:var(--line)}[data-theme=light] .cal-day.has{background:linear-gradient(160deg,#e3eeff,#fff);border-color:#9bc0ff}
[data-theme=light] .cal-day li{background:rgba(10,95,214,.06);color:var(--hi)}[data-theme=light] .calwrap{background:#fff}
[data-theme=light] ::selection{background:rgba(10,95,214,.25);color:inherit}
.slist.nonum li{grid-template-columns:2rem 1fr auto}.slist .pr small{color:var(--mut);font-size:.72rem}.slist .gname small{color:var(--mut);font:400 .72rem var(--mono);margin-left:.4rem}
@media(max-width:620px){.slist .pr{white-space:normal;flex-wrap:wrap;justify-content:flex-end;text-align:right}}
.steampage h2.efe-m{text-transform:none}
.ocbox{display:flex;align-items:center;gap:1rem;margin:1rem 0;padding:.9rem 1.1rem;background:linear-gradient(150deg,rgba(0,110,255,.16),transparent);border:1px solid var(--line);border-radius:12px}
.ocs{flex:none;display:grid;place-items:center;width:3.6rem;height:3.6rem;border-radius:50%;background:var(--blue);color:#fff;font:800 1.5rem var(--head);box-shadow:0 0 0 4px rgba(10,108,255,.25)}
.ocbox b{display:block;color:var(--hi)}.ocbox small{display:block;color:var(--mut);font:400 .78rem var(--mono);margin:.15rem 0 .3rem}.ocbox a{font:700 .74rem var(--mono);color:var(--cyan);text-decoration:none}
.calist.rel li{display:flex;flex-wrap:wrap;align-items:baseline;gap:.3rem 1rem}.calist.rel li a{font:700 1rem var(--head);color:var(--hi);text-decoration:none}.calist.rel li a:hover{color:var(--cyan)}.calist.rel li span{color:var(--mut);font:400 .8rem var(--mono)}
.btn.ghost{background:transparent;color:var(--hi);border:1px solid var(--line);box-shadow:none;border-radius:10px}.btn.ghost:hover{border-color:var(--cyan);box-shadow:none;transform:translateY(-2px)}
.icsrow{margin:.6rem 0 1rem}
.faq{margin:1.6rem 0}.faq h2{font-size:1.15rem;margin:0 0 .6rem}.faq h3{font-size:.98rem;margin:1rem 0 .2rem}.faq p{margin:0;color:var(--mut)}
.slist.deals li{grid-template-columns:2.4rem 1fr auto;grid-template-areas:"n m p" "a a a";row-gap:.7rem;padding:1rem 1.1rem;border-radius:12px;border-left:3px solid var(--cyan)}
.deals .n{grid-area:n}.deals .dm{grid-area:m;display:flex;flex-direction:column;gap:.2rem;min-width:0}.deals .dp{grid-area:p}.deals .dact{grid-area:a}
.deals .dt{font:700 1.02rem/1.3 var(--head);color:var(--hi);overflow-wrap:anywhere}.deals .dshop{font:400 .72rem var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--mut)}
.deals .dp{display:flex;align-items:baseline;gap:.55rem;justify-content:flex-end;flex-wrap:wrap}.deals .dp b{font:800 1.35rem var(--head);color:var(--hi)}.deals .dp s{font:400 .82rem var(--mono);color:var(--mut)}
.deals .dp .pct{align-self:center;border-radius:6px;padding:.2rem .5rem}
.deals .dact{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;padding-top:.7rem;border-top:1px dashed var(--line)}
.deals .dact .buy{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;grid-column:auto}
.btn.sm{padding:.42rem .75rem;font-size:.7rem;border-radius:8px}
@media(max-width:620px){.slist.deals li{grid-template-columns:2rem 1fr;grid-template-areas:"n m" "p p" "a a"}.deals .dp{justify-content:flex-start;padding-left:2rem}}
.newsbox{margin:3rem 0 0;border-top:1px solid var(--line);background:linear-gradient(180deg,color-mix(in srgb,var(--blue) 9%,transparent),transparent)}
.nl{display:grid;grid-template-columns:1fr 1fr;gap:1.6rem 2.4rem;align-items:center;padding:2rem 0}
.nl h2{margin:0 0 .35rem;font:800 1.3rem var(--head)}.nl p{margin:0;color:var(--mut)}
.nlf{display:flex;flex-wrap:wrap;gap:.6rem}.nlf input[type=email]{flex:1 1 220px;min-width:0;padding:.75rem .9rem;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--hi);font:400 .95rem var(--body,inherit)}
.nlf input[type=email]:focus{outline:2px solid var(--cyan);outline-offset:1px}.nlf button{border:0;cursor:pointer}
.nlc{flex:1 0 100%;font-size:.78rem;color:var(--mut)}.nlc input{margin-right:.4rem}.nlc a{color:var(--cyan)}
.nlm{flex:1 0 100%;margin:0;font-size:.82rem;color:var(--cyan)}.nlm.err{color:#ff8a80}.nlm:empty{display:none}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media(max-width:720px){.nl{grid-template-columns:1fr}}
/* reacciones más visibles */
.react button{padding:.65rem .95rem;font-size:.9rem;position:relative}
.react button .e{font-size:1.35rem;transition:transform .15s}.react button:hover .e{transform:scale(1.2) rotate(-6deg)}
.react button b{background:var(--deep);padding:.05rem .45rem;border:1px solid var(--line)}
.react button[aria-pressed=true] b{background:#fff;color:var(--blue);border-color:#fff}
.react button[aria-pressed=true]{color:#fff}
.burst{position:absolute;left:50%;top:0;font-size:1.4rem;pointer-events:none;animation:burst .8s ease-out forwards}
@keyframes burst{to{transform:translate(var(--dx),-70px) scale(1.5);opacity:0}}
.poll [data-opt].lead .lab{font-weight:700}.poll.voted [data-opt].lead .bar{background:rgba(10,108,255,.6)}
.poll .bar{background:rgba(10,108,255,.4)}
.share .native{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:3px 3px 0 var(--blue-d)}
.share .native:hover{color:#fff}
@media(prefers-reduced-motion:reduce){.burst{display:none}#progress{transition:none}}
"""


import hashlib, re
MIN_INDEX = seo.MIN_INDEX

def asset_ver_of(text):
    return hashlib.md5(text.encode()).hexdigest()[:8]

def e(s):
    return html.escape(str(s or ""), quote=True)

def fecha(ts):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(ts))

ROBOTS_OK = "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"

def head(cfg, title, desc, canonical, og_type="website", extra="", image=None, robots=ROBOTS_OK, img_wh=None,
         prev=None, next_=None, published=None, preload=None, css_v="0"):
    base = cfg["base_url"].rstrip("/")
    og_img = image or f"{base}/assets/img/og-image.png"
    w, h = img_wh or ((1200, 630) if not image else (None, None))
    dims = (f'<meta property="og:image:width" content="{w}"><meta property="og:image:height" content="{h}">' if w else "")
    art = f'<meta property="article:published_time" content="{published}">' if published else ""
    links = (f'<link rel="prev" href="{e(prev)}">' if prev else "") + (f'<link rel="next" href="{e(next_)}">' if next_ else "")
    pre = preload or ""
    verif = "".join(f'<meta name="{n}" content="{e(cfg[k])}">' for k, n in (("google_site_verification", "google-site-verification"), ("bing_site_verification", "msvalidate.01")) if cfg.get(k))
    return f"""<!doctype html><html lang="es-ES"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#000000">{verif}
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="{robots}">
<link rel="canonical" href="{e(canonical)}"><link rel="alternate" hreflang="es" href="{e(canonical)}"><link rel="alternate" hreflang="x-default" href="{e(canonical)}">{links}
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{e(cfg['site_name'])}" href="/feed.xml">
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/archivo-latin-800-normal.woff2" crossorigin>{pre}
<link rel="stylesheet" href="/style.css?v={css_v}">
<script>try{{var t=localStorage.getItem("kc:theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<meta property="og:site_name" content="{e(cfg['site_name'])}"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{og_img}">{dims}<meta property="og:locale" content="es_ES">{art}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{og_img}">{extra}</head><body>
<a class="skip" href="#main">Saltar al contenido</a>
<header class="site-head"><div class="wrap"><a class="brand" href="/" aria-label="{e(cfg['site_name'])}: inicio">
<img src="/assets/img/logo.webp" srcset="/assets/img/logo.webp 1x,/assets/img/logo-2x.webp 2x" width="29" height="42" alt="">
<span>Kookye Cat <b>Games</b></span></a>
<nav class="nav" aria-label="Principal"><a class="q" href="/buscar/">Buscar</a><button type="button" id="theme" class="ico" aria-label="Cambiar entre tema oscuro y claro"></button></nav>{menu_html()}</div></header>
"""

SITE_JS_V = "0"
DEVS_JS_V = "0"
MENU_SECS = []
MENU_GAMES = False
MENU_CAL = False
MENU_FREE = {}
MENU_WEEKLY = False

def menu_html():
    secs = "".join(f'<a href="/{k}/">{e(SECTIONS[k][0])}</a>' for k in MENU_SECS)
    games = '<a href="/juegos/">Juegos</a>' if MENU_GAMES else ""
    return ('<details class="menu" id="menu"><summary aria-label="Abrir menú"><span class="bars" aria-hidden="true"><i></i><i></i><i></i></span></summary>'
            '<nav class="mpanel" aria-label="Menú"><a href="/">Noticias</a><a href="/buscar/">Buscar</a>'
            '<a class="hot" href="/mejor-desarrolladora/">Mejor desarrolladora <em>Votar</em></a>'
            '<a href="/mejor-saga/">Mejor saga</a><a href="/mejor-consola/">Mejor consola</a><a href="/hoy-en-la-historia/">Hoy en la historia</a>' + ('<a href="/calendario-lanzamientos/">Calendario de lanzamientos</a><a href="/lanzamientos-esta-semana/">Lanzamientos de la semana</a>' if MENU_CAL else "") + ('<a href="/resumen-semanal/">Resumen semanal</a>' if MENU_WEEKLY else "") + secs + games +
            '<hr><a href="/ofertas-steam/">Ofertas de Steam</a><a href="/mas-vendidos-steam/">Más vendidos en Steam</a><a href="/proximos-lanzamientos-steam/">Próximos lanzamientos</a>'
            + ("".join(f'<a href="/{k}/">{e(FREE_PAGES[k][3])}</a>' for k in FREE_PAGES if MENU_FREE.get(k))) +
            '<hr><a href="/sobre-el-sitio/">Cómo funciona</a><a href="/correcciones/">Correcciones</a><a href="/contacto/">Contacto</a></nav></details>')

def news_form(cfg):
    """Suscripción a la newsletter (MailerLite). Solo aparece si config.json → newsletter_action tiene la URL de acción del formulario."""
    act = (cfg.get("newsletter_action") or "").strip()
    api = bool(cfg.get("newsletter"))
    if not api and not act.startswith("https://assets.mailerlite.com/"):
        return ""
    extra = "" if api else '<input type="hidden" name="ml-submit" value="1"><input type="hidden" name="anticsrf" value="true">'
    return (f'<section class="newsbox" aria-labelledby="nl-t"><div class="wrap"><div class="nl"><div><h2 id="nl-t">Resumen semanal por email</h2>'
            f'<p>Lo más importante de la semana en videojuegos, cada semana en tu correo. Sin spam y te das de baja cuando quieras.</p></div>'
            f'<form class="nlf" {'data-api="1" action="/gracias-newsletter/"' if api else f'action="{e(act)}" method="post"'}><label class="sr" for="nl-e">Tu correo electrónico</label>'
            f'<input id="nl-e" type="email" name="fields[email]" placeholder="tu@correo.com" autocomplete="email" required>'
            f'{extra}<button class="btn" type="submit">Suscribirme</button><p class="nlm" role="status" aria-live="polite"></p>'
            f'<label class="nlc"><input type="checkbox" required> Acepto recibir la newsletter y la <a href="/privacidad/">política de privacidad</a>.</label></form></div></div></section>')

def foot(cfg, secs=()):
    year = time.strftime("%Y")
    sec = "".join(f'<a href="/{k}/">{e(SECTIONS[k][0])}</a>' for k in secs)
    return news_form(cfg) + f"""<footer class="site-foot"><div class="wrap"><div class="foot">
<a href="/" aria-label="Inicio"><img src="/assets/img/logo.webp" srcset="/assets/img/logo.webp 1x,/assets/img/logo-2x.webp 2x" width="38" height="56" alt="Kookye Cat" loading="lazy"></a>
<nav aria-label="Secciones">{sec}</nav>
<nav aria-label="Pie"><a href="/sobre-el-sitio/">Cómo funciona</a><a href="/mejor-desarrolladora/">Rankings</a><a href="/hoy-en-la-historia/">Efemérides</a><a href="/ofertas-steam/">Ofertas Steam</a><a href="/correcciones/">Correcciones</a><a href="/contacto/">Contacto</a><a href="/aviso-legal/">Aviso legal</a><a href="/privacidad/">Privacidad</a><a href="/cookies/">Cookies</a><a href="/feed.xml">RSS</a></nav></div>
<p class="copy-line">© {year} {e(cfg['site_name'])}. Textos redactados con ayuda de IA a partir de fuentes enlazadas y sin revisión humana previa. Marcas y contenidos de terceros pertenecen a sus titulares.</p>
</div></footer><script src="/assets/js/site.js?v={SITE_JS_V}" defer></script></body></html>"""

REACTS = (("like", "👍", "Me gusta"), ("hype", "🔥", "Hype"), ("wow", "😮", "Sorpresa"), ("meh", "😐", "Meh"), ("angry", "😡", "Enfado"))

def comments_html(cfg, url):
    """Sección de comentarios (Remark42 propio). Vacía si no están activados."""
    c = comm.conf(cfg)
    if not c:
        return ""
    return (f'<section id="comentarios" class="comments" aria-labelledby="com-h"><h2 id="com-h">Comentarios</h2>'
            f'<p class="note">Para comentar inicias sesión con Google o Discord; no vemos tu contraseña. Seguimos las <a href="/aviso-legal/#comentarios">normas de los comentarios</a> '
            f'y tratamos tus datos según la <a href="/privacidad/">política de privacidad</a>.</p>'
            f'<div id="remark42" data-host="{e(c["host"])}" data-site="{e(c["site_id"])}" data-url="{e(url)}"></div>'
            f'<noscript><p class="note">Activa JavaScript para ver y escribir comentarios.</p></noscript></section>'
            f'<script src="/assets/js/comments.js?v={seo.asset_ver("assets/js/comments.js")}" defer></script>')

def interact_html(cfg, s, url):
    base = cfg["base_url"].rstrip("/")
    rx = "".join(f'<button type="button" data-kind="{k}" aria-pressed="false" aria-label="{e(n)}"><span class="e" aria-hidden="true">{em}</span>{e(n)} <b>0</b></button>'
                 for k, em, n in REACTS)
    poll = ""
    duel = ""
    if s["poll"] and json.loads(s["poll"]).get("args"):
        p = json.loads(s["poll"])
        from urllib.parse import quote as _q
        ch = _q(f'{p["question"]} ¿De qué lado estás? ', safe=""); cu = _q(url, safe="")
        sides = "".join(f'<button type="button" data-opt="{i}"><span class="bar"></span><span class="lab"><b>{e(o)}</b><em>{e(p["args"][i])}</em></span>'
                        f'<span class="pct"></span></button>' for i, o in enumerate(p["options"]))
        sides = sides.replace('</button><button', '</button><span class="vs" aria-hidden="true">VS</span><button', 1)
        duel = (f'<div class="duel poll" role="group" aria-label="El Duelo del Gato"><div class="dh"><img src="/assets/img/logo.webp" width="20" height="29" alt="">'
                f'<span>El Duelo del Gato</span><small>Elige bando. El gato no se moja.</small></div>'
                f'<div class="dq">{e(p["question"])}</div><div class="opts">{sides}</div><p class="total"></p>'
                f'<div class="dc">Retar a un amigo: <a href="https://wa.me/?text={ch}%20{cu}" target="_blank" rel="nofollow noopener noreferrer">WhatsApp</a>'
                f'<a href="https://twitter.com/intent/tweet?text={ch}&url={cu}" target="_blank" rel="nofollow noopener noreferrer">X</a></div></div>')
    elif s["poll"] and json.loads(s["poll"]).get("kind") == "prediction":
        p = json.loads(s["poll"]); o = s.get("outcome")
        opts = "".join(f'<button type="button" data-opt="{i}"><span class="bar"></span><span class="lab">{e(x)}</span><span class="pct"></span></button>'
                       for i, x in enumerate(p["options"]))
        verdict = ('<p class="verdict ok">Resultado: rumor confirmado. Acertaron los que votaron «Sí».</p>' if o == "si" else
                   '<p class="verdict no">Resultado: rumor desmentido. Acertaron los que votaron «No».</p>' if o == "no" else
                   '<p class="note">Cuando se confirme o se desmienta, aquí verás quién acertó.</p>')
        poll = (f'<div class="poll pred" role="group" aria-label="Predicción del lector" data-outcome="{({"si": "0", "no": "1"}).get(o, "")}">'
                f'<div class="dh"><span>Predicción del lector</span></div><div class="pq">{e(p["question"])}</div>{opts}<p class="total"></p>{verdict}</div>')
    elif s["poll"]:
        p = json.loads(s["poll"])
        opts = "".join(f'<button type="button" data-opt="{i}"><span class="bar"></span><span class="lab">{e(o)}</span><span class="pct"></span></button>'
                       for i, o in enumerate(p["options"]))
        poll = f'<div class="poll" role="group" aria-label="Encuesta"><p>{e(p["question"])}</p>{opts}<p class="total"></p></div>'
    from urllib.parse import quote
    u, t = quote(url, safe=""), quote(s["title"] + " — " + cfg["site_name"], safe="")
    share = (f'<div class="share"><span class="mut" style="font:400 .74rem var(--mono)">Compartir:</span>'
             f'<button type="button" class="native" data-native hidden>Compartir…</button>'
             f'<a href="https://wa.me/?text={t}%20{u}" target="_blank" rel="nofollow noopener noreferrer">WhatsApp</a>'
             f'<a href="https://twitter.com/intent/tweet?text={t}&url={u}" target="_blank" rel="nofollow noopener noreferrer">X</a>'
             f'<a href="https://t.me/share/url?url={u}&text={t}" target="_blank" rel="nofollow noopener noreferrer">Telegram</a>'
             f'<a href="https://bsky.app/intent/compose?text={t}%20{u}" target="_blank" rel="nofollow noopener noreferrer">Bluesky</a>'
             f'<button type="button" data-copy>Copiar enlace</button></div>')
    return (f'<section class="interact" id="interact" data-slug="{e(s["slug"])}" aria-label="Interacción">'
            f'<div id="live" hidden>{duel}<h2>¿Qué te ha parecido?</h2><div class="react">{rx}</div>{poll}</div>{share}</section>')

def top_voted(cfg, days=7, limit=3):
    """[(slug, puntos)] de las noticias con más reacciones+votos en los últimos `days` días (lee data/interact.db)."""
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "interact.db")
    if not os.path.exists(path):
        return []
    import sqlite3
    since = time.strftime("%Y-%m-%d", time.gmtime(time.time() - days * 86400))
    try:
        c = sqlite3.connect(path)
        rows = c.execute("SELECT slug, SUM(n) s FROM daily WHERE day>=? GROUP BY slug HAVING s>0 ORDER BY s DESC LIMIT ?",
                         (since, limit * 3)).fetchall()
        c.close()
    except sqlite3.Error:
        return []
    return rows

def copy_assets(out):
    src, dst = "assets", os.path.join(out, "assets")
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "src"]          # los originales no se publican
        rel = os.path.relpath(root, src)
        os.makedirs(os.path.join(dst, rel), exist_ok=True)
        for fn in files:
            s, d = os.path.join(root, fn), os.path.join(dst, rel, fn)
            if not os.path.exists(d) or os.path.getsize(d) != os.path.getsize(s) or os.path.getmtime(d) < os.path.getmtime(s):
                shutil.copy2(s, d)
    shutil.copy2(os.path.join(src, "img", "favicon.ico"), os.path.join(out, "favicon.ico"))

def _pil():
    try:
        from PIL import Image
        return Image
    except ImportError:
        return None

def make_thumb(src, dst, w=640):
    """Miniatura WebP de `w` px de ancho. Devuelve (ancho, alto) o None."""
    Image = _pil()
    if not Image or not os.path.exists(src):
        return None
    try:
        im = Image.open(src); im.load()
        if im.width <= w + 60:
            return None
        h = round(im.height * w / im.width)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            im.convert("RGB").resize((w, h), Image.LANCZOS).save(dst, "WEBP", quality=70, method=6)
        return w, h
    except Exception:
        return None

def avg_color(path):
    Image = _pil()
    try:
        r, g, b = Image.open(path).convert("RGB").resize((1, 1), 1).getpixel((0, 0))
        return "%02x%02x%02x" % (r // 2, g // 2, b // 2)
    except Exception:
        return None

PLAT_RGB = {"nintendo": (201, 54, 62), "playstation": (37, 99, 201), "xbox": (47, 143, 58), "pc": (91, 104, 130), "rumores": (255, 176, 32)}

def make_og(s, pics_dir, dst):
    """Imagen social 1200x630: foto de la noticia oscurecida, titular en Archivo, etiqueta de plataforma y marca."""
    Image = _pil()
    if not Image:
        return False
    from PIL import ImageDraw, ImageFont, ImageFilter
    W, H = 1200, 630
    try:
        bg = Image.new("RGB", (W, H), (0, 0, 0))
        first = s["pics"][0] if s["pics"] else None
        if first and os.path.exists(os.path.join(pics_dir, first["file"])):
            ph = Image.open(os.path.join(pics_dir, first["file"])).convert("RGB")
            k = max(W / ph.width, H / ph.height)
            ph = ph.resize((round(ph.width * k), round(ph.height * k)), Image.LANCZOS)
            x, y = (ph.width - W) // 2, int((ph.height - H) * 0.25)
            bg = ph.crop((x, y, x + W, y + H))
        else:
            glow = Image.new("RGB", (W, H), (0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.ellipse((300, -300, 900, 300), fill=(10, 80, 200)); bg = glow.filter(ImageFilter.GaussianBlur(120))
        ov = Image.new("RGBA", (W, H)); od = ImageDraw.Draw(ov)
        for yy in range(H):
            a = int(255 * min(1, 0.25 + 0.9 * (yy / H) ** 1.3))
            od.line((0, yy, W, yy), fill=(0, 0, 0, min(235, a)))
        bg = Image.alpha_composite(bg.convert("RGBA"), ov).convert("RGB")
        d = ImageDraw.Draw(bg)
        ttf = os.path.join("assets", "src", "archivo-800.ttf")
        if not os.path.exists(ttf):
            ttf = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        words, size = s["title"].split(), 68
        while True:
            f = ImageFont.truetype(ttf, size); lines, cur = [], ""
            for w in words:
                t = (cur + " " + w).strip()
                if d.textlength(t, font=f) <= W - 120:
                    cur = t
                else:
                    lines.append(cur); cur = w
            lines.append(cur)
            if len(lines) <= 3 or size <= 40:
                break
            size -= 4
        lines = lines[:3]
        lh = int(size * 1.08); y0 = H - 70 - lh * len(lines)
        for i, ln in enumerate(lines):
            d.text((60, y0 + i * lh), ln, font=f, fill=(255, 255, 255))
        fs = ImageFont.truetype(ttf, 26)
        d.text((W - 60 - d.textlength("kookyecat.es", font=fs), 40), "kookyecat.es", font=fs, fill=(255, 255, 255))
        d.text((60, 40), "KOOKYE CAT", font=fs, fill=(255, 255, 255))
        d.text((60 + d.textlength("KOOKYE CAT ", font=fs), 40), "GAMES", font=fs, fill=(10, 108, 255))
        k = next((k for k in s["secs"] if k != "rumores"), None)
        if k:
            lab = SECTIONS[k][0].upper(); tw = d.textlength(lab, font=fs)
            d.rectangle((60, y0 - 52, 60 + tw + 28, y0 - 14), fill=PLAT_RGB.get(k, (91, 104, 130)))
            d.text((74, y0 - 51), lab, font=fs, fill=(255, 255, 255))
        bg.save(dst, "JPEG", quality=82, optimize=True)
        return True
    except Exception as ex:
        print(f"[publish] og: {ex}")
        return False

def read_min(s):
    return max(1, round(len((s["body"] or "").split()) / 200))

def plats(s, link=False):
    return "".join((f'<a class="plat p-{k}" href="/{k}/">{e(SECTIONS[k][0])}</a>' if link else f'<span class="plat p-{k}">{e(SECTIONS[k][0])}</span>')
                   for k in s.get("secs", []) if k != "rumores")

def pic_tag(p, eager=False, sizes="100vw", cls=""):
    src = f'/media/{e(p["t"])}' if p.get("t") else f'/media/{e(p["file"])}'
    ss = f' srcset="/media/{e(p["t"])} 640w, /media/{e(p["file"])} {p["w"]}w" sizes="{sizes}"' if p.get("t") else ""
    return (f'<img src="{src}"{ss} width="{p["w"]}" height="{p["h"]}" alt="" loading="{"eager" if eager else "lazy"}"'
            f'{" fetchpriority=\"high\"" if eager else ""} decoding="async">')

def thumb_style(p, slug=None):
    st = (f'background:#{e(p["c"])};' if p.get("c") else "") + (f'view-transition-name:t-{e(slug)}' if slug else "")
    return f' style="{st.rstrip(";")}"' if st else ""

def rumor_tag(s):
    if not s["rumor"]:
        return ""
    o = s.get("outcome")
    return (' <span class="tag ok">Rumor confirmado</span>' if o == "si" else ' <span class="tag no">Rumor desmentido</span>' if o == "no"
            else ' <span class="tag">Rumor</span>')

def scoreboard(cfg, stories):
    """Puntos por plataforma: cada reacción y voto de una noticia suma a las plataformas de esa noticia. Lee data/interact.db."""
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "interact.db")
    pts = {k: 0 for k in SECTIONS if k != "rumores"}
    if not os.path.exists(path):
        return pts
    import sqlite3
    try:
        c = sqlite3.connect(path)
        votes = dict(c.execute("SELECT slug, SUM(n) FROM daily GROUP BY slug").fetchall())
        c.close()
    except sqlite3.Error:
        return pts
    for s in stories:
        for k in s["secs"]:
            if k in pts:
                pts[k] += int(votes.get(s["slug"], 0) or 0)
    return pts

def has_duel(s):
    try:
        return bool(s.get("poll") and json.loads(s["poll"]).get("args"))
    except Exception:
        return False

def duel_tag(s):
    return ' <span class="duel-tag">Duelo</span>' if has_duel(s) else ""

def card(s, i, pics, big=False, eager=False):
    srcs = json.loads(s["sources"]); n = len(srcs)
    rumor = rumor_tag(s)
    url = f'/noticias/{e(s["slug"])}/'
    thumb = (f'<a class="thumb" href="{url}" tabindex="-1" aria-hidden="true"{thumb_style(pics[0], s["slug"])}>'
             f'{pic_tag(pics[0], eager, "(min-width:1160px) 1080px, 100vw" if big else "(min-width:760px) 540px, 100vw")}</a>') if pics else ""
    meta = (f'<div class="meta"><time datetime="{iso(s["published_at"])}" title="{fecha(s["published_at"])}">{fecha(s["published_at"])}</time>'
            f'<span class="read">{read_min(s)} min lectura</span><span>{n} fuente{"s" if n != 1 else ""}</span>{plats(s)}{rumor}{duel_tag(s)}</div>')
    text = f'{meta}<h2><a href="{url}">{e(s["title"])}</a></h2><p>{e(s["dek"])}</p>'
    secs = " ".join(s.get("secs", []))
    if big and pics:
        return f'<article class="card feat has" data-secs="{secs}">{thumb}<div class="fb">{text}</div></article>'
    return f'<article class="card{" feat" if big else ""}" data-secs="{secs}">{thumb}{text}</article>'

def dev_emblem(d, folder="devs"):
    for ext in ("svg", "webp", "png", "jpg"):
        if os.path.exists(os.path.join("assets", folder, f"{d['slug']}.{ext}")):
            return (f'<span class="emb logo"><img src="/assets/{folder}/{d["slug"]}.{ext}" alt="Logo de {e(d["name"])}" width="64" height="64" loading="lazy" decoding="async"></span>')
    return f'<span class="emb mono" aria-hidden="true"><b>{e(d["mono"])}</b></span>'

def rank_sets():
    """Rankings votables: el de desarrolladoras (devs.json) y los de rankings.json. Cada uno: id, path, api, items normalizados y textos."""
    devs = json.load(open("devs.json", encoding="utf-8"))["devs"]
    out = [{"id": "devs", "path": "mejor-desarrolladora", "api": "/api/devs", "folder": "devs", "noun": "desarrolladoras", "art": "las",
            "h1a": "La mejor", "h1b": "desarrolladora", "title": "Mejor desarrolladora de videojuegos: vota a las 20 grandes",
            "desc": "Vota del 1 al 10 a las 20 desarrolladoras de videojuegos más importantes y consulta el ranking de los lectores de Kookye Cat Games.",
            "ldname": "Ranking de la mejor desarrolladora de videojuegos", "ldtype": "Organization", "ogtitle": "LA MEJOR DESARROLLADORA", "label": "desarrolladora",
            "lead": "Puntúa del 1 al 10 a las {n} grandes de los videojuegos.", "share": "La mejor desarrolladora de videojuegos",
            "items": [{"slug": d["slug"], "name": d["name"], "meta": f'{d["flag"]} {d["country"]}', "line": " · ".join(d["known"]), "mono": d["mono"], "hue": d["hue"]} for d in devs]}]
    try:
        for r in json.load(open("rankings.json", encoding="utf-8"))["sets"]:
            r = dict(r); r["api"] = f"/api/rank/{r['id']}"; r["folder"] = f"ranking/{r['id']}"; out.append(r)
    except (OSError, ValueError, KeyError):
        pass
    return out

def rank_page(cfg, base, css_v, foot_html, rs, pod_img=None):
    items = rs["items"]; n = len(items); noun = rs["noun"]; art = rs.get("art", "los")
    cards = []
    for i, d in enumerate(items):
        rate = "".join(f'<button type="button" data-s="{k}" style="--k:{k}" aria-pressed="false">{k}</button>' for k in range(1, 11))
        cards.append(
            f'<article class="dev" id="d-{d["slug"]}" data-slug="{d["slug"]}" data-name="{e(d["name"])}" data-i="{i}" style="--h:{d["hue"]}">'
            f'<span class="rk" aria-hidden="true"></span>{dev_emblem(d, rs["folder"])}'
            f'<h3>{e(d["name"])}</h3><p class="dm">{e(d["meta"])}</p>'
            f'<p class="dk">{e(d["line"])}</p>'
            f'<div class="dsc"><div class="ring" style="--p:0"><b class="avg">–</b></div>'
            f'<div class="dst"><span class="n">0</span> <span class="nl">votos</span><span class="bw"><i></i></span></div></div>'
            f'<div class="rate" role="group" aria-label="Puntuar a {e(d["name"])} del 1 al 10" hidden>{rate}</div>'
            f'<button type="button" class="ok" hidden>Confirmar voto</button><p class="mine" hidden></p></article>')
    url = f"{base}/{rs['path']}/"
    ld = seo.ld({"@context": "https://schema.org", "@type": "ItemList", "name": rs["ldname"], "url": url, "numberOfItems": n,
                 "itemListElement": [{"@type": "ListItem", "position": i, "item": ({"@type": "Organization", "name": d["name"]} if rs["ldtype"] == "Organization" else {"@type": "Thing", "name": d["name"]})}
                                     for i, d in enumerate(items, 1)]})
    body = (f'<main id="main" class="devpage"><section class="dhero"><div class="wrap"><span class="eyebrow">Votación abierta · {n} {noun}</span>'
            f'<h1>{rs["h1a"]} <span>{rs["h1b"]}</span></h1>'
            f'<p class="dlead">{e(rs["lead"].format(n=n))} Un voto por IP y por elemento, sin registro.</p>'
            f'<div class="meter" aria-live="polite"><span>Has votado <b id="vcount">0</b> de {n}</span><span class="mbar"><i id="vbar"></i></span></div>'
            f'<button type="button" class="sharebtn" id="sharerank">Compartir el ranking</button>'
            f'<p class="dfin" id="dfin" hidden>¡Completado! Has puntuado {art} {n}. <a id="dshare" target="_blank" rel="nofollow noopener noreferrer" href="#">Compartir en WhatsApp</a></p></div></section>'
            f'<div class="wrap dwide"><section id="podium" class="podium" aria-label="Podio" hidden></section>'
            f'<div class="dtools" role="tablist" aria-label="Ordenar"><button type="button" data-sort="rank" aria-pressed="true">Ranking</button>'
            f'<button type="button" data-sort="az" aria-pressed="false">A–Z</button><button type="button" data-sort="todo" aria-pressed="false">Por votar</button></div>'
            f'<p class="note" id="devnote" hidden>La votación no está disponible ahora mismo. Vuelve en unos minutos.</p>'
            f'<div class="dgrid" id="dgrid" data-api="{rs["api"]}" data-share="{e(rs["share"])}">{"".join(cards)}</div>'
            f'<p class="note dmeth">Cómo se ordena: media ponderada de los votos de los lectores, para que un par de notas altas no coloquen a nadie arriba por sí solas. '
            f'Un voto por IP y por elemento; si compartes red con otras personas, el primer voto de esa IP es el que cuenta. '
            f'Consulta la <a href="/privacidad/">política de privacidad</a>. Las marcas y logotipos pertenecen a sus titulares.</p>'
            f'<nav class="stnav" aria-label="Más rankings">' + "".join(f'<a href="/{r["path"]}/"{" aria-current=\"page\"" if r["id"] == rs["id"] else ""}>{e(r["title"].split(":")[0])}</a>' for r in rank_sets()) + '</nav></div></main>')
    return (head(cfg, title_tag(rs["title"], cfg["site_name"]), rs["desc"], url, extra=ld, css_v=css_v, image=pod_img, img_wh=((1200, 630) if pod_img else None))
            + body + foot_html.replace("</body>", f'<script src="/assets/js/devs.js?v={DEVS_JS_V}" defer></script></body>'))

AFF_NOTE = "Enlaces de afiliado: si compras desde ellos podemos recibir una comisión, sin coste extra para ti."

def buy_links(cfg, name, cls="buy"):
    """Botones de compra con afiliación (Instant Gaming y Amazon). Vacío si no hay ids en config.json → affiliates."""
    from urllib.parse import quote_plus
    af = cfg.get("affiliates") or {}
    q = quote_plus(name)
    out = []
    if af.get("instant_gaming"):
        out.append(f'<a class="b ig" href="https://www.instant-gaming.com/es/busquedas/?q={q}&amp;igr={e(af["instant_gaming"])}" target="_blank" rel="sponsored nofollow noopener noreferrer">Instant Gaming</a>')
    if af.get("amazon_tag"):
        out.append(f'<a class="b am" href="https://www.amazon.es/s?k={q}&amp;i=videogames&amp;tag={e(af["amazon_tag"])}" target="_blank" rel="sponsored nofollow noopener noreferrer">Amazon</a>')
    return f'<span class="{cls}"><span class="bl">Comprar</span>{"".join(out)}</span>' if out else ""

def buy_box(cfg, name):
    b = buy_links(cfg, name, "buy")
    return f'<div class="buybox"><b>¿Quieres {e(name)}?</b>{b}<small>{e(AFF_NOTE)}</small></div>' if b else ""

def buy_games(cfg, s):
    """Cajas de compra de los juegos que aparecen en la noticia (hasta 2); vacío si no se detecta ninguno."""
    return "".join(buy_box(cfg, g) for g in (s.get("game_list") or [])[:2])

def eur(c, cur="EUR"):
    if c is None: return ""
    return (f"{c / 100:.2f}".replace(".", ",") + (" €" if cur == "EUR" else f" {cur}"))

STEAM_PAGES = {
    "ofertas-steam": ("ofertas", "Ofertas de Steam hoy: los juegos con más descuento", "Ofertas de Steam <span>hoy</span>",
                      "Juegos destacados con descuento en Steam, ordenados de mayor a menor rebaja. Precios en euros de Steam España."),
    "mas-vendidos-steam": ("vendidos", "Los juegos más vendidos de Steam ahora mismo", "Más vendidos en <span>Steam</span>",
                           "Ranking actual de los juegos más vendidos en Steam, con su precio en euros."),
    "proximos-lanzamientos-steam": ("proximos", "Próximos lanzamientos en Steam: fechas y precios", "Próximos <span>lanzamientos</span>",
                                    "Juegos que se acercan a Steam, con su fecha de lanzamiento anunciada."),
}

def steam_intro(key, items):
    if key == "ofertas":
        top = max(items, key=lambda x: x["pct"])
        return (f"Steam destaca hoy {len(items)} juegos con descuento. La mayor rebaja es la de {top['name']}, con un {top['pct']} % de descuento"
                + (f" (queda en {eur(top['final'], top['cur'])})" if top["final"] is not None else "") + ".")
    if key == "vendidos":
        return f"El primer puesto de los más vendidos de Steam es para {items[0]['name']}, seguido de {items[1]['name']}." if len(items) > 1 else ""
    d = [x for x in items if x.get("date")]
    return f"El próximo en llegar a la lista de Steam es {d[0]['name']} ({d[0]['date']})." if d else ""

def steam_page(cfg, base, css_v, foot_html, slug, data):
    key, title, h1, lead = STEAM_PAGES[slug]
    items = list((data or {}).get(key) or [])
    if key == "ofertas":
        items = [x for x in items if x["pct"] > 0]; items.sort(key=lambda x: -x["pct"])
    ok = len(items) >= 3
    url = f"{base}/{slug}/"
    rows = []
    for i, x in enumerate(items, 1):
        link = f'https://store.steampowered.com/app/{x["id"]}/'
        if key == "ofertas":
            price = f'<span class="pct">-{x["pct"]}%</span><s>{eur(x["orig"], x["cur"])}</s><b>{eur(x["final"], x["cur"])}</b>'
        elif key == "vendidos":
            price = (f'<span class="pct">-{x["pct"]}%</span><s>{eur(x["orig"], x["cur"])}</s><b>{eur(x["final"], x["cur"])}</b>' if x["pct"] else f'<b>{eur(x["final"], x["cur"]) or "—"}</b>')
        else:
            price = f'<b>{e(x.get("date") or "Próximamente")}</b>'
        rows.append(f'<li><span class="n">{i}</span><a class="gname" href="{link}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a><span class="pr">{price}</span>{buy_links(cfg, x["name"])}</li>')
    upd = fecha((data or {}).get("t") or time.time())
    ld = seo.ld({"@context": "https://schema.org", "@type": "ItemList", "name": title, "url": url, "numberOfItems": len(items),
                 "itemListElement": [{"@type": "ListItem", "position": i, "name": x["name"], "url": f'https://store.steampowered.com/app/{x["id"]}/'} for i, x in enumerate(items, 1)]}) if ok else ""
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">Steam · actualizado {e(upd)}</span><h1>{h1}</h1>'
            f'<p class="dlead">{e(lead)}</p></div></section><div class="wrap">'
            + (f'<p class="sintro">{e(steam_intro(key, items))}</p><ol class="slist">{"".join(rows)}</ol>' if ok
               else '<p class="note">Los datos de Steam no están disponibles ahora mismo. Vuelve en unas horas.</p>')
            + '<p class="note dmeth">Datos públicos de Steam, actualizados automáticamente cada pocas horas. Los precios y descuentos pueden cambiar o variar según el país; '
              'confirma siempre el precio final en la tienda. ' + (AFF_NOTE + ' Como afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplan los requisitos aplicables. ' if cfg.get("affiliates") else 'No somos afiliados de ninguna tienda. ') +
              'Steam y los nombres de los juegos son marcas de sus titulares.</p>'
            + '<nav class="stnav" aria-label="Más de Steam">' + "".join(f'<a href="/{k}/"{" aria-current=\"page\"" if k == slug else ""}>{e(v[1].split(":")[0])}</a>' for k, v in STEAM_PAGES.items()) + '</nav></div></main>')
    return ok, (head(cfg, title_tag(title, cfg["site_name"]), lead, url, extra=ld, css_v=css_v,
                     robots=(ROBOTS_OK if ok else "noindex,follow")) + body + foot_html)

# ---- APIs gratuitas: juegos gratis (Epic + GamerPower), free to play, Twitch y jugadores en Steam
FREE_PAGES = {
    "juegos-gratis": ("Juegos gratis esta semana: Epic Games Store y regalos de otras tiendas", "Juegos <span>gratis</span> esta semana",
                      "Los juegos que puedes reclamar gratis ahora mismo en la Epic Games Store, los que llegan la semana próxima y otros regalos de Steam, GOG y más.", "Juegos gratis"),
    "juegos-free-to-play": ("Mejores juegos free to play: los más populares ahora", "Los mejores juegos <span>free to play</span>",
                            "Los juegos gratuitos más populares, con su género y plataforma. Gratis para jugar, sin pagar por descargarlos.", "Free to play"),
    "twitch-mas-vistos": ("Lo más visto en Twitch ahora: juegos y streamers en español", "Lo más visto en <span>Twitch</span>",
                          "Los juegos con más espectadores en este momento y los directos en español con más audiencia.", "Lo más visto en Twitch"),
    "mejor-valorados-critica": ("Juegos mejor valorados por la crítica: ranking de OpenCritic", "Mejor valorados por la <span>crítica</span>",
                                "Los juegos populares y recién lanzados con mejor nota media de la crítica especializada, según OpenCritic.", "Mejor valorados"),
    "mejor-valorados-mes": ("Mejores juegos del mes según la crítica: lanzamientos recientes mejor valorados", "Mejor valorados <span>del mes</span>",
                            "Los juegos lanzados recientemente con mejor nota media de la crítica especializada, según OpenCritic.", "Mejores del mes"),
    "minimos-historicos": ("Juegos en su precio más bajo de la historia: ofertas ahora mismo", "Juegos en su <span>mínimo histórico</span>",
                           "Juegos de PC que ahora mismo están a su precio más bajo de siempre, con el descuento y la tienda donde se encuentran.", "Mínimos históricos"),
    "jugadores-steam-ahora": ("Jugadores en Steam ahora mismo: los juegos más jugados", "Jugadores en <span>Steam</span> ahora",
                              "Cuánta gente está jugando ahora mismo a los juegos destacados de Steam, ordenados de más a menos jugadores.", "Jugadores en Steam"),
}

def miles(n):
    return f"{int(n):,}".replace(",", ".")

def fecha_iso(v, hora=False):
    """'2026-12-08T16:00:00.000Z' o '2026-12-10 23:59:00' → '8 de diciembre' (hora de Madrid)."""
    from datetime import datetime, timezone
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00").replace(" ", "T"))
        if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
        try:
            from zoneinfo import ZoneInfo
            d = d.astimezone(ZoneInfo("Europe/Madrid"))
        except Exception:
            pass
        return f"{d.day} de {MESES[d.month - 1]}" + (f", {d:%H:%M}" if hora else "")
    except Exception:
        return ""

def free_data(cfg):
    import freeapis
    d = freeapis.load(cfg)
    return {k: (d.get(k) or {}).get("v") for k in ("epic", "gamerpower", "ftg", "twitch", "players")}, {k: (d.get(k) or {}).get("t") for k in d}

def prime_games():
    """Juegos de Prime Gaming vigentes (lista manual en prime.json; los caducados se ocultan)."""
    from datetime import date
    try:
        d = json.load(open("prime.json", encoding="utf-8"))
    except (OSError, ValueError):
        return [], ""
    hoy = date.today().isoformat()
    g = sorted((x for x in d.get("games", []) if x.get("name") and str(x.get("end", "")) >= hoy), key=lambda x: x["end"])
    return g, d.get("claim_url") or ""

def _oc_best(cfg, only=None):
    try:
        import opencritic
        return opencritic.best(cfg, only=only)
    except Exception:
        return [], 0

def _deals(cfg):
    try:
        import itad
        d = itad.load(cfg)
        return d.get("v") or [], d.get("t", 0)
    except Exception:
        return [], 0

def eur_es(x):
    return f"{x:.2f}".replace(".", ",") + " €"

def oc_url(x):
    return f'https://opencritic.com/game/{x["id"]}/{seo.slugify(x["name"])}'

TIERS_ES = {"mighty": "Imprescindible", "strong": "Muy bueno", "fair": "Aceptable", "weak": "Flojo"}

def tier_es(t):
    """Nivel de OpenCritic en español, con el original al pasar el ratón."""
    es = TIERS_ES.get(str(t).strip().lower())
    return f'<span title="Nivel OpenCritic: {e(t)}">{es}</span>' if es else e(t)

def oc_html(entry):
    """Cuadro con la nota de la crítica (OpenCritic) para una ficha."""
    if not entry: return ""
    bits = [tier_es(entry["tier"])] if entry.get("tier") else []
    if entry.get("rec") is not None: bits.append(f'{entry["rec"]} % lo recomienda')
    if entry.get("n"): bits.append(f'{entry["n"]} análisis')
    return (f'<div class="ocbox"><span class="ocs" aria-label="Nota media de la crítica">{entry["score"]}</span><div><b>Nota de la crítica</b>'
            f'<small>{" · ".join(bits)}</small><a href="{e(oc_url(entry))}" target="_blank" rel="nofollow noopener noreferrer">Ver análisis en OpenCritic →</a></div></div>')

def free_avail(cfg):
    v, _ = free_data(cfg)
    ep = v["epic"] or {}
    return {"juegos-gratis": bool(ep.get("now")) or len(v["gamerpower"] or []) >= 3 or bool(prime_games()[0]),
            "juegos-free-to-play": len(v["ftg"] or []) >= 5,
            "twitch-mas-vistos": len((v["twitch"] or {}).get("games", [])) >= 5,
            "mejor-valorados-critica": len(_oc_best(cfg)[0]) >= 5,
            "mejor-valorados-mes": len(_oc_best(cfg, "recent")[0]) >= 5,
            "minimos-historicos": len(_deals(cfg)[0]) >= 5,
            "jugadores-steam-ahora": len(v["players"] or []) >= 5}

def free_page(cfg, base, css_v, foot_html, slug, avail):
    title, h1, lead, label = FREE_PAGES[slug]
    v, ts = free_data(cfg); url = f"{base}/{slug}/"; ok = avail[slug]
    aff = (AFF_NOTE + " " if cfg.get("affiliates") else "")
    def li(n, name_html, right, extra=""):
        return f'<li><span class="n">{n}</span>{name_html}<span class="pr">{right}</span>{extra}</li>'
    intro, body, note, stamp, names = "", "", "", ts.get("epic"), []
    if slug == "juegos-gratis":
        ep = v["epic"] or {}; gp = v["gamerpower"] or []; stamp = max(ts.get("epic") or 0, ts.get("gamerpower") or 0) or None
        def erow(x, nxt=False):
            when = (f'del {fecha_iso(x["start"])} al {fecha_iso(x["end"])}' if nxt else f'hasta el {fecha_iso(x["end"], True)}')
            return li("★", f'<a class="gname" href="{e(x["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>',
                      (f'<s>{e(x["price"])}</s>' if x.get("price") and x["price"] != "0" else "") + f'<b>{e(when)}</b>')
        if ep.get("now"):
            names = [x["name"] for x in ep["now"]]
            intro = f'Esta semana la Epic Games Store regala {", ".join(names[:-1]) + " y " + names[-1] if len(names) > 1 else names[0]}. Reclámalos antes de que acabe la promoción: se quedan para siempre en tu biblioteca.'
            body += f'<h2 class="efe-m">Gratis ahora en Epic Games Store</h2><ul class="slist nonum">{"".join(erow(x) for x in ep["now"])}</ul>'
        if ep.get("next"):
            body += f'<h2 class="efe-m">Próximamente gratis en Epic</h2><ul class="slist nonum">{"".join(erow(x, True) for x in ep["next"])}</ul>'
        pg, claim = prime_games()
        if pg:
            rows = "".join(li("🎮", (f'<a class="gname" href="{e(claim)}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>' if claim else f'<span class="gname">{e(x["name"])}</span>'),
                              (f'<small>se canjea en {e(x["store"])}</small>' if x.get("store") else "") + f'<b>hasta el {e(fecha_iso(x["end"]))}</b>') for x in pg)
            body += f'<h2 class="efe-m">Gratis con Amazon Prime (Prime Gaming)</h2><p class="note">Necesitas una suscripción activa a Amazon Prime. Una vez reclamados, los juegos son tuyos para siempre.</p><ul class="slist nonum">{rows}</ul>'
            names += [x["name"] for x in pg]
        if gp:
            rows = "".join(li("🎁", f'<a class="gname" href="{e(x["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>',
                              (f'<s>{e(x["worth"])}</s>' if x["worth"] else "") + f'<b>{e(x["platforms"])}</b>' + (f'<small>hasta el {e(fecha_iso(x["end"]))}</small>' if x["end"] and fecha_iso(x["end"]) else "")) for x in gp[:20])
            body += f'<h2 class="efe-m">Más regalos de juegos</h2><ul class="slist nonum">{rows}</ul>'
        note = ('Datos públicos de la Epic Games Store y de <a href="https://www.gamerpower.com/" target="_blank" rel="nofollow noopener">GamerPower</a>. '
                'Las promociones pueden terminar antes o variar por país; confirma siempre en la tienda. Los precios tachados son los habituales del juego. La lista de Prime Gaming se actualiza manualmente cada mes.')
    elif slug == "juegos-free-to-play":
        g = v["ftg"] or []; stamp = ts.get("ftg")
        intro = f'El juego free to play más popular ahora mismo es {g[0]["name"]}, seguido de {g[1]["name"]}.' if len(g) > 1 else ""
        body = '<ol class="slist">' + "".join(li(i, f'<a class="gname" href="{e(x["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>',
                                              f'<b>{e(x["genre"])}</b> <small>{e(x["platform"])}</small>') for i, x in enumerate(g, 1)) + "</ol>"
        note = 'Datos de <a href="https://www.freetogame.com/" target="_blank" rel="nofollow noopener">FreeToGame.com</a>. Los juegos gratuitos pueden incluir compras dentro del juego.'
        names = [x["name"] for x in g]
    elif slug == "twitch-mas-vistos":
        tw = v["twitch"] or {}; stamp = ts.get("twitch"); gm = tw.get("games", []); es = tw.get("es", [])
        intro = (f'Ahora mismo {gm[0]["name"]} es el juego con más espectadores en Twitch ({miles(gm[0]["viewers"])} entre los directos más vistos).' if gm else "")
        body = '<h2 class="efe-m">Juegos con más espectadores</h2><ol class="slist">' + "".join(
            li(i, f'<span class="gname">{e(x["name"])}</span>', f'<b>{miles(x["viewers"])}</b> <small>espectadores</small>') for i, x in enumerate(gm, 1)) + "</ol>"
        if es:
            body += '<h2 class="efe-m">Directos en español con más audiencia</h2><ol class="slist">' + "".join(
                li(i, f'<a class="gname" href="https://www.twitch.tv/{e(x["login"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a> <small>{e(x["game"])}</small>',
                   f'<b>{miles(x["viewers"])}</b> <small>espectadores</small>') for i, x in enumerate(es, 1)) + "</ol>"
        note = 'Datos de la API pública de Twitch, calculados sobre los directos más vistos del momento y actualizados cada pocos minutos. Twitch es una marca de Twitch Interactive, Inc.'
        names = [x["name"] for x in gm]
    elif slug in ("mejor-valorados-critica", "mejor-valorados-mes"):
        mes = slug == "mejor-valorados-mes"
        top, stamp = _oc_best(cfg, "recent" if mes else None)
        intro = (f'El juego recién lanzado mejor valorado por la crítica es {top[0]["name"]}, con una nota media de {top[0]["score"]} sobre 100.' if mes else
                 f'El juego mejor valorado ahora mismo por la crítica es {top[0]["name"]}, con una nota media de {top[0]["score"]} sobre 100.') if top else ""
        body = '<ol class="slist">' + "".join(li(i, f'<a class="gname" href="{e(oc_url(x))}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>',
                                              f'<b>{x["score"]}</b> <small>{tier_es(x["tier"])}' + (f' · {x["rec"]} % lo recomienda' if x.get("rec") is not None else "") + '</small>',
                                              buy_links(cfg, x["name"])) for i, x in enumerate(top, 1)) + "</ol>"
        note = ('Notas medias de la crítica especializada según <a href="https://opencritic.com/" target="_blank" rel="nofollow noopener">OpenCritic</a>, sobre los juegos ' + ('recién lanzados' if mes else 'populares y recién lanzados') + '. '
                'La nota va de 0 a 100. ' + aff + 'OpenCritic y los nombres de los juegos son marcas de sus titulares.')
        names = [x["name"] for x in top]
    elif slug == "minimos-historicos":
        dl, stamp = _deals(cfg)
        dl = dl[:30]
        intro = f'La mayor rebaja que está en su mínimo histórico es {dl[0]["title"]}, con un {dl[0]["cut"]} % de descuento ({eur_es(dl[0]["price"])}).' if dl else ""
        def drow(i, x):
            info = f'<a class="btn ghost sm" href="https://isthereanydeal.com/game/{e(x["slug"])}/info/" target="_blank" rel="nofollow noopener noreferrer">Comparar tiendas</a>' if x["slug"] else ""
            return (f'<li class="deal"><span class="n">{i}</span><div class="dm"><span class="dt">{e(x["title"])}</span>'
                    + (f'<span class="dshop">{e(x["shop"])}</span>' if x["shop"] else "")
                    + f'</div><div class="dp"><span class="pct">−{x["cut"]} %</span><b>{eur_es(x["price"])}</b><s>{eur_es(x["regular"])}</s></div>'
                    f'<div class="dact">{info}{buy_links(cfg, x["title"])}</div></li>')
        body = '<ol class="slist deals">' + "".join(drow(i, x) for i, x in enumerate(dl, 1)) + "</ol>"
        note = ('Precios en euros según <a href="https://isthereanydeal.com/" target="_blank" rel="nofollow noopener">IsThereAnyDeal</a>, que compara tiendas de PC. «Mínimo histórico» significa que el precio actual no ha sido más bajo en esa tienda desde que hay registro. '
                'Las ofertas cambian y pueden terminar sin aviso: confirma el precio en la tienda. ' + aff + 'Las marcas pertenecen a sus titulares.')
        names = [x["title"] for x in dl]
    else:
        pl = v["players"] or []; stamp = ts.get("players")
        intro = f'{pl[0]["name"]} lidera ahora mismo los juegos destacados de Steam, con {miles(pl[0]["players"])} jugadores conectados.' if pl else ""
        body = '<ol class="slist">' + "".join(li(i, f'<a class="gname" href="https://store.steampowered.com/app/{x["id"]}/" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>',
                                              f'<b>{miles(x["players"])}</b> <small>jugadores</small>', buy_links(cfg, x["name"])) for i, x in enumerate(pl, 1)) + "</ol>"
        note = 'Jugadores conectados según la API pública de Steam, sobre los juegos más vendidos y en oferta del momento (no es el ranking de todo Steam). ' + aff + 'Steam es marca de Valve Corporation.'
        names = [x["name"] for x in pl]
    nav = '<nav class="stnav" aria-label="Más secciones">' + "".join(f'<a href="/{k}/"{" aria-current=\"page\"" if k == slug else ""}>{e(FREE_PAGES[k][3])}</a>' for k in FREE_PAGES if avail[k]) + '</nav>'
    ld = seo.ld({"@context": "https://schema.org", "@type": "ItemList", "name": title, "url": url, "numberOfItems": len(names),
                 "itemListElement": [{"@type": "ListItem", "position": i, "name": n} for i, n in enumerate(names[:20], 1)]}) if ok and names else ""
    upd = fecha(stamp or time.time())
    page = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">{e(label)} · actualizado {e(upd)}</span><h1>{h1}</h1><p class="dlead">{e(lead)}</p></div></section>'
            f'<div class="wrap">' + (f'<p class="sintro">{e(intro)}</p>{body}' if ok else '<p class="note">Los datos no están disponibles ahora mismo. Vuelve en unas horas.</p>')
            + f'<p class="note dmeth">{note}</p>{nav}</div></main>')
    return ok, head(cfg, title_tag(title, cfg["site_name"]), lead, url, extra=ld, css_v=css_v, robots=(ROBOTS_OK if ok else "noindex,follow")) + page + foot_html


MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()

def efe_share(x, page_url):
    """Botones de compartir de una efeméride: enlaces directos (sin scripts de terceros) + compartir nativo y copiar enlace (site.js)."""
    from urllib.parse import quote
    eid = f'e-{x["y"]}-{x["m"]:02d}-{x["d"]:02d}-{seo.slugify(x["t"])[:24]}'
    url = f"{page_url}#{eid}"
    txt = f'El {x["d"]} de {MESES[x["m"] - 1]} de {x["y"]}: {x["t"]}'
    q, u = quote(txt), quote(url)
    links = (f'<a href="https://wa.me/?text={q}%20{u}" target="_blank" rel="nofollow noopener noreferrer">WhatsApp</a>'
             f'<a href="https://twitter.com/intent/tweet?text={q}&amp;url={u}" target="_blank" rel="nofollow noopener noreferrer">X</a>'
             f'<a href="https://www.threads.net/intent/post?text={q}%0A%0A{u}" target="_blank" rel="nofollow noopener noreferrer">Threads</a>'
             f'<a href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="nofollow noopener noreferrer">Facebook</a>'
             f'<a href="https://t.me/share/url?url={u}&amp;text={q}" target="_blank" rel="nofollow noopener noreferrer">Telegram</a>'
             f'<button type="button" class="sh-native" data-text="{e(txt)}" data-url="{e(url)}" hidden>Compartir…</button>'
             f'<button type="button" class="sh-copy" data-text="{e(txt)}" data-url="{e(url)}">Copiar texto y enlace</button>')
    return eid, f'<span class="share" role="group" aria-label="Compartir esta efeméride">{links}</span>'

def efemerides_page(cfg, base, css_v, foot_html):
    """Efemérides sin IA: lista curada en efemerides.json; la página se regenera con cada publicación (el «hoy» sigue a la fecha de Madrid)."""
    try:
        ev = json.load(open("efemerides.json", encoding="utf-8"))
    except (OSError, ValueError):
        return None
    from datetime import datetime
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Europe/Madrid"))
    except Exception:
        now = datetime.now()
    today = [x for x in ev if x["d"] == now.day and x["m"] == now.month]
    if today:
        hoy = "".join(f'<li id="{efe_share(x, base + "/hoy-en-la-historia/")[0]}"><b>Hace {now.year - x["y"]} años</b> <span>({x["y"]})</span> {e(x["t"])}{efe_share(x, base + "/hoy-en-la-historia/")[1]}</li>' for x in sorted(today, key=lambda x: x["y"]))
        hoy = f'<h2 class="sec-title">Hoy, {now.day} de {MESES[now.month - 1]}</h2><ul class="efe today">{hoy}</ul>'
    else:
        nxt = sorted(ev, key=lambda x: ((x["m"], x["d"]) < (now.month, now.day), x["m"], x["d"]))[:4]
        hoy = ('<h2 class="sec-title">Próximas efemérides</h2><ul class="efe today">' + "".join(
            f'<li id="{efe_share(x, base + "/hoy-en-la-historia/")[0]}-n"><b>{x["d"]} de {MESES[x["m"] - 1]}</b> <span>({x["y"]})</span> {e(x["t"])}{efe_share(x, base + "/hoy-en-la-historia/")[1]}</li>' for x in nxt) + '</ul>')
    cal = ""
    for m in range(1, 13):
        rows = sorted((x for x in ev if x["m"] == m), key=lambda x: (x["d"], x["y"]))
        if rows:
            cal += (f'<h3 class="efe-m">{MESES[m - 1].capitalize()}</h3><ul class="efe">' + "".join(
                f'<li id="{efe_share(x, base + "/hoy-en-la-historia/")[0]}"><b>{x["d"]}</b> <span>({x["y"]})</span> {e(x["t"])}{efe_share(x, base + "/hoy-en-la-historia/")[1]}</li>' for x in rows) + '</ul>')
    url = f"{base}/hoy-en-la-historia/"
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">Efemérides</span>'
            f'<h1>Hoy en la <span>historia</span></h1><p class="dlead">Lanzamientos y consolas que marcaron los videojuegos, día a día.</p></div></section>'
            f'<div class="wrap">{hoy}<h2 class="sec-title" style="margin-top:2.4rem">Calendario completo</h2>{cal}'
            f'<p class="note dmeth">Fechas de la primera salida comercial, normalmente en Japón o Norteamérica según el caso; pueden variar en España. '
            f'Las marcas pertenecen a sus titulares.</p></div></main>')
    return head(cfg, title_tag("Hoy en la historia de los videojuegos: efemérides", cfg["site_name"]),
                "Efemérides de los videojuegos: qué se lanzó cada día, de Super Mario Bros. a Elden Ring.", url, css_v=css_v) + body + foot_html

IGDB_NOTE = "Datos de IGDB.com. Las fechas pueden cambiar; confirma siempre en la fuente oficial."

def ics_btn(slug, ts):
    want = (f'<button type="button" class="btn ghost want" data-slug="{e(slug)}" aria-pressed="false" hidden>⭐ Lo quiero <b>0</b></button> '
            if slug and ts and ts >= time.time() - 86400 else "")
    return want + (f'<p class="icsrow"><a class="btn ghost" href="/juegos/{e(slug)}/lanzamiento.ics" download>📅 Añadir al calendario</a></p>'
            if slug and ts and ts >= time.time() - 86400 else "")

def want_counts(cfg):
    import sqlite3
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "interact.db")
    if not os.path.exists(path): return {}
    try:
        c = sqlite3.connect(path); r = dict(c.execute("SELECT slug,COUNT(*) FROM want GROUP BY slug").fetchall()); c.close(); return r
    except Exception:
        return {}

def esperados_page(cfg, base, css_v, foot_html, cal, slugs):
    """Ranking de lanzamientos próximos por votos «Lo quiero» de los lectores."""
    w = want_counts(cfg)
    items = sorted(((w[seo.slugify(g["name"])], g) for g in cal_items(cal) if w.get(seo.slugify(g["name"]))), key=lambda x: (-x[0], x[1]["ts"]))[:15]
    ok = len(items) >= 5; url = f"{base}/mas-esperados/"
    rows = "".join(f'<li><span class="rk">{i}</span><span class="cn"><a href="/juegos/{seo.slugify(g["name"])}/">{e(g["name"])}</a><small>{e(fecha_larga(g["ts"])[0])}</small></span><b>{n} <small>votos</small></b></li>'
                   for i, (n, g) in enumerate(items, 1))
    lead = "Los próximos lanzamientos que más esperan los lectores, ordenados por votos. Vota en la ficha de cada juego."
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">Votación de los lectores</span><h1>Los juegos más <span>esperados</span></h1><p class="dlead">{e(lead)}</p></div></section>'
            f'<div class="wrap">' + (f'<ol class="slist">{rows}</ol>' if ok else '<p class="note">Todavía hay pocos votos. Entra en la ficha de un juego que aún no ha salido y pulsa «Lo quiero».</p>')
            + '<nav class="stnav" aria-label="Más"><a href="/calendario-lanzamientos/">Calendario de lanzamientos</a><a href="/lanzamientos-esta-semana/">Esta semana</a></nav></div></main>')
    return ok, head(cfg, title_tag("Los juegos más esperados: ranking de los lectores", cfg["site_name"]), lead, url, css_v=css_v,
                    robots=(ROBOTS_OK if ok else "noindex,follow")) + body + foot_html

def ics_text(g, url, base):
    """Evento de día completo con la fecha de lanzamiento (.ics, RFC 5545)."""
    from datetime import datetime, timezone, timedelta
    d = datetime.fromtimestamp(g["ts"], timezone.utc).date()
    esc = lambda t: str(t).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Kookye Cat Games//ES", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
             f"UID:{seo.slugify(g['name'])}-{d:%Y%m%d}@{base.split('//')[-1]}", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
             f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}", f"SUMMARY:{esc('Lanzamiento: ' + g['name'])}",
             f"DESCRIPTION:{esc('Más información: ' + url)}", f"URL:{url}", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"

def write_ics(out, base, slug, g):
    if not g or not g.get("ts") or g["ts"] < time.time() - 86400 or not slug:
        return
    d = os.path.join(out, "juegos", slug)
    if os.path.isdir(d):
        with open(os.path.join(d, "lanzamiento.ics"), "w", encoding="utf-8", newline="") as f:
            f.write(ics_text(g, f"{base}/juegos/{slug}/", base))

def ficha_html(info, ics_slug=None):
    """Datos factuales de un juego (IGDB): fecha, plataformas, géneros y estudio."""
    if not info or info.get("miss"): return ""
    from datetime import datetime, timezone
    rows = []
    if info.get("ts"):
        d = datetime.fromtimestamp(info["ts"], timezone.utc)
        rows.append(("Lanzamiento", f"{d.day} de {MESES[d.month - 1]} de {d.year}"))
    if info.get("plats"): rows.append(("Plataformas", ", ".join(info["plats"][:8])))
    if info.get("genres"): rows.append(("Géneros", ", ".join(info["genres"][:4])))
    if info.get("dev"): rows.append(("Estudio", ", ".join(info["dev"])))
    if info.get("pub"): rows.append(("Editora", ", ".join(info["pub"])))
    if len(rows) < 2: return ""
    nm = info.get("name") or ""; faq = []
    if nm and info.get("ts"):
        days = int((info["ts"] - time.time()) // 86400) + 1
        when = f"{d.day} de {MESES[d.month - 1]} de {d.year}"
        if days > 1: ans = f"{nm} sale el {when}, dentro de {days} días."
        elif days == 1: ans = f"{nm} sale mañana, {when}."
        elif info["ts"] >= time.time() - 86400: ans = f"{nm} sale hoy, {when}."
        else: ans = f"{nm} salió el {when}."
        faq.append((f"¿Cuándo sale {nm}?" if info["ts"] >= time.time() - 86400 else f"¿Cuándo salió {nm}?", ans))
    if nm and info.get("plats"): faq.append((f"¿En qué plataformas está {nm}?", f"{nm} está disponible en {', '.join(info['plats'][:8])}."))
    if nm and info.get("dev"): faq.append((f"¿Quién desarrolla {nm}?", f"{nm} lo desarrolla {', '.join(info['dev'])}" + (f" y lo publica {', '.join(info['pub'])}." if info.get("pub") else ".")))
    if nm and info.get("genres"): faq.append((f"¿De qué género es {nm}?", f"{nm} es un juego de {', '.join(info['genres'][:3]).lower()}."))
    faq_html = ""
    if len(faq) >= 2:
        faq_html = ('<section class="faq"><h2>Preguntas frecuentes</h2>' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>"
                    + seo.ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}))
    return ('<dl class="ficha">' + "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in rows) + f'</dl><p class="note">{e(IGDB_NOTE)}</p>' + ics_btn(ics_slug, info.get("ts")) + faq_html)

def cal_items(cal):
    return sorted((g for g in cal if g.get("ts") and g["ts"] >= time.time() - 86400), key=lambda g: g["ts"])

def fecha_larga(ts):
    from datetime import datetime, timezone
    d = datetime.fromtimestamp(ts, timezone.utc)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}", d

def game_ld(g, url):
    from datetime import datetime, timezone
    o = {"@context": "https://schema.org", "@type": "VideoGame", "name": g["name"], "url": url,
         "datePublished": datetime.fromtimestamp(g["ts"], timezone.utc).strftime("%Y-%m-%d")}
    if g.get("plats"): o["gamePlatform"] = g["plats"][:8]
    if g.get("genres"): o["genre"] = g["genres"][:4]
    if g.get("dev"): o["author"] = [{"@type": "Organization", "name": n} for n in g["dev"]]
    if g.get("pub"): o["publisher"] = [{"@type": "Organization", "name": n} for n in g["pub"]]
    return o

def crumbs_ld(base, trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(trail, 1)]}

def oc_entry(cfg, name):
    global _OC
    try:
        if _OC is None:
            import opencritic
            _OC = opencritic.index(cfg)
        return _OC.get(_igdb_norm(name))
    except Exception:
        return None

_OC = None
def _igdb_norm(n):
    import opencritic
    return opencritic._norm(n)

def ficha_page(cfg, base, css_v, foot_html, g, cal):
    """Ficha de un juego del calendario sin noticias propias: datos factuales (IGDB) + juegos relacionados. Va con noindex (poco contenido propio)."""
    slug = seo.slugify(g["name"]); url = f"{base}/juegos/{slug}/"
    fl, d = fecha_larga(g["ts"])
    futuro = g["ts"] >= time.time()
    plats = ", ".join(g.get("plats", [])[:6]); gen = ", ".join(g.get("genres", [])[:3]); dev = ", ".join(g.get("dev", [])[:2])
    desc = (f'{g["name"]} {"se lanza" if futuro else "se lanzó"} el {fl}' + (f" en {plats}" if plats else "") + "." +
            (f" Género: {gen}." if gen else "") + (f" Estudio: {dev}." if dev else "") + " Ficha con fecha, plataformas y dónde comprarlo.")
    rel = [x for x in cal if x is not g and x["name"] != g["name"] and ((g.get("dev") and set(g["dev"]) & set(x.get("dev", []))) or (set(g.get("genres", [])[:1]) & set(x.get("genres", []))))][:6]
    rel_html = ("".join(f'<li><a href="/juegos/{seo.slugify(x["name"])}/">{e(x["name"])}</a> <span>{fecha_larga(x["ts"])[0]}</span></li>' for x in rel))
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">Ficha de juego</span><h1>{e(g["name"])}</h1>'
            f'<p class="dlead">{e("Lanzamiento: " + fl)}</p></div></section><div class="wrap">{ficha_html(g, slug)}{oc_html(oc_entry(cfg, g["name"]))}{buy_box(cfg, g["name"])}'
            + (f'<h2 class="efe-m">Juegos relacionados</h2><ul class="calist rel">{rel_html}</ul>' if rel else "")
            + '<p class="note dmeth"><a href="/calendario-lanzamientos/">← Volver al calendario de lanzamientos</a></p></div></main>')
    ld = seo.ld(game_ld(g, url)) + seo.ld(crumbs_ld(base, [("Inicio", base + "/"), ("Calendario de lanzamientos", base + "/calendario-lanzamientos/"), (g["name"], url)]))
    return head(cfg, title_tag(f'{g["name"]}: fecha de lanzamiento y plataformas', cfg["site_name"]), desc, url, extra=ld, css_v=css_v, robots="noindex,follow") + body + foot_html

def month_grid(items, slugs):
    """Calendario mensual: un bloque por mes con los juegos de cada día (todos en el HTML; site.js muestra un mes cada vez)."""
    import calendar
    from datetime import datetime, timezone
    by = {}
    for g in items:
        d = datetime.fromtimestamp(g["ts"], timezone.utc)
        by.setdefault((d.year, d.month), {}).setdefault(d.day, []).append(g)
    now = datetime.now(timezone.utc); out = []
    cur = (now.year, now.month) if (now.year, now.month) in by else sorted(by)[0]
    months = sorted(by)
    for (y, m) in months:
        cells = ""
        for wi, wd in enumerate(("L", "M", "X", "J", "V", "S", "D")): cells += f'<div class="cal-wd{" we" if wi > 4 else ""}" aria-hidden="true">{wd}</div>'
        first_wd, ndays = calendar.monthrange(y, m)
        cells += "".join('<div class="cal-day empty" aria-hidden="true"></div>' for _ in range(first_wd))
        for day in range(1, ndays + 1):
            gs = by[(y, m)].get(day, [])
            def lk(g):
                sl = seo.slugify(g["name"])
                n = f'<a href="/juegos/{sl}/">{e(g["name"])}</a>' if sl in slugs else e(g["name"])
                pl = ", ".join(g.get("plats", [])[:3])
                return n + (f"<small>{e(pl)}</small>" if pl else "")
            inner = "".join(f"<li>{lk(g)}</li>" for g in gs[:2])
            more = (f'<details><summary>+{len(gs) - 2} más</summary><ul>' + "".join(f"<li>{lk(g)}</li>" for g in gs[2:]) + "</ul></details>") if len(gs) > 2 else ""
            wk = (first_wd + day - 1) % 7
            cls = (" has" if gs else " none") + (" we" if wk > 4 else "") + (" today" if (y, m, day) == (now.year, now.month, now.day) else "") + (" past" if (y, m, day) < (now.year, now.month, now.day) else "")
            cells += (f'<div class="cal-day{cls}"><span class="dn">{day} <i>{MESES[m - 1][:3]}</i></span>'
                      + (f"<ul>{inner}</ul>{more}" if gs else "") + "</div>")
        out.append(f'<section class="cal-month{" on" if (y, m) == cur else ""}" data-m="{y}-{m:02d}" data-n="{sum(len(v) for v in by[(y, m)].values())}" aria-label="{MESES[m - 1].capitalize()} {y}">'
                   f'<h3>{MESES[m - 1].capitalize()} {y}</h3><div class="cal-grid">{cells}</div></section>')
    nav = ('<div class="cal-nav" id="calnav"><button type="button" data-d="-1" aria-label="Mes anterior">←</button>'
           '<b id="calname" aria-live="polite"></b><button type="button" data-d="1" aria-label="Mes siguiente">→</button></div>')
    return f'<div class="calwrap" id="calwrap">{nav}{"".join(out)}</div>'

def calendario_page(cfg, base, css_v, foot_html, cal, game_slugs):
    from datetime import datetime, timezone
    items = cal_items(cal)
    if len(items) < 5: return None
    url = f"{base}/calendario-lanzamientos/"
    blocks, cur = "", None
    for g in items:
        d = datetime.fromtimestamp(g["ts"], timezone.utc)
        key = (d.year, d.month)
        if key != cur:
            blocks += (("</ul>" if cur else "") + f'<h2 class="efe-m">{MESES[d.month - 1].capitalize()} {d.year}</h2><ul class="calist">'); cur = key
        nm = e(g["name"]); gsl = seo.slugify(g["name"])
        name_html = f'<a href="/juegos/{gsl}/">{nm}</a>' if gsl in game_slugs else nm
        meta = " · ".join(x for x in (", ".join(g.get("plats", [])[:5]), ", ".join(g.get("genres", [])[:2])) if x)
        blocks += (f'<li><span class="cd">{d.day} {MESES[d.month - 1][:3]}</span><span class="cn">{name_html}<small>{e(meta)}</small></span>'
                   f'{buy_links(cfg, g["name"])}</li>')
    blocks += "</ul>"
    first, last = fecha_larga(items[0]["ts"])[0], fecha_larga(items[-1]["ts"])[0]
    desc = (f"Calendario de lanzamientos de videojuegos: {len(items)} juegos entre el {first} y el {last}, con fecha, plataformas y géneros. "
            "Lista por meses y calendario mensual.")
    ld = (seo.ld({"@context": "https://schema.org", "@type": "ItemList", "name": "Calendario de lanzamientos de videojuegos", "url": url, "numberOfItems": len(items),
                  "itemListElement": [{"@type": "ListItem", "position": i, "item": game_ld(g, f"{base}/juegos/{seo.slugify(g['name'])}/")} for i, g in enumerate(items[:50], 1)]})
          + seo.ld(crumbs_ld(base, [("Inicio", base + "/"), ("Calendario de lanzamientos", url)])))
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">Actualizado {e(fecha_larga(time.time())[0])}</span>'
            f'<h1>Calendario de <span>lanzamientos</span></h1><p class="dlead">Los juegos más esperados que llegan en las próximas semanas, por fecha.</p></div></section>'
            f'<div class="wrap">{blocks}<h2 class="efe-m" style="margin-top:2.4rem">Calendario mensual</h2>{month_grid(items, game_slugs)}'
            f'<p class="note dmeth">{e(IGDB_NOTE)} {e(AFF_NOTE) if cfg.get("affiliates") else ""} Las marcas pertenecen a sus titulares.</p></div></main>')
    return head(cfg, title_tag("Calendario de lanzamientos de videojuegos: próximos juegos y fechas", cfg["site_name"]), desc, url, extra=ld, css_v=css_v) + body + foot_html

def cal_hist(cfg, cal):
    """Histórico del calendario de IGDB (data/cal_hist.json): conserva los lanzamientos de meses ya pasados para el archivo mensual."""
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "cal_hist.json")
    try:
        h = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        h = {}
    for g in cal:
        if g.get("ts") and g.get("name"):
            h[f'{seo.slugify(g["name"])}:{int(g["ts"]) // 86400}'] = g
    lim = time.time() - 400 * 86400
    h = {k: v for k, v in h.items() if v.get("ts", 0) >= lim}
    try:
        json.dump(h, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    except OSError:
        pass
    return sorted(h.values(), key=lambda g: (g["ts"], g["name"]))

def month_slug(y, m):
    return f"{MESES[m - 1]}-{y}"

def lanz_rows(cfg, items, slugs):
    from datetime import datetime, timezone
    out, cur = "", None
    for g in items:
        d = datetime.fromtimestamp(g["ts"], timezone.utc); key = (d.year, d.month)
        if key != cur:
            out += (("</ul>" if cur else "") + f'<h2 class="efe-m">{MESES[d.month - 1].capitalize()} {d.year}</h2><ul class="calist">'); cur = key
        gsl = seo.slugify(g["name"]); nm = e(g["name"])
        name_html = f'<a href="/juegos/{gsl}/">{nm}</a>' if gsl in slugs else nm
        meta = " · ".join(x for x in (", ".join(g.get("plats", [])[:5]), ", ".join(g.get("genres", [])[:2])) if x)
        out += f'<li><span class="cd">{d.day} {MESES[d.month - 1][:3]}</span><span class="cn">{name_html}<small>{e(meta)}</small></span>{buy_links(cfg, g["name"])}</li>'
    return out + ("</ul>" if cur else "")

def lanz_page(cfg, base, css_v, foot_html, path, title, h1, lead, eyebrow, items, slugs, nav_links, min_index=3, desc=None):
    url = f"{base}/{path}/"; ok = len(items) >= min_index
    ld = (seo.ld({"@context": "https://schema.org", "@type": "ItemList", "name": title, "url": url, "numberOfItems": len(items),
                  "itemListElement": [{"@type": "ListItem", "position": i, "item": game_ld(g, f"{base}/juegos/{seo.slugify(g['name'])}/")} for i, g in enumerate(items[:50], 1)]})
          + seo.ld(crumbs_ld(base, [("Inicio", base + "/"), ("Calendario de lanzamientos", base + "/calendario-lanzamientos/"), (h1, url)]))) if ok else ""
    nav = '<nav class="stnav" aria-label="Más lanzamientos">' + "".join(f'<a href="{e(h)}">{e(t)}</a>' for t, h in nav_links) + '</nav>'
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">{e(eyebrow)}</span><h1>{h1}</h1><p class="dlead">{e(lead)}</p></div></section>'
            f'<div class="wrap">' + (lanz_rows(cfg, items, slugs) if items else '<p class="note">Todavía no hay lanzamientos confirmados en este periodo.</p>')
            + f'<p class="note dmeth">{e(IGDB_NOTE)} {e(AFF_NOTE) if cfg.get("affiliates") else ""} Las marcas pertenecen a sus titulares.</p>{nav}</div></main>')
    return ok, head(cfg, title_tag(title, cfg["site_name"]), desc or lead, url, extra=ld, css_v=css_v, robots=(ROBOTS_OK if ok else "noindex,follow")) + body + foot_html

def lanz_pages(cfg, base, css_v, foot_html, out, hist, slugs):
    """«Esta semana» + una página por mes con lanzamientos (archivo). Devuelve las rutas indexables."""
    from datetime import datetime, timezone
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Europe/Madrid"))
    except Exception:
        now = datetime.now(timezone.utc)
    t0 = datetime(now.year, now.month, now.day, tzinfo=timezone.utc).timestamp()
    by_m = {}
    for g in hist:
        d = datetime.fromtimestamp(g["ts"], timezone.utc); by_m.setdefault((d.year, d.month), []).append(g)
    months = sorted(m for m, v in by_m.items() if len(v) >= 3)
    cal_link = ("Calendario completo", "/calendario-lanzamientos/")
    paths = []
    wk = [g for g in hist if t0 <= g["ts"] < t0 + 7 * 86400]
    d1, d2 = fecha_larga(t0)[1], fecha_larga(t0 + 6 * 86400)[1]
    rango = f"{d1.day} de {MESES[d1.month - 1]} al {d2.day} de {MESES[d2.month - 1]} de {d2.year}"
    nm = ", ".join(g["name"] for g in wk[:3])
    ok, html_ = lanz_page(cfg, base, css_v, foot_html, "lanzamientos-esta-semana", f"Juegos que salen esta semana: lanzamientos del {rango}",
                          "Juegos que salen <span>esta semana</span>", f"Los lanzamientos de videojuegos del {rango}, con fecha y plataformas.", f"Semana del {rango}", wk, slugs,
                          [cal_link, ("Más esperados por los lectores", "/mas-esperados/")] + [(f"{MESES[m - 1].capitalize()} {y}", f"/lanzamientos/{month_slug(y, m)}/") for (y, m) in months[-3:]],
                          desc=(f"{len(wk)} juegos salen del {rango}: {nm}" + (" y más." if len(wk) > 3 else ".") + " Fechas y plataformas.") if wk else None)
    write(out, "lanzamientos-esta-semana", html_)
    if ok: paths.append("lanzamientos-esta-semana")
    for (y, m) in months:
        items = by_m[(y, m)]; mes = f"{MESES[m - 1]} de {y}"; i = months.index((y, m))
        nav = [cal_link, ("Esta semana", "/lanzamientos-esta-semana/")] + ([(f"← {MESES[months[i-1][1]-1].capitalize()} {months[i-1][0]}", f"/lanzamientos/{month_slug(*months[i-1])}/")] if i else []) \
              + ([(f"{MESES[months[i+1][1]-1].capitalize()} {months[i+1][0]} →", f"/lanzamientos/{month_slug(*months[i+1])}/")] if i + 1 < len(months) else [])
        ok, html_ = lanz_page(cfg, base, css_v, foot_html, f"lanzamientos/{month_slug(y, m)}", f"Lanzamientos de videojuegos en {mes}: fechas y plataformas",
                              f"Lanzamientos de <span>{MESES[m - 1]}</span> de {y}", f"Todos los juegos que salen en {mes}, con su fecha, plataformas y dónde comprarlos.", f"{len(items)} lanzamientos", items, slugs, nav,
                              desc=f"{len(items)} lanzamientos de videojuegos en {mes}, entre ellos {', '.join(g['name'] for g in items[:3])}. Fecha y plataformas de cada uno.")
        write(out, f"lanzamientos/{month_slug(y, m)}", html_)
        if ok: paths.append(f"lanzamientos/{month_slug(y, m)}")
    return paths

def weekly_page(cfg, base, css_v, foot_html, stories):
    """Resumen semanal sin IA: las noticias más votadas de los últimos 7 días y, si faltan, las más recientes."""
    by = {x["slug"]: x for x in stories}
    pick = [by[sl] for sl, n in top_voted(cfg, 7, 10) if sl in by][:10]
    seen = {x["slug"] for x in pick}; lim = time.time() - 7 * 86400
    pick += [x for x in stories if x["published_at"] >= lim and x["slug"] not in seen][:10 - len(pick)]
    ok = len(pick) >= 5; url = f"{base}/resumen-semanal/"
    t1 = fecha_larga(time.time() - 6 * 86400)[0]; t2 = fecha_larga(time.time())[0]
    grid = "".join(card(x, i, x["pics"], eager=(i < 2)) for i, x in enumerate(pick))
    wk_link = '<a href="/lanzamientos-esta-semana/">Lanzamientos de la semana</a>' if MENU_CAL else ""
    lead = f"Las noticias de videojuegos más destacadas de los últimos siete días, empezando por las que más han votado los lectores."
    ld = seo.ld(crumbs_ld(base, [("Inicio", base + "/"), ("Resumen semanal", url)])) if ok else ""
    body = (f'<main id="main" class="steampage"><section class="dhero"><div class="wrap"><span class="eyebrow">Del {e(t1)} al {e(t2)}</span><h1>Resumen <span>semanal</span></h1>'
            f'<p class="dlead">{e(lead)}</p></div></section><div class="wrap"><div class="grid" style="margin-top:1.6rem">{grid}</div>'
            f'<nav class="stnav" aria-label="Más">{wk_link}<a href="/hoy-en-la-historia/">Hoy en la historia</a></nav></div></main>')
    return ok, head(cfg, title_tag("Resumen semanal de videojuegos: lo más importante de la semana", cfg["site_name"]), lead, url, extra=ld, css_v=css_v,
                    robots=(ROBOTS_OK if ok else "noindex,follow")) + body + foot_html

def dev_stories(d, stories):
    names = [d["name"]] + list(d.get("known") or [])
    pats = [re.compile(r"(?<![\w])" + re.escape(n) + r"(?![\w])", re.I) for n in names]
    return [s for s in stories if any(p.search(s["title"] + " " + s["dek"]) for p in pats)]

def studio_extra(cfg, d, found, cal):
    """Resumen del estudio: próximos lanzamientos (IGDB) y nota media de la crítica de sus juegos con noticias (OpenCritic)."""
    from datetime import datetime, timezone
    names = [d["name"].lower()] + [k.lower() for k in d.get("known") or []]
    up = [g for g in cal if g.get("ts") and g["ts"] >= time.time() - 86400 and any(x.lower() in names for x in g.get("dev", []) + g.get("pub", []))][:6]
    scored, seen = [], set()
    for st in found:
        for gname in st.get("game_list", []):
            k = seo.slugify(gname)
            if k in seen: continue
            seen.add(k); en = oc_entry(cfg, gname)
            if en: scored.append((gname, en))
    out = ""
    if up:
        out += '<h2 class="sec-t">Próximos lanzamientos</h2><ul class="calist">' + "".join(
            f'<li><span class="cd">{datetime.fromtimestamp(g["ts"], timezone.utc).day} {MESES[datetime.fromtimestamp(g["ts"], timezone.utc).month - 1][:3]}</span><span class="cn">{e(g["name"])}<small>{e(", ".join(g.get("plats", [])[:4]))}</small></span></li>' for g in up) + "</ul>"
    if scored:
        avg = round(sum(en["score"] for _, en in scored) / len(scored))
        out += (f'<h2 class="sec-t">Nota de la crítica</h2><p class="sintro">Nota media de sus juegos de los que hemos hablado: <b>{avg}</b> sobre 100 ({len(scored)} juegos, según OpenCritic).</p><ul class="calist">'
                + "".join(f'<li><span class="cd">{en["score"]}</span><span class="cn"><a href="{e(oc_url(en))}" target="_blank" rel="nofollow noopener noreferrer">{e(n)}</a><small>{tier_es(en["tier"]) if en.get("tier") else ""}</small></span></li>' for n, en in scored[:8]) + "</ul>")
    return f'<div class="wrap">{out}</div>' if out else ""

def studio_page(cfg, base, css_v, foot_html, d, found, cal=()):
    url = f"{base}/estudios/{d['slug']}/"
    cards = "".join(card(s, i, s["pics"], eager=(i < 2)) for i, s in enumerate(found[:12]))
    desc = (f"Noticias de videojuegos sobre {d['name']} ({d['country']}): {', '.join(d['known'][:3])}. Lo último y la votación de los lectores.")
    body = (f'<main id="main" class="devpage"><section class="dhero" style="--h:{d["hue"]}"><div class="wrap">{dev_emblem(d)}'
            f'<h1>{e(d["name"])}</h1><p class="dlead">{d["flag"]} {e(d["country"])} · {e(" · ".join(d["known"]))}</p>'
            f'<p><a class="dpromo-lnk" href="/mejor-desarrolladora/#d-{d["slug"]}">Puntúa a {e(d["name"])} en el ranking →</a></p></div></section>'
            f'<div class="wrap"><h2 class="sec-t">Últimas noticias sobre {e(d["name"])}</h2><div class="grid">{cards}</div></div>{studio_extra(cfg, d, found, cal)}</main>')
    return head(cfg, title_tag(f"{d['name']}: noticias y valoración de los lectores", cfg["site_name"]), desc, url,
                css_v=css_v, robots=ROBOTS_OK) + body + foot_html

def ranking_rows(cfg, rs):
    """[(item, media ponderada, n)] con los votos de data/interact.db (misma fórmula bayesiana que devs.js)."""
    import sqlite3
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "interact.db")
    if not os.path.exists(path): return []
    pre = "" if rs["id"] == "devs" else rs["id"] + ":"
    try:
        c = sqlite3.connect(path); raw = c.execute("SELECT dev,COUNT(*),SUM(score) FROM devvotes GROUP BY dev").fetchall(); c.close()
    except Exception:
        return []
    st = {d[len(pre):]: (n, t) for d, n, t in raw if (d.startswith(pre) if pre else ":" not in d)}
    N = sum(v[0] for v in st.values())
    if not N: return []
    C = sum(v[1] for v in st.values()) / N
    rows = [(d, (st[d["slug"]][1] + 5 * C) / (st[d["slug"]][0] + 5), st[d["slug"]][0]) for d in rs["items"] if d["slug"] in st]
    return sorted(rows, key=lambda r: -r[1])

def make_podium_og(rows, dst, title="LA MEJOR DESARROLLADORA"):
    Image = _pil()
    if not Image or len(rows) < 3: return False
    from PIL import ImageDraw, ImageFont, ImageFilter
    W, H = 1200, 630
    try:
        bg = Image.new("RGB", (W, H), (4, 6, 12)); gl = Image.new("RGB", (W, H), (0, 0, 0)); ImageDraw.Draw(gl).ellipse((250, -350, 950, 250), fill=(10, 90, 220))
        bg = Image.blend(bg, gl.filter(ImageFilter.GaussianBlur(120)), 0.8); d = ImageDraw.Draw(bg)
        ttf = os.path.join("assets", "src", "archivo-800.ttf")
        if not os.path.exists(ttf): ttf = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        F = lambda n: ImageFont.truetype(ttf, n)
        d.text((60, 44), title, font=F(54), fill=(255, 255, 255))
        d.text((60, 112), "Ranking de los lectores · kookyecat.es", font=F(28), fill=(150, 175, 220))
        cols = [(1, (201, 209, 224), 270), (0, (255, 210, 74), 190), (2, (217, 138, 78), 320)]
        for k, (i, col, top) in enumerate(cols):
            dev, avg, n = rows[i]; x = 90 + k * 360
            d.rectangle((x, top, x + 320, 600), fill=(14, 20, 36), outline=col, width=3)
            d.text((x + 22, top + 14), f"{i + 1}º", font=F(48), fill=col)
            nm = dev["name"]; sz = 44
            while d.textlength(nm, font=F(sz)) > 276 and sz > 22: sz -= 2
            d.text((x + 22, top + 72), nm, font=F(sz), fill=(255, 255, 255))
            d.text((x + 22, top + 128), f"{avg:.1f}", font=F(74), fill=col)
            d.text((x + 22, top + 222), f"{n} voto" + ("s" if n != 1 else ""), font=F(24), fill=(150, 175, 220))
        bg.save(dst, "JPEG", quality=82, optimize=True)
        return True
    except Exception as ex:
        print(f"[publish] og: {ex}")
        return False

def read_min(s):
    return max(1, round(len((s["body"] or "").split()) / 200))

def plats(s, link=False):
    return "".join((f'<a class="plat p-{k}" href="/{k}/">{e(SECTIONS[k][0])}</a>' if link else f'<span class="plat p-{k}">{e(SECTIONS[k][0])}</span>')
                   for k in s.get("secs", []) if k != "rumores")

def pic_tag(p, eager=False, sizes="100vw", cls=""):
    src = f'/media/{e(p["t"])}' if p.get("t") else f'/media/{e(p["file"])}'
    ss = f' srcset="/media/{e(p["t"])} 640w, /media/{e(p["file"])} {p["w"]}w" sizes="{sizes}"' if p.get("t") else ""
    return (f'<img src="{src}"{ss} width="{p["w"]}" height="{p["h"]}" alt="" loading="{"eager" if eager else "lazy"}"'
            f'{" fetchpriority=\"high\"" if eager else ""} decoding="async">')

def thumb_style(p, slug=None):
    st = (f'background:#{e(p["c"])};' if p.get("c") else "") + (f'view-transition-name:t-{e(slug)}' if slug else "")
    return f' style="{st.rstrip(";")}"' if st else ""

def rumor_tag(s):
    if not s["rumor"]:
        return ""
    o = s.get("outcome")
    return (' <span class="tag ok">Rumor confirmado</span>' if o == "si" else ' <span class="tag no">Rumor desmentido</span>' if o == "no"
            else ' <span class="tag">Rumor</span>')

def scoreboard(cfg, stories):
    """Puntos por plataforma: cada reacción y voto de una noticia suma a las plataformas de esa noticia. Lee data/interact.db."""
    path = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "interact.db")
    pts = {k: 0 for k in SECTIONS if k != "rumores"}
    if not os.path.exists(path):
        return pts
    import sqlite3
    try:
        c = sqlite3.connect(path)
        votes = dict(c.execute("SELECT slug, SUM(n) FROM daily GROUP BY slug").fetchall())
        c.close()
    except sqlite3.Error:
        return pts
    for s in stories:
        for k in s["secs"]:
            if k in pts:
                pts[k] += int(votes.get(s["slug"], 0) or 0)
    return pts

def has_duel(s):
    try:
        return bool(s.get("poll") and json.loads(s["poll"]).get("args"))
    except Exception:
        return False

def duel_tag(s):
    return ' <span class="duel-tag">Duelo</span>' if has_duel(s) else ""

def card(s, i, pics, big=False, eager=False):
    srcs = json.loads(s["sources"]); n = len(srcs)
    rumor = rumor_tag(s)
    url = f'/noticias/{e(s["slug"])}/'
    thumb = (f'<a class="thumb" href="{url}" tabindex="-1" aria-hidden="true"{thumb_style(pics[0], s["slug"])}>'
             f'{pic_tag(pics[0], eager, "(min-width:1160px) 1080px, 100vw" if big else "(min-width:760px) 540px, 100vw")}</a>') if pics else ""
    meta = (f'<div class="meta"><time datetime="{iso(s["published_at"])}" title="{fecha(s["published_at"])}">{fecha(s["published_at"])}</time>'
            f'<span class="read">{read_min(s)} min lectura</span><span>{n} fuente{"s" if n != 1 else ""}</span>{plats(s)}{rumor}{duel_tag(s)}</div>')
    text = f'{meta}<h2><a href="{url}">{e(s["title"])}</a></h2><p>{e(s["dek"])}</p>'
    secs = " ".join(s.get("secs", []))
    if big and pics:
        return f'<article class="card feat has" data-secs="{secs}">{thumb}<div class="fb">{text}</div></article>'
    return f'<article class="card{" feat" if big else ""}" data-secs="{secs}">{thumb}{text}</article>'

def pager_html(pg, n, prev, nxt):
    if n <= 1:
        return ""
    return ('<nav class="pager" aria-label="Paginación">' +
            (f'<a href="{prev}" rel="prev">← Más recientes</a>' if prev else '<span class="off">← Más recientes</span>') +
            f'<span class="mut">Página {pg} de {n}</span>' +
            (f'<a href="{nxt}" rel="next">Más antiguas →</a>' if nxt else '<span class="off">Más antiguas →</span>') + "</nav>")

def write(out, rel, content):
    d = os.path.join(out, rel); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
        f.write(content)

def build(cfg):
    con = connect(cfg)
    out = cfg["output_dir"]
    base = cfg["base_url"].rstrip("/")
    per_page = min(cfg.get("per_page", 20), 20)   # tope duro: nunca más de 20 noticias por pantalla
    stories = [dict(r) for r in con.execute("SELECT * FROM stories WHERE status='published' ORDER BY published_at DESC").fetchall()]
    for d in ("noticias", "archivo", "pagina", "juegos", "estudios") + tuple(SECTIONS) + tuple(STEAM_PAGES) + tuple(FREE_PAGES) + tuple(r["path"] for r in rank_sets()) + ("hoy-en-la-historia", "calendario-lanzamientos", "lanzamientos", "lanzamientos-esta-semana", "resumen-semanal", "mas-esperados", "gracias-newsletter"):
        shutil.rmtree(os.path.join(out, d), ignore_errors=True)
    os.makedirs(os.path.join(out, "noticias"), exist_ok=True)
    css_v = asset_ver_of(CSS)
    with open(os.path.join(out, "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    if os.path.isdir("assets"):
        copy_assets(out)
    media_src = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "images")
    media_dst = os.path.join(out, "media")
    os.makedirs(media_dst, exist_ok=True)
    used = set()
    js_v = seo.asset_ver("assets/js/interact.js")
    global SITE_JS_V
    SITE_JS_V = seo.asset_ver("assets/js/site.js")

    # clasificar y preparar
    for s in stories:
        s["pics"] = json.loads(s["images"] or "[]")[:cfg.get("max_images", 2)]   # también recorta las noticias antiguas
        s["secs"] = sections_of(s)
        for k, p in enumerate(s["pics"], 1):          # nombre descriptivo: <slug>-<n>-<hash>.webp (SEO de imágenes)
            src = p["file"]
            p["file"] = f"{s['slug'][:50].strip('-')}-{k}-{src[:6]}.webp"
            used.add(p["file"])
            if os.path.exists(os.path.join(media_src, src)):
                shutil.copy2(os.path.join(media_src, src), os.path.join(media_dst, p["file"]))
                tn = p["file"][:-5] + "-640.webp"
                if make_thumb(os.path.join(media_dst, p["file"]), os.path.join(media_dst, tn)):
                    p["t"] = tn; used.add(tn)
                p["c"] = p.get("c") or avg_color(os.path.join(media_dst, p["file"]))
    for fn in os.listdir(media_dst):                  # imágenes de noticias retiradas
        if fn not in used:
            os.remove(os.path.join(media_dst, fn))
    og_dir = os.path.join(out, "og"); os.makedirs(og_dir, exist_ok=True)
    og_keep = set()
    for s in stories:
        fn = f"{s['slug'][:60]}-{asset_ver_of(s['title'] + (s['pics'][0]['file'] if s['pics'] else ''))[:6]}.jpg"; dst = os.path.join(og_dir, fn)
        if os.path.exists(dst) or make_og(s, media_dst, dst):
            s["og"] = fn; og_keep.add(fn)
    devs_all = json.load(open("devs.json", encoding="utf-8"))["devs"]
    rsets_ = rank_sets(); pod_imgs = {}
    for rs in rsets_:
        rk = ranking_rows(cfg, rs)
        if len(rk) >= 3:
            pod_fn = f"ranking-{rs['id']}-" + asset_ver_of("|".join(f"{r[0]['slug']}{r[1]:.1f}{r[2]}" for r in rk[:3]))[:6] + ".jpg"
            if os.path.exists(os.path.join(og_dir, pod_fn)) or make_podium_og(rk, os.path.join(og_dir, pod_fn), rs["ogtitle"]):
                pod_imgs[rs["id"]] = f"{base}/og/{pod_fn}"; og_keep.add(pod_fn)
    for fn in os.listdir(og_dir):
        if fn not in og_keep:
            os.remove(os.path.join(og_dir, fn))
    game_map = {}
    for s in stories:
        s["game_list"] = seo.story_games(s)
        for g in s["game_list"]:
            game_map.setdefault(seo.slugify(g), {"names": [], "stories": []})
            game_map[seo.slugify(g)]["names"].append(g)
            if s not in game_map[seo.slugify(g)]["stories"]:
                game_map[seo.slugify(g)]["stories"].append(s)
    for k, v in game_map.items():
        v["name"] = max(set(v["names"]), key=v["names"].count)
    import igdb as _igdb
    ig = _igdb.load(cfg)
    cal_norm = {_igdb._norm(g["name"]): g for g in ig["cal"]}
    def game_info(v):
        return ig["games"].get(_igdb._norm(v["name"])) or cal_norm.get(_igdb._norm(v["name"]))
    for k, v in game_map.items():
        v["ficha"] = ficha_html(game_info(v), k) + oc_html(oc_entry(cfg, v["name"]))
    game_ok = {k: v for k, v in game_map.items() if len(v["stories"]) >= seo.MIN_INDEX_GAME}
    by_sec = {k: [s for s in stories if k in s["secs"]] for k in SECTIONS}
    live_secs = [k for k in SECTIONS if by_sec[k]]
    global MENU_SECS, MENU_GAMES, MENU_CAL, MENU_FREE, MENU_WEEKLY, DEVS_JS_V
    import igdb as _ig0
    MENU_SECS, MENU_GAMES = list(live_secs), bool(game_ok)
    MENU_CAL = sum(1 for g in _ig0.load(cfg)["cal"] if g.get("ts") and g["ts"] >= time.time() - 86400) >= 5
    MENU_FREE = free_avail(cfg)
    MENU_WEEKLY = len(stories) >= 5
    DEVS_JS_V = seo.asset_ver("assets/js/devs.js")

    # --- noticias
    for s in stories:
        url = f"{base}/noticias/{s['slug']}/"
        srcs = json.loads(s["sources"]); pics = s["pics"]
        def fig(p, k, eager=False):
            alt = s["title"] if k == 0 else f"Imagen de {p['credit']} sobre: {cut(s['title'], 90)}"
            lazy = ' fetchpriority="high" decoding="async"' if eager else ' loading="lazy" decoding="async"'
            return (f'<figure class="pic"><img src="/media/{e(p["file"])}" width="{p["w"]}" height="{p["h"]}" alt="{e(alt)}"{lazy}{thumb_style(p, s["slug"] if k == 0 else None)}>'
                    f'<figcaption>Imagen: <a href="{e(p["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(p["credit"])}</a></figcaption></figure>')
        linked = set()
        def autolink(t):
            """Enlaza la primera mención de cada juego con página propia (enlazado interno)."""
            t = e(t)
            for g in s["game_list"]:
                gs = seo.slugify(g)
                if gs in game_ok and gs not in linked:
                    m = re.search(r"(?<![\w>])" + re.escape(e(g)) + r"(?![\w])", t)
                    if m:
                        t = t[:m.start()] + f'<a href="/juegos/{gs}/">{m.group(0)}</a>' + t[m.end():]
                        linked.add(gs)
            return t
        paras = [f"<p>{autolink(p)}</p>" for p in s["body"].split("\n\n")]
        for k, p in enumerate(pics[1:], 1):
            paras.insert(min(2 + 2 * (k - 1), len(paras)) + (k - 1), fig(p, k))
        body = (fig(pics[0], 0, True) if pics else "") + "".join(paras)
        op = (s.get("opinion") or "").strip()
        opin = (f'<aside class="opin" aria-labelledby="opin-h"><h2 id="opin-h">Lo que pensamos</h2><p>{e(op)}</p></aside>' if op else "")
        rumor = rumor_tag(s)
        chips = "".join(f'<a class="chip p-{k}" href="/{k}/">{e(SECTIONS[k][0])}</a>' for k in s["secs"]) + "".join(
            f'<a class="chip" href="/juegos/{seo.slugify(g)}/">{e(game_ok[seo.slugify(g)]["name"])}</a>' for g in s["game_list"] if seo.slugify(g) in game_ok)
        lis = "".join(f'<li><a href="{e(x["url"])}" target="_blank" rel="nofollow noopener noreferrer">{e(x["name"])}</a>'
                      f' <span class="mut">· {e(x["title"])}</span></li>' for x in srcs)
        rel = seo.related(stories, s)
        nxt = ""
        if rel:
            r0 = rel[0]
            th = (f'<span class="thumb"{thumb_style(r0["pics"][0])}>{pic_tag(r0["pics"][0], False, "(min-width:760px) 400px, 100vw")}</span>'
                  if r0["pics"] else "")
            nxt = (f'<a class="next{" has" if th else ""}" href="/noticias/{e(r0["slug"])}/">{th}<span class="nb"><small>Lo siguiente →</small>'
                   f'<b>{e(r0["title"])}</b><span>{e(cut(r0["dek"], 170))}</span></span></a>')
        rest = rel[1:]
        related = nxt + ((f'<nav class="related" aria-label="Más noticias"><h2>Más noticias</h2><ul>' +
                   "".join(f'<li><a href="/noticias/{e(r["slug"])}/">{e(r["title"])}</a></li>' for r in rest) + "</ul></nav>") if rest else "")
        article = (f'<div id="progress" aria-hidden="true"></div><main id="main" class="doc"><p class="crumbs"><a href="/">Inicio</a></p>'
                   f'<article><div class="meta"><time datetime="{iso(s["published_at"])}">{fecha(s["published_at"])}</time><span class="read">{read_min(s)} min de lectura</span>{plats(s, True)}{rumor}</div>'
                   f'<h1>{e(s["title"])}</h1><p class="dek">{e(s["dek"])}</p><div class="body">{body}</div>{opin}'
                   + (f'<p class="chips" style="margin-top:1.2rem">{chips}</p>' if chips else "") +
                   f'{buy_games(cfg, s)}{interact_html(cfg, s, url)}<aside class="srcbox"><h2>Fuentes</h2><ul>{lis}</ul></aside>'
                   f'<p class="note">Texto redactado con ayuda de IA a partir de las fuentes enlazadas y verificado automáticamente, sin revisión humana previa.{" «Lo que pensamos» recoge la línea editorial de la web y también lo redacta la IA." if op else ""} '
                   f'¿Ves un error? <a href="/correcciones/">Avísanos</a>. <a href="/sobre-el-sitio/">Cómo funciona</a>.</p></article>{comments_html(cfg, url)}{related}</main>')
        first = pics[0] if pics else None
        pre = (f'<link rel="preload" as="image" href="/media/{first["file"]}" fetchpriority="high">' if first else "")
        write(out, f"noticias/{s['slug']}",
              head(cfg, seo.seo_title_of(s, cfg["site_name"]), seo.meta_of(s), url, "article",
                   seo.ld_article(cfg, base, s, url, pics, srcs, s["secs"]) + "".join(
                       f'<meta property="article:section" content="{e(SECTIONS[k][0])}">' for k in s["secs"][:1]) + "".join(
                       f'<meta property="article:tag" content="{e(t)}">' for t in ([SECTIONS[k][0] for k in s["secs"]] + s["game_list"])),
                   image=(f"{base}/og/{s['og']}" if s.get("og") else (f"{base}/media/{first['file']}" if first else None)),
                   img_wh=((1200, 630) if s.get("og") else ((first["w"], first["h"]) if first else None)),
                   published=iso_colon(s["published_at"]), preload=pre, css_v=css_v)
              + article + f'<script src="/assets/js/interact.js?v={js_v}" defer></script>' + foot(cfg, live_secs))

    # --- portada
    home_n = per_page
    cards = [card(s, i, s["pics"], big=(i == 0), eager=(i == 0)) for i, s in enumerate(stories[:home_n])]
    grid = "".join(cards) or ('<div class="empty"><img src="/assets/img/mascot.webp" width="120" height="176" alt="" loading="lazy">'
                              '<p>Aún no hay noticias. Vuelve en unos minutos.</p></div>')
    hero = f"""<section class="hero" aria-label="Presentación">
<div class="wrap"><span class="eyebrow">Nintendo · PlayStation · Xbox · PC</span>
<p class="hero-title" aria-hidden="true"><span>Kookye Cat</span><span class="g">Games</span></p>
<h1><b>Noticias de videojuegos en español</b>, contrastadas con varias fuentes</h1></div></section>
"""
    by = {s["slug"]: s for s in stories}
    tops = [(by[sl], n) for sl, n in top_voted(cfg) if sl in by][:3]
    top_html = ""
    if tops:
        li = "".join(f'<li><a href="/noticias/{e(s["slug"])}/"><span class="rk">{i}</span><span class="tt">{e(s["title"])}</span>'
                     f'<span class="sc">{n} {"voto" if n == 1 else "votos"}</span></a></li>' for i, (s, n) in enumerate(tops, 1))
        top_html = f'<h2 class="sec-title">Lo más votado · 7 días</h2><ol class="top">{li}</ol>'
    dd = next((x for x in stories[:30] if has_duel(x)), None)
    duel_html = ""
    if dd:
        pj = json.loads(dd["poll"])
        duel_html = (f'<h2 class="sec-title">El Duelo del día</h2><a class="dday" href="/noticias/{e(dd["slug"])}/">'
                     f'<span class="dtop"><img src="/assets/img/logo.webp" width="22" height="32" alt=""><span>{e(pj["question"])}</span></span>'
                     f'<span class="dsides"><span><b>{e(pj["options"][0])}</b><em>{e(pj["args"][0])}</em></span><span class="vs" aria-hidden="true">VS</span>'
                     f'<span><b>{e(pj["options"][1])}</b><em>{e(pj["args"][1])}</em></span></span>'
                     f'<span class="dgo">Elige bando · {e(cut(dd["title"], 70))} →</span></a>')
    pts = scoreboard(cfg, stories); tot = sum(pts.values())
    score_html = ""
    if tot > 0:
        top = max(pts.values())
        rows = "".join(f'<li class="sb b-{k}{" lead" if v == top else ""}"><span class="sn">{e(SECTIONS[k][0])}</span>'
                       f'<span class="sbar"><i style="width:{max(2, round(100 * v / top))}%"></i></span><span class="sv">{v}</span></li>'
                       for k, v in sorted(pts.items(), key=lambda kv: -kv[1]))
        score_html = (f'<h2 class="sec-title">Marcador de bandos</h2><div class="score"><ol>{rows}</ol>'
                      f'<p class="note">Cada voto y reacción de los lectores suma a la plataforma de la noticia. {tot} puntos en total.</p></div>')
    promo_html = ('<a class="dpromo" href="/mejor-desarrolladora/"><span class="dp-t"><em>Nuevo</em><b>¿Cuál es la mejor desarrolladora?</b>'
                  '<span>Puntúa del 1 al 10 a las 20 grandes y mira el ranking de los lectores.</span></span><span class="dp-go">Votar →</span></a>')
    sec_html = ""
    tabs_html = ""
    if live_secs or game_ok:
        tabs_html = ('<nav class="tabs" aria-label="Filtrar por plataforma"><a href="/" data-f="" aria-current="true">Todo</a>'
                     + "".join(f'<a href="/{k}/" data-f="{k}">{e(SECTIONS[k][0])}</a>' for k in live_secs)
                     + ('<a class="ml" href="/juegos/">Juegos</a>' if game_ok else "") + "</nav>")
    total_pages = max(1, -(-len(stories) // per_page))
    more = pager_html(1, total_pages, None, f"{base}/pagina/2/" if total_pages > 1 else None)
    home = (f'<main id="main" data-latest="{stories[0]["published_at"] if stories else 0}">{hero}<div class="wrap">{sec_html}{duel_html}{promo_html}{score_html}{top_html}<h2 class="sec-title" id="noticias">Últimas noticias</h2>{tabs_html}'
            f'<div class="grid" style="margin-top:1.4rem">{grid}</div><p class="nofilter" hidden>No hay noticias de esta plataforma en la portada. <a id="nofilter-link" href="/">Ver todas</a></p>{more}</div></main>')
    home_desc = "Noticias de videojuegos en español: Nintendo, PlayStation, Xbox y PC. Cada historia contrastada con varias fuentes y con enlace a todas."
    write(out, "", head(cfg, f"{cfg['site_name']}: noticias de videojuegos en español", home_desc, base + "/",
                        extra=ld_home(cfg, base), next_=(f"{base}/pagina/2/" if total_pages > 1 else None), css_v=css_v)
          + home + foot(cfg, live_secs))
    # --- archivo paginado y secciones
    def listing(slug_base, title, h1, intro, items, canonical_base, noindex=False, schema=True, first_url=None, skip_first=False, extra_html=""):
        pages_n = max(1, -(-len(items) // per_page))
        first_url = first_url or f"{canonical_base}/"
        for pg in range(2 if skip_first else 1, pages_n + 1):
            chunk = items[(pg - 1) * per_page: pg * per_page]
            rel = slug_base if pg == 1 else f"{slug_base}/{pg}"
            url = first_url if pg == 1 else f"{canonical_base}/{pg}/"
            prev = (first_url if pg == 2 else f"{canonical_base}/{pg-1}/") if pg > 1 else None
            nxt = f"{canonical_base}/{pg+1}/" if pg < pages_n else None
            ttl = title if pg == 1 else f"{title} · página {pg}"
            grid = "".join(card(s, i, s["pics"], eager=(i < 2)) for i, s in enumerate(chunk)) or '<p class="empty">Aún no hay noticias en esta sección.</p>'
            body = (f'<main id="main"><div class="wrap"><p class="crumbs" style="margin-top:1.6rem"><a href="/">Inicio</a> / {e(h1)}</p>'
                    f'<h1 class="lead-title">{e(h1)}{"" if pg == 1 else f" · página {pg}"}</h1><p class="intro">{e(intro)}</p>{extra_html if pg == 1 else ""}'
                    f'<div class="grid" style="margin-top:1.6rem">{grid}</div>{pager_html(pg, pages_n, prev, nxt)}</div></main>')
            write(out, rel, head(cfg, title_tag(ttl, cfg["site_name"]), cut(intro, 140) + ("" if pg == 1 else f" Página {pg}."), url,
                                 extra=(ld_list(cfg, base, h1, url, chunk) if schema and chunk else ""),
                                 robots=("noindex,follow" if noindex else ROBOTS_OK), prev=prev, next_=nxt, css_v=css_v)
                  + body + foot(cfg, live_secs))
        return pages_n
    arch_pages = listing("pagina", "Noticias de videojuegos", "Noticias de videojuegos",
                         "Noticias de videojuegos en español, de la más reciente a la más antigua.", stories, f"{base}/pagina",
                         first_url=base + "/", skip_first=True)
    indexable_secs = []
    for k in live_secs:
        name, _, intro = SECTIONS[k]
        thin = len(by_sec[k]) < MIN_INDEX
        listing(k, f"Noticias de {name}" if k != "rumores" else "Rumores de videojuegos", f"Noticias de {name}" if k != "rumores" else "Rumores de videojuegos",
                intro, by_sec[k], f"{base}/{k}", noindex=thin)
        if not thin:
            indexable_secs.append(k)

    # --- juegos
    for gs, v in game_ok.items():
        listing(f"juegos/{gs}", f"Noticias de {v['name']}", f"Noticias de {v['name']}",
                f"Todas las noticias sobre {v['name']} publicadas en {cfg['site_name']}, de la más reciente a la más antigua, contrastadas con varias fuentes.",
                v["stories"], f"{base}/juegos/{gs}", extra_html=v["ficha"] + buy_box(cfg, v["name"]))
    for gs, v in game_map.items():
        if gs not in game_ok:      # una sola noticia: la página existe pero no se indexa
            listing(f"juegos/{gs}", f"Noticias de {v['name']}", f"Noticias de {v['name']}",
                    f"Noticias sobre {v['name']} en {cfg['site_name']}.", v["stories"], f"{base}/juegos/{gs}", noindex=True, extra_html=v["ficha"] + buy_box(cfg, v["name"]))
    if game_ok:
        gl = sorted(game_ok.items(), key=lambda kv: (-len(kv[1]["stories"]), kv[1]["name"].lower()))
        chips = "".join(f'<a class="chip" href="/juegos/{k}/">{e(v["name"])} · {len(v["stories"])}</a>' for k, v in gl)
        write(out, "juegos", head(cfg, title_tag("Juegos", cfg["site_name"]), "Todos los videojuegos de los que hablamos, con sus últimas noticias contrastadas con varias fuentes.", f"{base}/juegos/", css_v=css_v)
              + f'<main id="main"><div class="wrap"><p class="crumbs" style="margin-top:1.6rem"><a href="/">Inicio</a> / Juegos</p><h1 class="lead-title">Juegos</h1>'
                f'<p class="intro">Los videojuegos y sagas de los que más hablamos, con todas sus noticias.</p><p class="chips" style="margin:1.4rem 0 3rem">{chips}</p></div></main>'
              + foot(cfg, live_secs))

    # --- páginas estáticas y 404
    pages, missing = build_pages(cfg)
    for slug, (title, content) in pages.items():
        write(out, slug, head(cfg, title_tag(title, cfg["site_name"]), cut(re.sub(r"<[^>]+>", " ", content), 155), f"{base}/{slug}/", css_v=css_v)
              + f'<main id="main" class="doc"><p class="crumbs"><a href="/">Inicio</a></p><h1>{e(title)}</h1><div class="body">{content}</div></main>'
              + foot(cfg, live_secs))
    ficha_slugs = set(game_map)                      # juegos con página de noticias (indexable o no)
    for g in cal_items(ig["cal"]):
        sl = seo.slugify(g["name"])
        if sl and sl not in ficha_slugs:
            write(out, f"juegos/{sl}", ficha_page(cfg, base, css_v, foot(cfg, live_secs), g, cal_items(ig["cal"]))); ficha_slugs.add(sl)
    for gs, v in game_map.items():                   # .ics de «añadir al calendario»
        write_ics(out, base, gs, game_info(v))
    for g in cal_items(ig["cal"]):
        write_ics(out, base, seo.slugify(g["name"]), g)
    lanz_ok = lanz_pages(cfg, base, css_v, foot(cfg, live_secs), out, cal_hist(cfg, ig["cal"]), ficha_slugs) if MENU_CAL else []
    if MENU_CAL:
        esp_ok, esp_html = esperados_page(cfg, base, css_v, foot(cfg, live_secs), ig["cal"], ficha_slugs); write(out, "mas-esperados", esp_html)
    else:
        esp_ok = False
    if cfg.get("newsletter_action") or cfg.get("newsletter"):
        write(out, "gracias-newsletter", head(cfg, title_tag("Gracias por suscribirte", cfg["site_name"]), "Confirma tu suscripción desde el correo que te hemos enviado.", f"{base}/gracias-newsletter/", css_v=css_v, robots="noindex,follow")
              + '<main id="main" class="doc"><p class="crumbs"><a href="/">Inicio</a></p><h1>¡Casi listo!</h1><div class="body"><p>Te hemos enviado un correo para confirmar tu suscripción. '
                'Abre el mensaje y pulsa el botón de confirmar; si no lo ves, mira en la carpeta de spam.</p><p><a class="btn" href="/">Volver al inicio</a></p></div></main>' + foot(cfg, live_secs))
    wk_ok, wk_html = weekly_page(cfg, base, css_v, foot(cfg, live_secs), stories)
    write(out, "resumen-semanal", wk_html)
    cal_html = calendario_page(cfg, base, css_v, foot(cfg, live_secs), ig["cal"], ficha_slugs)
    if cal_html: write(out, "calendario-lanzamientos", cal_html)
    efe = efemerides_page(cfg, base, css_v, foot(cfg, live_secs))
    if efe: write(out, "hoy-en-la-historia", efe)
    for rs in rsets_:
        write(out, rs["path"], rank_page(cfg, base, css_v, foot(cfg, live_secs), rs, pod_imgs.get(rs["id"])))
    import steam as _steam
    sdata = _steam.load(cfg); steam_ok = []
    for sl in STEAM_PAGES:
        ok, html_ = steam_page(cfg, base, css_v, foot(cfg, live_secs), sl, sdata)
        write(out, sl, html_)
        if ok: steam_ok.append(sl)
    free_ok = []; _av = free_avail(cfg)
    for sl in FREE_PAGES:
        ok, html_ = free_page(cfg, base, css_v, foot(cfg, live_secs), sl, _av)
        write(out, sl, html_)
        if ok: free_ok.append(sl)
    studio_ok = []
    for d in devs_all:
        found = dev_stories(d, stories)
        if found:
            write(out, f"estudios/{d['slug']}", studio_page(cfg, base, css_v, foot(cfg, live_secs), d, found, ig["cal"])); studio_ok.append(d["slug"])
    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as f:
        f.write(head(cfg, f"Página no encontrada | {cfg['site_name']}", "La página que buscas no existe o ha sido retirada.", base + "/404.html",
                     robots="noindex,follow", css_v=css_v)
                + ('<main id="main" class="nf"><div class="wrap"><img src="/assets/img/mascot.webp" width="130" height="191" alt="" class="nf-m">'
                  '<p class="nf-c" aria-hidden="true">404</p><h1>Esta página se ha ido a otro nivel</h1>'
                  '<p>La noticia puede haberse retirado o el enlace estar mal escrito. Prueba por aquí:</p>'
                  '<p class="nf-b"><a class="btn" href="/">Ir a la portada</a></p>'
                  '<ul class="nf-l">' + ('<li><a href="/calendario-lanzamientos/">Calendario de lanzamientos</a></li>' if MENU_CAL else '') + '<li><a href="/mejor-desarrolladora/">Mejor desarrolladora</a></li>'
                  '<li><a href="/hoy-en-la-historia/">Hoy en la historia</a></li><li><a href="/ofertas-steam/">Ofertas Steam</a></li></ul></div></main>') + foot(cfg, live_secs))
    # --- buscador interno (índice estático) y marca de última noticia
    idx = [{"t": s["title"], "d": cut(s["dek"], 200), "u": f"/noticias/{s['slug']}/", "g": " ".join(s["game_list"]),
            "p": " ".join(SECTIONS[k][0] for k in s["secs"]), "ts": s["published_at"]} for s in stories[:2000]]
    with open(os.path.join(out, "search.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out, "latest.json"), "w", encoding="utf-8") as f:
        json.dump({"t": stories[0]["published_at"] if stories else 0, "n": len(stories)}, f)
    write(out, "buscar", head(cfg, title_tag("Buscar noticias", cfg["site_name"]), "Busca noticias de videojuegos por juego, plataforma o palabra clave.",
                              f"{base}/buscar/", robots="noindex,follow", css_v=css_v)
          + '<main id="main" class="doc"><p class="crumbs"><a href="/">Inicio</a></p><h1>Buscar</h1>'
            '<form class="sform" role="search" action="/buscar/" method="get"><input id="q" name="q" type="search" placeholder="Juego, plataforma o palabra…" '
            'aria-label="Buscar noticias" autocomplete="off" autofocus><button type="submit">Buscar</button></form>'
            '<p class="note" id="sinfo">Escribe para buscar entre todas las noticias.</p><ul class="sres" id="sres"></ul>'
            '<noscript><p class="note">El buscador necesita JavaScript. Mientras, puedes <a href="/">volver a la portada</a>.</p></noscript></main>'
          + foot(cfg, live_secs))
    if missing:
        print(f"[publish] AVISO: faltan datos obligatorios en config.json → legal.{', legal.'.join(missing)}")

    # --- sitemaps, RSS, robots, manifest
    ent = [(base + "/", time.strftime("%Y-%m-%d", time.localtime(stories[0]["published_at"])) if stories else None, [])]
    ent += [(f"{base}/pagina/{n}/", None, []) for n in range(2, arch_pages + 1)]
    ent += [(f"{base}/{k}/", time.strftime("%Y-%m-%d", time.localtime(by_sec[k][0]["published_at"])), []) for k in indexable_secs]
    ent += [(f"{base}/juegos/", None, [])] if game_ok else []
    ent += [(f"{base}/juegos/{k}/", time.strftime("%Y-%m-%d", time.localtime(v["stories"][0]["published_at"])), []) for k, v in game_ok.items()]
    ent += [(f"{base}/{sl}/", None, []) for sl in pages] + [(f"{base}/{rs['path']}/", None, []) for rs in rsets_] + ([(f"{base}/hoy-en-la-historia/", None, [])] if efe else []) + ([(f"{base}/calendario-lanzamientos/", None, [])] if cal_html else [])
    ent += [(f"{base}/{sl}/", None, []) for sl in steam_ok + free_ok] + [(f"{base}/estudios/{sl}/", None, []) for sl in studio_ok]
    ent += [(f"{base}/{p}/", None, []) for p in lanz_ok] + ([(f"{base}/resumen-semanal/", None, [])] if wk_ok else []) + ([(f"{base}/mas-esperados/", None, [])] if esp_ok else [])
    ent += [(f"{base}/noticias/{s['slug']}/", time.strftime("%Y-%m-%d", time.localtime(s["published_at"])),
             [f"{base}/media/{p['file']}" for p in s["pics"]]) for s in stories]
    with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(seo.sitemap(base, ent))
    with open(os.path.join(out, "news-sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(seo.news_sitemap(cfg, base, stories))
    with open(os.path.join(out, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(seo.rss(cfg, base, stories, media_dst))
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write(seo.robots(base))
    with open(os.path.join(out, "site.webmanifest"), "w", encoding="utf-8") as f:
        json.dump({"name": cfg["site_name"], "short_name": "Kookye Games", "start_url": "/", "display": "standalone",
                   "background_color": "#000000", "theme_color": "#000000", "lang": "es",
                   "icons": [{"src": "/assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                             {"src": "/assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, f, ensure_ascii=False)
    indexnow.submit_new(cfg, base, [f"{base}/noticias/{s['slug']}/" for s in stories[:100]] + ([base + "/"] if stories else []), out)
    print(f"[publish] {len(stories)} noticias, {len(live_secs)} secciones ({len(indexable_secs)} indexables) en {out}/")

if __name__ == "__main__":
    build(load_config())
