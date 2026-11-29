"""The look and the behaviour shared by the four report templates: one stylesheet, one script, the small parts.

White ground and the website's colours (black, coral, light blue, grey). Two type families: a serif for
headings and a sans for everything else, numbers included. Fields of colour mark the parts; no boxes are
drawn. Every space is a whole multiple of --u.

Colour has three jobs and no others:
    ink     your own marks, and scores from 50 up
    coral   what needs attention: scores under 50, issues
    blue    fields, tracks, and "more often" on the squares (one hue, light to dark)
Grey marks context (competitors, things not measured). A mark never relies on colour alone: every state
also has a shape or a word.
"""
from __future__ import annotations

import math
import re
from html import escape

MARK_OPEN, MARK_CLOSE = "\x01", "\x02"  # a status mark inside a sentence: \x01good\x02

CSS = r"""
:root {
  color-scheme: light;
  --paper: #fff; --ink: #000; --muted: rgb(0 0 0 / .68); --line: rgb(0 0 0 / .14);
  --coral: #dc6f52; --coral-soft: #fbe9e3;
  --sky: #bed8f3; --sky-soft: #eef4fb; --sky-mid: #7fb0e4; --sky-deep: #2f66a8;
  --grey: #77787b; --grey-soft: #e4e4e6; --mist: #f4f4f5;
  --serif: "Hedvig Letters Serif", "Iowan Old Style", "Palatino Linotype", Georgia, "Songti SC", "Noto Serif SC",
           "Source Han Serif SC", "PingFang SC", "Microsoft YaHei", serif;
  --sans: "Hanken Grotesk", system-ui, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
  --u: .5rem; --pad: clamp(1.25rem, 4vw, 3rem); --rail: 16rem; --r: 1rem;
  --ease: cubic-bezier(.16, 1, .3, 1);
}
*, *::before, *::after { box-sizing: border-box; }
html { background: var(--paper); scrollbar-color: var(--grey) var(--paper); interpolate-size: allow-keywords; }
@media (prefers-reduced-motion: no-preference) { html { scroll-behavior: smooth; } }
body { margin: 0; background: var(--paper); color: var(--ink); font: 1rem/1.6 var(--sans); }
h1, h2, h3, h4, p, ul, ol, dl, dd, figure, table { margin: 0; }
ul, ol { padding: 0; list-style: none; }
::selection { background: var(--coral); color: #000; }
:focus-visible { outline: 2px solid var(--ink); outline-offset: 3px; border-radius: .25rem; }
a { color: inherit; text-decoration-color: var(--coral); text-decoration-thickness: 2px; text-underline-offset: .2em; }
a:hover { text-decoration-color: var(--ink); }
button { font: inherit; color: inherit; }
p, li, dd, td, th { overflow-wrap: anywhere; }
p, li { text-wrap: pretty; }
h1, h2 { font-family: var(--serif); font-weight: 400; letter-spacing: -.015em; text-wrap: balance; }
h1 { font-size: clamp(2rem, 1.4rem + 2.4vw, 3rem); line-height: 1.1; }
h2 { font-size: clamp(1.5rem, 1.25rem + 1vw, 2rem); line-height: 1.2; }
h3 { font-size: 1.125rem; font-weight: 600; line-height: 1.4; }
h4, .h4 { font-size: 1rem; font-weight: 600; line-height: 1.6; }
.sub { color: var(--muted); font-size: .9375rem; }
.visually-hidden { position: absolute; inline-size: 1px; block-size: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.skip { position: absolute; inset-inline-start: var(--pad); inset-block-start: -4rem; z-index: 60; padding: var(--u) calc(var(--u) * 2);
        border-radius: .5rem; background: var(--ink); color: #fff; }
.skip:focus { inset-block-start: var(--u); }

/* ---- the frame: a route down the left side, the report on the right ---- */
.shell { display: grid; grid-template-columns: var(--rail) minmax(0, 1fr); max-inline-size: 82rem; margin-inline: auto; }
.rail { position: sticky; inset-block-start: 0; align-self: start; max-block-size: 100dvh; overflow-y: auto;
        padding: calc(var(--u) * 6) 0 calc(var(--u) * 6) var(--pad); }
.route-box > summary { display: flex; flex-direction: column; gap: var(--u); list-style: none; cursor: default; min-block-size: 0; font-weight: 400; }
.route-box > summary::-webkit-details-marker { display: none; }
.route-box > summary::before { content: none; }
.brand { font-family: var(--serif); font-size: 1.25rem; line-height: 1.2; }
.here { display: none; }
.route-panel { display: flex; flex-direction: column; gap: calc(var(--u) * 4); padding-block-start: calc(var(--u) * 3); }
.route li { position: relative; }
.route li::before { content: ""; position: absolute; inset-block: 0; inset-inline-start: calc(.875rem - .5px); inline-size: 1px; background: var(--line); }
.route li:first-child::before { inset-block-start: 50%; }
.route li:last-child::before { inset-block-end: 50%; }
.route a { position: relative; display: grid; grid-template-columns: 1.75rem minmax(0, 1fr) auto; align-items: center; column-gap: var(--u);
           min-block-size: 2.75rem; padding-inline-end: var(--u); border-radius: .5rem; color: var(--muted); text-decoration: none; line-height: 1.3; }
.route a:hover { color: var(--ink); background: var(--sky-soft); }
.node { justify-self: center; inline-size: .625rem; block-size: .625rem; border-radius: 50%; background: var(--paper); box-shadow: inset 0 0 0 1.5px var(--grey); }
.node.n { display: grid; place-items: center; inline-size: 1.5rem; block-size: 1.5rem; color: var(--ink); font-size: .8125rem; font-weight: 600; }
.route li.done .node { background: var(--ink); box-shadow: none; color: var(--paper); }
.route a:is(:target-current, [aria-current="true"]) { color: var(--ink); font-weight: 600; }
.route a:is(:target-current, [aria-current="true"]) .node { background: var(--coral); box-shadow: 0 0 0 4px var(--coral-soft); color: #000; }
.route .sc { color: var(--muted); font-size: .875rem; font-weight: 400; font-variant-numeric: tabular-nums; }
.watch { display: flex; flex-direction: column; gap: var(--u); padding: calc(var(--u) * 2); border-radius: .75rem; background: var(--coral-soft); font-size: .9375rem; }
.watch[hidden] { display: none; }

main { display: flex; flex-direction: column; gap: calc(var(--u) * 12); min-inline-size: 0; padding: calc(var(--u) * 6) var(--pad) calc(var(--u) * 12); }
.sec { display: flex; flex-direction: column; gap: calc(var(--u) * 4); scroll-margin-block-start: calc(var(--u) * 4); }
.sec:focus { outline: none; }
.row, .adv, table.data tr[id] { scroll-margin-block-start: calc(var(--u) * 3); }
table.data tr:target > * { background: var(--sky-soft); }
.stack { display: flex; flex-direction: column; gap: calc(var(--u) * 2); }
.tight { display: flex; flex-direction: column; gap: var(--u); }
.measure { max-inline-size: 44rem; }
.field { padding: calc(var(--u) * 3); border-radius: var(--r); background: var(--sky-soft); }
.field.warn { background: var(--coral-soft); }
.field.plain { background: var(--mist); }

@media (max-width: 63.99rem) {
  .shell { display: block; }
  .rail { position: static; max-block-size: none; padding: 0; z-index: 20; background: var(--paper); border-block-end: 1px solid var(--line); }
  .js .rail { position: sticky; inset-block-start: 0; }
  .route-box > summary { flex-direction: row; align-items: center; justify-content: space-between; min-block-size: 3.25rem; padding-inline: var(--pad); cursor: pointer; }
  .here { display: inline-flex; align-items: center; gap: var(--u); color: var(--muted); font-size: .9375rem; }
  .here b { color: var(--ink); font-weight: 600; }
  .here::after { content: ""; inline-size: .5rem; block-size: .5rem; margin-inline-start: .25rem; border-inline-end: 2px solid var(--ink); border-block-end: 2px solid var(--ink); transform: translateY(-2px) rotate(45deg); }
  .route-box[open] .here::after { transform: translateY(2px) rotate(-135deg); }
  .route-panel { padding: 0 var(--pad) calc(var(--u) * 3); }
  /* the open route lies over the page, so closing it moves nothing underneath */
  .js .route-box { position: relative; }
  .js .route-box::details-content { block-size: auto; overflow: visible; transition: none; }
  .js .route-panel { position: absolute; inset-inline: 0; inset-block-start: 100%; max-block-size: calc(100dvh - 3.25rem); overflow-y: auto;
                     background: var(--paper); border-block-end: 1px solid var(--line); box-shadow: 0 1.5rem 2rem -1.25rem rgb(0 0 0 / .25); }
  .sec { scroll-margin-block-start: calc(3.25rem + var(--u) * 3); }
  .row, .adv, table.data tr[id] { scroll-margin-block-start: calc(3.25rem + var(--u) * 2); }
  main { padding-block-start: calc(var(--u) * 4); }
}

/* ---- the head of the report: one field of blue, the cat looking over its edge ---- */
.hero { position: relative; display: flex; flex-direction: column; gap: var(--u); margin-block-start: calc(var(--u) * 4); padding: calc(var(--u) * 5) calc(var(--u) * 5) calc(var(--u) * 5);
        border-radius: 1.5rem; background: var(--sky); }
.hero .cat { position: absolute; inset-block-end: 100%; inset-inline-end: calc(var(--u) * 6); inline-size: 5rem; block-size: 5rem; margin-block-end: -1.375rem; }
.hero h1 { max-inline-size: 22ch; padding-inline-end: 5rem; }
.hero .sub { color: rgb(0 0 0 / .72); }
@media (max-width: 40rem) { .hero { padding: calc(var(--u) * 3); border-radius: 1rem; } .hero .cat { inline-size: 3.75rem; block-size: 3.75rem; margin-block-end: -1rem; inset-inline-end: calc(var(--u) * 3); } .hero h1 { padding-inline-end: 0; } }

/* ---- controls ---- */
.btn { display: inline-flex; align-items: center; justify-content: center; min-block-size: 2.75rem; padding: var(--u) calc(var(--u) * 2.5);
       border: 1.5px solid var(--ink); border-radius: .75rem; background: var(--paper); color: var(--ink); font-weight: 500; text-decoration: none; cursor: pointer; }
.btn.primary { background: var(--ink); color: #fff; }
.btn:hover { background: var(--sky-soft); }
.btn.primary:hover { background: #2b2b2b; }
.btns { display: flex; flex-wrap: wrap; gap: var(--u); }
.seg { display: inline-flex; flex-wrap: wrap; gap: 2px; padding: 2px; border-radius: .875rem; background: var(--mist); }
.seg.col { display: flex; flex-direction: column; }
.seg button { min-block-size: 2.75rem; padding: var(--u) calc(var(--u) * 2); border: 0; border-radius: .75rem; background: transparent; cursor: pointer; text-align: start; }
.seg button:hover { background: var(--grey-soft); }
.seg button[aria-pressed="true"] { background: var(--ink); color: #fff; }
.ctl { display: flex; flex-direction: column; gap: var(--u); }
.ctl > span, .ctl > h3 { font-size: .9375rem; font-weight: 600; }
.ctl > .seg { align-self: flex-start; max-inline-size: 100%; }
.ctl > .seg.col { align-self: stretch; }
@media (min-width: 64rem) { .narrow-only { display: none; } }

/* ---- the opening of each part: its number, its question, its score ---- */
.opener { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: start; gap: calc(var(--u) * 3); }
.opener.plain { grid-template-columns: minmax(0, 1fr) auto; }
.no { display: grid; place-items: center; inline-size: 3.5rem; block-size: 3.5rem; border-radius: .75rem; background: var(--ink); color: var(--paper);
      font-family: var(--serif); font-size: 2rem; line-height: 1; }
.ttl { display: flex; flex-direction: column; gap: var(--u); }
.lede { max-inline-size: 42rem; font-size: 1.125rem; line-height: 1.5; }
.lede.big { max-inline-size: 46rem; font-size: clamp(1.25rem, 1.1rem + .6vw, 1.5rem); line-height: 1.4; }
.scorechip { display: grid; justify-items: end; gap: var(--u); }
.scorechip .num { font-size: 3rem; font-weight: 600; line-height: 1; }
.scorechip .num small { margin-inline-start: .25rem; color: var(--muted); font-size: 1rem; font-weight: 400; }
.band { display: inline-flex; align-items: center; gap: var(--u); font-weight: 600; white-space: nowrap; }
.pips { display: inline-flex; gap: 3px; }
.pips i { inline-size: .4375rem; block-size: .875rem; border-radius: 2px; background: var(--grey-soft); }
.pips i.on { background: var(--ink); }
.low .pips i.on { background: var(--coral); }
@media (max-width: 40rem) {
  .opener { grid-template-columns: auto minmax(0, 1fr); }
  .opener.plain { grid-template-columns: minmax(0, 1fr); }
  .scorechip { grid-column: 1 / -1; display: flex; align-items: baseline; gap: calc(var(--u) * 2); }
}

/* ---- "how to read this part": one field of blue, with the cat that watches ---- */
.howto { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: calc(var(--u) * 2); padding: calc(var(--u) * 3); border-radius: var(--r); background: var(--sky-soft); }
.howto .cat { inline-size: 2.5rem; block-size: 2.5rem; }
.howto .txt { display: flex; flex-direction: column; gap: var(--u); max-inline-size: 44rem; }
.howto h3 { font-size: 1rem; }

/* ---- things that open ---- */
summary { display: flex; align-items: center; gap: var(--u); min-block-size: 2.75rem; cursor: pointer; list-style: none; font-weight: 600; }
summary::-webkit-details-marker { display: none; }
summary::before { content: ""; flex: none; inline-size: .5rem; block-size: .5rem; margin-inline: .25rem .375rem; border-inline-end: 2px solid currentColor; border-block-end: 2px solid currentColor;
                  transform: rotate(-45deg); transition: transform .2s var(--ease); }
details[open] > summary::before { transform: rotate(45deg); }
details::details-content { block-size: 0; overflow: clip; transition: block-size .28s var(--ease), content-visibility .28s allow-discrete; }
details[open]::details-content { block-size: auto; }
.more > summary { padding-inline: calc(var(--u) * 2); border-radius: .75rem; background: var(--mist); }
.more > summary:hover { background: var(--grey-soft); }
.more > .in { display: flex; flex-direction: column; gap: calc(var(--u) * 4); padding-block-start: calc(var(--u) * 4); }
.calc > summary { min-block-size: 2.75rem; font-weight: 500; }
.calc > .in { display: flex; flex-direction: column; gap: var(--u); padding-block-start: var(--u); }
.next { font-weight: 500; }
.next a { display: inline-flex; align-items: center; min-block-size: 2.75rem; }

/* ---- tables: a blue band for the head, a hairline between rows, no frame ---- */
/* position: the hidden words for screen readers inside a wide table must not widen the page */
.table-wrapper { position: relative; max-inline-size: 100%; overflow-x: auto; }
table.data { inline-size: 100%; border-collapse: collapse; font-size: .9375rem; font-variant-numeric: tabular-nums; }
table.data caption { padding-block-end: calc(var(--u) * 2); font-size: 1.125rem; font-weight: 600; line-height: 1.4; text-align: start; }
table.data :is(th, td) { min-inline-size: 7rem; padding: calc(var(--u) * 1.5) calc(var(--u) * 2); border-block-end: 1px solid var(--line); text-align: start; vertical-align: top; }
table.data thead th { background: var(--sky-soft); border-block-end: 0; font-weight: 600; white-space: nowrap; }
table.data thead th:first-child { border-start-start-radius: .5rem; border-end-start-radius: .5rem; }
table.data thead th:last-child { border-start-end-radius: .5rem; border-end-end-radius: .5rem; }
table.data tbody tr:last-child > * { border-block-end: 0; }
table.data tbody th { font-weight: 600; }
.mark { display: inline-block; inline-size: .625rem; block-size: .625rem; margin-inline-end: .375rem; border-radius: 50%; }
.mark-good { background: var(--ink); }
.mark-unstable { box-shadow: inset 0 0 0 3px var(--coral); }
.mark-weak { background: var(--coral); }
.mark-none { box-shadow: inset 0 0 0 1.5px var(--grey); }
ul.plain { display: flex; flex-direction: column; gap: var(--u); padding-inline-start: 1.25rem; list-style: disc; max-inline-size: 44rem; }
.obs { display: block; padding: calc(var(--u) * 1.5) calc(var(--u) * 2); border-radius: .5rem; background: var(--paper); font: inherit; font-size: .9375rem; overflow-wrap: anywhere; white-space: pre-wrap; }
.field.plain .obs { background: var(--paper); }
.row .obs { background: var(--mist); }

/* ---- the four steps, standing in a row ---- */
.steps { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--u); }
.step { position: relative; display: flex; flex-direction: column; gap: var(--u); min-block-size: 100%; padding: calc(var(--u) * 3); border-radius: var(--r); background: var(--sky-soft); color: inherit; text-decoration: none; }
a.step:hover { background: var(--sky); }
.step .k { display: flex; align-items: center; gap: var(--u); font-family: var(--serif); font-size: 1.5rem; line-height: 1.2; }
.step .k i { display: grid; place-items: center; inline-size: 1.75rem; block-size: 1.75rem; border-radius: 50%; background: var(--ink); color: #fff; font: 600 .875rem/1 var(--sans); }
.step .s { margin-block-start: auto; padding-block-start: var(--u); font-weight: 600; }
.step.off { background: var(--mist); color: var(--muted); }
.step.off .k i { background: var(--grey); }
.step .tagline { font-size: .875rem; font-weight: 600; }
@media (max-width: 52rem) { .steps { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 30rem) { .steps { grid-template-columns: minmax(0, 1fr); } }

/* ---- the score: a dial in four parts, and the same four as bars beside it ---- */
.scoreblock { display: grid; grid-template-columns: minmax(15rem, 19rem) minmax(0, 1fr); align-items: center; gap: calc(var(--u) * 6); }
@media (max-width: 52rem) { .scoreblock { grid-template-columns: minmax(0, 1fr); } .dial { max-inline-size: 19rem; margin-inline: auto; } }
.dial { position: relative; inline-size: 100%; }
.dial svg { display: block; inline-size: 100%; block-size: auto; overflow: visible; }
.dial .track { fill: none; stroke: var(--sky); stroke-width: 20; }
.dial .fill { fill: none; stroke: var(--ink); stroke-width: 20; transition: stroke-width .2s var(--ease); }
.dial .low .fill { stroke: var(--coral); }
.dial .none .track { stroke: var(--grey-soft); }
.dial .hit { fill: none; stroke: transparent; stroke-width: 44; }
.dial a { cursor: pointer; }
.dial .badge circle { fill: var(--ink); }
.dial .badge text { fill: #fff; font: 600 13px var(--sans); text-anchor: middle; dominant-baseline: central; }
.dial-center { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; gap: .25rem; text-align: center; pointer-events: none; }
.dial-center .num { font-size: 4.25rem; font-weight: 600; line-height: 1; }
.dial-center .of { color: var(--muted); font-size: .875rem; }
@media (prefers-reduced-motion: no-preference) {
  .dial .fill { animation: draw .9s var(--ease) both; }
  @keyframes draw { from { stroke-dasharray: 0 100; } }
}
.meters { display: flex; flex-direction: column; gap: var(--u); }
.meter { display: grid; grid-template-columns: 1.75rem minmax(0, 1.4fr) minmax(4rem, 1fr) 2.25rem minmax(6.5rem, auto); align-items: center; gap: calc(var(--u) * 2);
         min-block-size: 3.25rem; padding-inline: var(--u); border-radius: .5rem; color: inherit; text-decoration: none; }
a.meter:hover, .meter.hot { background: var(--sky-soft); }
.meter .n { display: grid; place-items: center; inline-size: 1.75rem; block-size: 1.75rem; border-radius: 50%; background: var(--ink); color: #fff; font-size: .8125rem; font-weight: 600; }
.meter .nm { display: flex; flex-direction: column; line-height: 1.3; }
.meter .nm b { font-weight: 600; }
.meter .nm span { color: var(--muted); font-size: .875rem; }
.meter .v { font-weight: 600; font-variant-numeric: tabular-nums; text-align: end; }
.bar { display: block; block-size: .75rem; border-radius: 0 4px 4px 0; background: var(--sky); }
.bar i { display: block; block-size: 100%; border-radius: 0 4px 4px 0; background: var(--ink); }
.low .bar i { background: var(--coral); }
.bar.none { background: var(--grey-soft); }
@media (max-width: 40rem) { .meter { grid-template-columns: 1.75rem minmax(0, 1fr) 2.25rem; row-gap: var(--u); padding-block: var(--u); } .meter .bar { grid-column: 2 / -1; grid-row: 2; } .meter .band { grid-column: 2 / -1; grid-row: 3; } .meter .v { grid-row: 1; grid-column: 3; } }
.dialwrap:has(a.arc:hover) a.arc:not(:hover), .dialwrap.linked a.arc:not(.hot) { opacity: .3; }
.dial a.arc { transition: opacity .2s; }
.dial a.arc:hover .fill, .dial a.arc.hot .fill { stroke-width: 26; }

/* ---- charts ---- */
figure { display: flex; flex-direction: column; gap: calc(var(--u) * 2); }
figcaption { display: flex; flex-direction: column; gap: .25rem; }
figcaption b { font-size: 1.125rem; font-weight: 600; line-height: 1.4; }
figcaption span { color: var(--muted); font-size: .9375rem; }
.legend { display: flex; flex-wrap: wrap; gap: var(--u) calc(var(--u) * 3); color: var(--muted); font-size: .875rem; }
.legend span { display: inline-flex; align-items: center; gap: .375rem; }
.sw { display: inline-block; inline-size: .875rem; block-size: .875rem; border-radius: 3px; }
.dim { opacity: .3; }
[data-ai], .dot { transition: opacity .2s; }

.bars { display: flex; flex-direction: column; gap: .25rem; }
.barrow { display: grid; grid-template-columns: minmax(5.5rem, 7.5rem) minmax(0, 1fr) minmax(8.5rem, auto); align-items: center; gap: calc(var(--u) * 2);
          min-block-size: 2.75rem; padding: 0 var(--u); border: 0; border-radius: .5rem; background: none; text-align: start; cursor: pointer; }
.barrow:hover, .barrow[aria-pressed="true"] { background: var(--sky-soft); }
.barrow .nm { font-weight: 600; }
.barrow .val { font-variant-numeric: tabular-nums; text-align: end; white-space: nowrap; }
.barrow .val b { font-weight: 600; }
.barrow .bar { block-size: 1rem; background: var(--sky-soft); }
.barrow:hover .bar, .barrow[aria-pressed="true"] .bar { background: var(--sky); }
@media (max-width: 34rem) { .barrow { grid-template-columns: minmax(0, 1fr) auto; padding-block: var(--u); } .barrow .bar { grid-column: 1 / -1; grid-row: 2; } }

.heatpair { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 21rem), 1fr)); gap: calc(var(--u) * 4); }
table.heat { inline-size: 100%; border-collapse: separate; border-spacing: 2px; table-layout: fixed; font-size: .9375rem; font-variant-numeric: tabular-nums; }
table.heat caption { padding-block-end: var(--u); font-weight: 600; text-align: start; }
table.heat th { padding: 0 .25rem; font-size: .8125rem; font-weight: 500; line-height: 1.25; }
table.heat thead th { block-size: 2.75rem; vertical-align: bottom; padding-block-end: .25rem; }
table.heat tbody th { text-align: start; padding-inline-end: var(--u); text-wrap: balance; }
table.heat col.k { inline-size: 31%; }
table.heat td { block-size: 2.75rem; border-radius: .375rem; text-align: center; font-weight: 600; cursor: default; }
.h0 { background: var(--sky-soft); } .h1 { background: var(--sky); } .h2 { background: var(--sky-mid); } .h3 { background: var(--sky-deep); color: #fff; }
.hx { background: var(--paper); box-shadow: inset 0 0 0 1px var(--line); color: var(--muted); font-weight: 400 !important; }
.colbtn { inline-size: 100%; min-block-size: 2.5rem; padding: 0; border: 0; border-radius: .375rem; background: none; font-size: .8125rem; font-weight: 600; cursor: pointer; }
.colbtn:hover, .colbtn[aria-pressed="true"] { background: var(--sky-soft); }
.colbtn { overflow-wrap: normal; white-space: nowrap; }
/* where the squares get narrow, the names of the AIs stand upright */
@media (max-width: 34rem) {
  table.heat thead th { block-size: 5.5rem; padding: 0 0 .25rem; }
  /* physical sizes here: in upright writing the logical ones swap round */
  .colbtn { width: 100%; min-width: 0; height: 5rem; min-height: 0; min-inline-size: 0; min-block-size: 0; padding: .375rem 0; writing-mode: vertical-rl; rotate: 180deg; }
  table.heat col.k { inline-size: 33%; }
  table.heat { font-size: .875rem; }
  table.heat tbody th { font-size: .75rem; overflow-wrap: normal; hyphens: auto; }
}

table.grid { inline-size: 100%; border-collapse: collapse; font-size: .9375rem; font-variant-numeric: tabular-nums; }
table.grid :is(th, td) { padding: calc(var(--u) * 1.5) var(--u); border-block-end: 1px solid var(--line); text-align: start; vertical-align: middle; }
table.grid thead th { border-block-end: 0; background: var(--sky-soft); font-size: .875rem; font-weight: 600; }
table.grid thead th:first-child { border-start-start-radius: .5rem; border-end-start-radius: .5rem; }
table.grid thead th:last-child { border-start-end-radius: .5rem; border-end-end-radius: .5rem; }
table.grid tbody tr:last-child > * { border-block-end: 0; }
table.grid tbody th { font-weight: 600; white-space: nowrap; }
table.grid tr.you th, table.grid tr.you .mini b { font-weight: 700; }
table.grid tr.rival .bar i { background: var(--grey); }
table.grid tfoot :is(th, td) { border-block-end: 0; border-block-start: 1.5px solid var(--ink); font-weight: 600; }
.mini { display: grid; grid-template-columns: minmax(2rem, 1fr) 2.25rem; align-items: center; gap: var(--u); min-inline-size: 5.5rem; }
.mini .bar { block-size: .5rem; }
.mini b { font-weight: 500; text-align: end; }
.rowbtn { min-block-size: 2.5rem; padding: 0 var(--u); margin-inline-start: calc(var(--u) * -1); border: 0; border-radius: .375rem; background: none; font-weight: 600; cursor: pointer; }
.rowbtn:hover, .rowbtn[aria-pressed="true"] { background: var(--sky-soft); }

.tone { display: flex; flex-direction: column; gap: .25rem; }
.tonerow { display: grid; grid-template-columns: minmax(5.5rem, 7.5rem) minmax(0, 1fr) minmax(0, 1fr) minmax(9rem, auto); align-items: center; column-gap: 0; min-block-size: 2.75rem; padding-inline: var(--u); }
.tonerow .nm { font-weight: 600; }
.tonerow .l, .tonerow .r { display: flex; gap: 2px; block-size: 1rem; }
.tonerow .l { justify-content: flex-end; padding-inline-end: 1px; }
.tonerow .r { padding-inline-start: 1px; }
.tonerow i { display: block; block-size: 100%; }
.t-neg { background: var(--coral); border-radius: 4px 0 0 4px; } .t-neu { background: var(--grey-soft); } .t-pos { background: var(--sky-deep); border-radius: 0 4px 4px 0; }
.tonerow .val { padding-inline-start: calc(var(--u) * 2); color: var(--muted); font-size: .875rem; font-variant-numeric: tabular-nums; text-align: end; white-space: nowrap; }
@media (max-width: 34rem) { .tonerow { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); row-gap: .25rem; padding-block: var(--u); } .tonerow .nm { grid-column: 1 / -1; } .tonerow .val { grid-column: 1 / -1; text-align: start; padding: 0; } }

/* ---- one field for each kind of question: what it is, one of the questions, a square per AI ---- */
.zones { display: flex; flex-direction: column; gap: calc(var(--u) * 3); }
.zgroup { display: flex; flex-direction: column; gap: var(--u); }
.zg { font-weight: 600; }
.zone { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); align-items: center; gap: calc(var(--u) * 3);
        padding: calc(var(--u) * 2) calc(var(--u) * 3); border-radius: var(--r); background: var(--mist); }
.zhead { display: flex; flex-direction: column; gap: .25rem; }
.zhead b { font-size: 1.125rem; font-weight: 600; line-height: 1.4; }
.zhead .sample { display: flex; gap: var(--u); align-items: baseline; }
.zhead .sample .sub { flex: none; }
.zone table.heat col.k { inline-size: 40%; }
.zone table.heat tbody th { font-weight: 500; }
.zone table.heat thead th { block-size: 2rem; }
.zone .hx { background: var(--paper); }
@media (max-width: 52rem) { .zone { grid-template-columns: minmax(0, 1fr); gap: calc(var(--u) * 2); } }

/* ---- measuring again: four steps in a row, each with what to do next ---- */
.flow .k { font-size: 1.25rem; }
.flow .step { background: var(--mist); }
.flow .btn { inline-size: 100%; text-align: center; }
.flow input[type="date"] { min-block-size: 2.75rem; padding: var(--u) calc(var(--u) * 1.5); border: 1.5px solid var(--ink); border-radius: .75rem; background: var(--paper); font: inherit; color: inherit; }
.flow [data-wait-out] { font-weight: 600; }

/* ---- the 29 checks: one named button each, grouped by question; the chosen one opens under its group ---- */
.checkmap .hint { display: flex; align-items: center; gap: var(--u); color: var(--ink); font-size: 1rem; font-weight: 500; }
.checkmap .hint svg { flex: none; inline-size: 1.25rem; block-size: 1.25rem; }
.checkgroups { display: flex; flex-direction: column; gap: calc(var(--u) * 4); }
.checkgroup { display: flex; flex-direction: column; gap: var(--u); }
.checkgroup > .q { display: flex; flex-wrap: wrap; align-items: center; gap: var(--u); font-weight: 600; line-height: 1.3; }
.checkgroup > .q i { display: grid; place-items: center; flex: none; inline-size: 1.5rem; block-size: 1.5rem; border-radius: 50%; background: var(--ink); color: #fff; font: 600 .8125rem/1 var(--sans); }
.checkgroup > .q .tally { color: var(--muted); font-size: .9375rem; font-weight: 400; margin-inline-start: var(--u); }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 13rem), 1fr)); gap: var(--u); }
.tile { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: var(--u); min-block-size: 3rem; padding: var(--u) calc(var(--u) * 1.5);
        border: 1.5px solid var(--grey-soft); border-radius: .75rem; background: var(--paper); color: var(--ink); font: inherit; font-size: .9375rem; line-height: 1.3; text-align: start; cursor: pointer; transition: border-color .15s, background .15s; }
.tile::after { content: ""; inline-size: .4375rem; block-size: .4375rem; border-inline-end: 2px solid var(--grey); border-block-end: 2px solid var(--grey); transform: translateY(-2px) rotate(45deg); transition: transform .2s var(--ease); }
.tile:hover { border-color: var(--ink); background: var(--sky-soft); }
.tile[data-kind="review"], .tile[data-kind="crit"] { border-color: var(--coral); background: var(--coral-soft); }
.tile[aria-expanded="true"] { border-color: var(--ink); background: var(--ink); color: #fff; }
.tile[aria-expanded="true"]::after { border-color: #fff; transform: translateY(2px) rotate(-135deg); }
.tile[aria-expanded="true"] .g-passed { background: #fff; }
.picked:empty { display: none; }
.pickcard { display: flex; flex-direction: column; gap: calc(var(--u) * 2); }
.pickcard[hidden] { display: none; }
.pc-top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--u) calc(var(--u) * 2); }
.pc-what { font-size: 1.25rem; line-height: 1.4; }
.pc-what b { font-weight: 600; }
.rid { margin-inline-end: var(--u); color: var(--muted); font-size: .8125rem; font-weight: 400; }
.pc-top .rid { margin: 0; }
.orig { display: flex; flex-direction: column; gap: .25rem; margin-block-start: var(--u); }
table.noted .what { display: block; color: var(--muted); font-size: .875rem; font-weight: 400; }
table.noted th { inline-size: 42%; }
.dots { display: flex; flex-wrap: wrap; gap: var(--u); }
.pill { display: inline-flex; align-items: center; gap: .375rem; min-block-size: 2rem; padding: .25rem .75rem; border: 1px solid var(--line); border-radius: 999px; font-size: .875rem; }
.pill.off { border-color: var(--coral); background: var(--coral-soft); }
.g { display: inline-block; flex: none; inline-size: .875rem; block-size: .875rem; border-radius: 50%; }
.g-passed { background: var(--ink); }
.g-review { box-shadow: inset 0 0 0 3px var(--coral); }
.g-crit { inline-size: .75rem; block-size: .75rem; border-radius: 2px; background: var(--coral); transform: rotate(45deg); }
.g-unable { box-shadow: inset 0 0 0 1.5px var(--grey); }
.g-na { block-size: 2px; border-radius: 1px; background: var(--grey); }
.chip { display: inline-flex; align-items: center; gap: var(--u); font-weight: 500; white-space: nowrap; }

/* ---- which crawlers are let in: one mark per crawler ---- */
.crawl { display: flex; flex-direction: column; gap: .25rem; }
.crawlrow { display: grid; grid-template-columns: minmax(9rem, 14rem) minmax(0, 1fr) auto; align-items: center; gap: calc(var(--u) * 2); min-block-size: 2.75rem; padding-inline: var(--u); }
.crawlrow .nm { font-weight: 600; }
.crawlrow .val { color: var(--muted); font-size: .875rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
@media (max-width: 34rem) { .crawlrow { grid-template-columns: minmax(0, 1fr); gap: 0; padding-block: var(--u); } }

/* ---- one check, one row that opens ---- */
.rows { display: flex; flex-direction: column; }
.row { border-block-end: 1px solid var(--line); }
.rows > .row:last-child, .rows > .rest:last-child .row:last-child { border-block-end: 0; }
.row > summary { display: grid; grid-template-columns: auto minmax(0, 1.2fr) minmax(0, 1.4fr) minmax(11rem, auto); gap: calc(var(--u) * 2); min-block-size: 3.25rem; padding-inline: var(--u); border-radius: .5rem; font-weight: 400; }
.row > summary:hover { background: var(--sky-soft); }
.row .nm { font-weight: 600; }
.row .rid { margin-inline-end: var(--u); color: var(--muted); font-size: .8125rem; font-weight: 400; }
.row .ev { display: flex; flex-direction: column; gap: calc(var(--u) * 2); padding: var(--u) var(--u) calc(var(--u) * 3) calc(var(--u) * 4); }
.row:target > summary { background: var(--sky-soft); }
@media (max-width: 46rem) { .row > summary { grid-template-columns: auto minmax(0, 1fr); row-gap: .25rem; padding-block: var(--u); } .row > summary > :nth-child(n+2) { grid-column: 2; } }
dl.kv { display: grid; grid-template-columns: minmax(8rem, 11rem) minmax(0, 1fr); gap: var(--u) calc(var(--u) * 2); }
dl.kv dt { color: var(--muted); font-size: .9375rem; }
@media (max-width: 34rem) { dl.kv { grid-template-columns: minmax(0, 1fr); } dl.kv dd { margin-block-end: var(--u); } }
.rest > summary { padding-inline: var(--u); font-weight: 500; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: calc(var(--u) * 3); }
.facts dt { font-weight: 600; }

/* ---- one change, one card that opens ---- */
.cards { display: flex; flex-direction: column; gap: var(--u); }
.adv { border-radius: var(--r); background: var(--sky-soft); }
.adv > summary { align-items: start; padding: calc(var(--u) * 2) calc(var(--u) * 3); font-weight: 400; }
.adv > summary::before { margin-block-start: .625rem; }
.adv .head { display: flex; flex-direction: column; gap: var(--u); }
.adv .t { font-weight: 600; }
.tags { display: flex; flex-wrap: wrap; gap: var(--u); }
.tag { display: inline-flex; align-items: center; gap: .375rem; padding: .125rem .625rem; border-radius: 999px; background: var(--paper); font-size: .8125rem; line-height: 1.5; }
.tag.try { background: var(--coral-soft); }
.adv .in { display: flex; flex-direction: column; gap: calc(var(--u) * 2); padding: 0 calc(var(--u) * 3) calc(var(--u) * 3) calc(var(--u) * 5.25); }
.adv[hidden] { display: none; }
table.who { inline-size: auto; max-inline-size: 100%; }
table.who :is(th, td) { padding: var(--u) calc(var(--u) * 1.5); }
table.who td { text-align: center; }
table.who thead th { background: var(--paper); font-weight: 500; }
.picks { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr)); gap: var(--u); counter-reset: pick; }
.pick { display: flex; flex-direction: column; gap: var(--u); padding: calc(var(--u) * 3); border-radius: var(--r); background: var(--mist); color: inherit; text-decoration: none; counter-increment: pick; }
.pick::before { content: counter(pick); display: grid; place-items: center; inline-size: 1.75rem; block-size: 1.75rem; border-radius: 50%; background: var(--ink); color: #fff; font-size: .8125rem; font-weight: 600; }
.pick:hover { background: var(--grey-soft); }
.pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr)); gap: calc(var(--u) * 2); }

/* ---- a part's summary sentence, drawn: squares out of 100, or one square per check ---- */
.sumchart { display: flex; flex-direction: column; gap: calc(var(--u) * 2); }
.waffles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); gap: var(--u); }
.waffle { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: calc(var(--u) * 3); padding: calc(var(--u) * 3); border-radius: var(--r); background: var(--mist); }
.waffle svg { inline-size: 7.5rem; block-size: 7.5rem; }
.waffle .on { fill: var(--ink); } .waffle.low .on { fill: var(--coral); } .waffle .off { fill: var(--grey-soft); }
.waffle p { display: flex; flex-direction: column; gap: .25rem; }
.waffle .num { font-size: 3rem; font-weight: 600; line-height: 1; }
.waffle .num small { margin-inline-start: .25rem; font-size: 1rem; font-weight: 400; color: var(--muted); }
.strip { display: flex; flex-wrap: wrap; gap: 4px; }
.strip i { inline-size: 1.25rem; block-size: 1.75rem; border-radius: 4px; background: var(--ink); }
.strip i.review { background: var(--coral-soft); box-shadow: inset 0 0 0 2px var(--coral); }
.strip i.crit { background: var(--coral); }
.strip i.na { background: var(--grey-soft); }
.strip i.unable { background: var(--paper); box-shadow: inset 0 0 0 1.5px var(--grey); }
.strip i.card { inline-size: 2rem; block-size: 2.75rem; }
.strip i.card.both { background: linear-gradient(135deg, var(--ink) 50%, var(--sky-deep) 50%); }
.strip i.card.site { background: var(--sky-deep); }
.legend .sw.k-ink { background: var(--ink); } .legend .sw.k-both { background: linear-gradient(135deg, var(--ink) 50%, var(--sky-deep) 50%); } .legend .sw.k-site { background: var(--sky-deep); }
.legend .sw.k-review { background: var(--coral-soft); box-shadow: inset 0 0 0 2px var(--coral); } .legend .sw.k-crit { background: var(--coral); }
.legend .sw.k-na { background: var(--grey-soft); } .legend .sw.k-unable { box-shadow: inset 0 0 0 1.5px var(--grey); }
.whoq { display: flex; flex-wrap: wrap; gap: var(--u); }

/* ---- what to change: the card's four blocks ---- */
.blk { display: flex; flex-direction: column; gap: var(--u); padding: calc(var(--u) * 3); border-radius: .75rem; background: var(--paper); }
.blk > h3 { font-size: 1.0625rem; }
.blk h4 { margin-block-start: var(--u); }
ol.do { display: flex; flex-direction: column; gap: var(--u); margin: 0; padding: 0; list-style: none; counter-reset: do; max-inline-size: 46rem; }
ol.do > li { display: grid; grid-template-columns: 1.75rem minmax(0, 1fr); gap: var(--u); counter-increment: do; }
ol.do > li::before { content: counter(do); display: grid; place-items: center; inline-size: 1.5rem; block-size: 1.5rem; margin-block-start: .0625rem; border-radius: 50%; background: var(--ink); color: #fff; font-size: .8125rem; font-weight: 600; }
.src { margin: 0; padding: var(--u) 0; border-radius: .5rem; background: var(--mist); font: .8125rem/1.5 ui-monospace, "Cascadia Mono", Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
.src .line { display: block; padding-inline: calc(var(--u) * 2); }
.src .line.hit { background: var(--coral-soft); }
.src .ln { display: inline-block; min-inline-size: 4ch; margin-inline-end: calc(var(--u) * 2); color: var(--muted); text-align: end; user-select: none; }
.code { display: flex; flex-direction: column; gap: var(--u); }
.code pre { margin: 0; max-block-size: 18rem; overflow: auto; padding: calc(var(--u) * 2); border-radius: .5rem; background: var(--mist); font: .8125rem/1.5 ui-monospace, "Cascadia Mono", Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
.refs { display: flex; flex-direction: column; gap: calc(var(--u) * 2); }
.ref { display: flex; flex-direction: column; gap: .25rem; max-inline-size: 46rem; }
.ref .who { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--u); }
.ref .who b { font-weight: 600; }
.verdict { padding: 0 .5rem; border-radius: 999px; background: var(--sky-soft); font-size: .8125rem; }
.verdict.other { background: var(--coral-soft); }
.sites { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .25rem calc(var(--u) * 2); max-inline-size: 46rem; }
.sites a, .sites span:first-child { overflow-wrap: anywhere; }
.sites .n { color: var(--muted); font-size: .875rem; white-space: nowrap; font-variant-numeric: tabular-nums; }
table.from { inline-size: 100%; border-collapse: separate; border-spacing: 2px; table-layout: fixed; font-size: .875rem; font-variant-numeric: tabular-nums; }
table.from th { padding: .25rem; font-weight: 500; line-height: 1.25; }
table.from tbody th { text-align: start; }
table.from col.k { inline-size: 24%; }
table.from td { block-size: 2.5rem; border-radius: .375rem; background: var(--mist); text-align: center; }
table.from td.hit { background: var(--coral); font-weight: 600; }
.legend .sw.k-hit { background: var(--coral); } .legend .sw.k-rest { background: var(--mist); box-shadow: inset 0 0 0 1px var(--line); }
table.matrix td .chip { font-weight: 400; font-size: .875rem; }
table.matrix tbody th { font-weight: 500; overflow-wrap: anywhere; }
table.matrix thead th { vertical-align: top; white-space: normal; }
table.matrix thead th span { display: block; color: var(--muted); font-size: .8125rem; font-weight: 400; }
/* on a phone the card gives its width to its content, and the names in the small table stay whole */
@media (max-width: 34rem) {
  .adv > summary { padding-inline: calc(var(--u) * 2); }
  .adv .in { padding: 0 var(--u) var(--u); }
  .blk { padding: calc(var(--u) * 2) calc(var(--u) * 1.5); }
  table.from { font-size: .8125rem; }
  table.from col.k { inline-size: 27%; }
  table.from th { overflow-wrap: normal; }
  table.from tbody th { padding-inline: 0; font-size: .75rem; white-space: nowrap; }
  table.from td.sub { font-size: .6875rem; white-space: nowrap; }
}

/* ---- before and after: two pages side by side, blue for before and coral for after (no good or bad) ---- */
.pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr)); gap: calc(var(--u) * 2); }
.side { display: flex; flex-direction: column; gap: var(--u); padding: calc(var(--u) * 3); border-radius: var(--r); background: var(--sky-soft); }
.side.after { background: var(--coral-soft); }
.side h3 { font-family: var(--serif); font-weight: 400; font-size: 1.5rem; }
.side table { inline-size: 100%; border-collapse: collapse; font-size: .875rem; }
.side th, .side td { padding: var(--u) var(--u) var(--u) 0; border-block-end: 1px solid rgb(0 0 0 / .18); text-align: start; vertical-align: top; }
.side .unit { display: block; color: var(--muted); font-size: .8125rem; font-weight: 400; }

/* ---- what a mark says when you point at it ---- */
.tip { position: fixed; z-index: 50; max-inline-size: 19rem; padding: var(--u) calc(var(--u) * 1.5); border-radius: .5rem; background: var(--ink); color: #fff; font-size: .875rem; line-height: 1.4;
       opacity: 0; visibility: hidden; transition: opacity .12s; }
.tip.on { opacity: 1; visibility: visible; }

/* ---- "conclusions only": the openings stay, the rest steps back ---- */
[data-mode="brief"] .d2 { display: none; }

@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition: none !important; animation: none !important; } }
@media (forced-colors: active) {
  .field, .howto, .adv, .step, .pick, .more > summary, .watch { border: 1px solid CanvasText; }
  .g, .mark, .pips i, .bar, .bar i, table.heat td, .tonerow i, .node, .no, .waffle rect, .strip i, table.from td, .sw { forced-color-adjust: none; }
}
@media print {
  .rail, .skip, .ctl, .btns, .tip, .next { display: none !important; }
  .shell { display: block; }
  main { gap: calc(var(--u) * 8); padding: 0; }
  details::details-content { block-size: auto; content-visibility: visible; }
  .sec, figure, .adv, tr, .row { break-inside: avoid-page; }
  h2, h3, summary { break-after: avoid; }
  .field, .howto, .adv, .step, .pick, .bar, .bar i, table.heat td, thead th, .g, .mark, .no, .pips i, .tonerow i, .waffle, .waffle rect, .strip i, table.from td, .sw, .tile { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  [data-mode="brief"] .d2 { display: revert; }
}
"""

JS = r"""
(() => {
  const d = document, root = d.documentElement, body = d.body;
  root.classList.add('js');
  const $$ = (q, el = d) => [...el.querySelectorAll(q)];

  // open whatever holds the place a link points at, before the browser scrolls to it
  const reveal = id => { let n = id && d.getElementById(id); const hit = n; while (n) { if (n.tagName === 'DETAILS') n.open = true; n = n.parentElement; } return hit; };
  d.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]');
    if (a && !a.matches('.tile[data-pick]')) reveal(decodeURIComponent(a.hash.slice(1)));
  });

  // the checks: the button that is clicked opens its result under its group; clicking it again closes it
  $$('.checkmap').forEach(map => {
    const cards = $$('.pickcard', map), tiles = $$('.tile[data-pick]', map);
    tiles.forEach(tile => tile.addEventListener('click', e => {
      e.preventDefault();
      const open = tile.getAttribute('aria-expanded') !== 'true';
      tiles.forEach(x => x.setAttribute('aria-expanded', String(open && x === tile)));
      cards.forEach(c => { c.hidden = !open || c.dataset.check !== tile.dataset.pick; });
    }));
  });
  addEventListener('hashchange', () => reveal(decodeURIComponent(location.hash.slice(1))));
  reveal(decodeURIComponent(location.hash.slice(1)));

  // the route: which part is on screen, which are behind you
  // text only, never markup: the same script runs under a policy that refuses HTML strings (Web Lite)
  const links = $$('.route a'), here = d.querySelector('[data-here]');
  const say = (i, name) => {
    const count = d.createElement('span'), what = d.createElement('b');
    count.textContent = (i + 1) + ' / ' + links.length; what.textContent = name;
    here.replaceChildren(count, ' ', what);
  };
  const setCurrent = id => {
    let before = true;
    links.forEach((a, i) => {
      const on = a.hash === '#' + id;
      if (on) before = false;
      a.setAttribute('aria-current', on ? 'true' : 'false');
      a.parentElement.classList.toggle('done', before);
      if (on && here) say(i, a.dataset.name);
    });
  };
  const spy = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && setCurrent(e.target.id)), { rootMargin: '-40% 0px -55% 0px' });
  links.forEach(a => { const s = d.getElementById(a.hash.slice(1)); s && spy.observe(s); });
  if (links[0]) setCurrent(links[0].hash.slice(1));

  // on a narrow screen the route folds into one line at the top
  const box = d.querySelector('.route-box'), narrow = matchMedia('(max-width: 63.99rem)');
  if (box) {
    const fit = () => { box.open = !narrow.matches; box.querySelector('summary').tabIndex = narrow.matches ? 0 : -1; };
    fit(); narrow.addEventListener('change', fit);
    box.querySelector('summary').addEventListener('click', e => { if (!narrow.matches) e.preventDefault(); });
    box.addEventListener('click', e => { if (narrow.matches && e.target.closest('.route a')) box.open = false; });
    d.addEventListener('keydown', e => { if (e.key === 'Escape' && narrow.matches && box.open) { box.open = false; box.querySelector('summary').focus(); } });
  }

  // the dial and the bars beside it light up together
  $$('[data-link]').forEach(el => {
    const wrap = el.closest('.dialwrap'), mates = () => $$('[data-link="' + el.dataset.link + '"]', wrap);
    const on = () => { wrap.classList.add('linked'); mates().forEach(m => m.classList.add('hot')); };
    const off = () => { wrap.classList.remove('linked'); mates().forEach(m => m.classList.remove('hot')); };
    el.addEventListener('pointerenter', on); el.addEventListener('pointerleave', off);
    el.addEventListener('focus', on); el.addEventListener('blur', off);
  });

  // filters: the kinds of check on the map, the steps on the cards
  $$('[data-filter]').forEach(group => {
    const scope = d.querySelector(group.dataset.filter);
    $$('button', group).forEach(b => b.addEventListener('click', () => {
      const want = b.dataset.want;
      $$('button', group).forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      $$('[data-kind]', scope).forEach(el => {
        const hit = !want || el.dataset.kind.split(' ').includes(want);
        if (group.dataset.how === 'hide') el.hidden = !hit; else el.classList.toggle('dim', !hit);
      });
    }));
  });

  // what a mark says when you point at it or reach it with the keyboard
  const tip = d.createElement('div');
  tip.className = 'tip'; tip.setAttribute('role', 'tooltip'); tip.id = 'tip'; body.append(tip);
  let owner = null, timer = 0;
  const show = el => {
    clearTimeout(timer); owner = el; tip.textContent = el.dataset.tip; tip.classList.add('on');
    const r = el.getBoundingClientRect(), t = tip.getBoundingClientRect();
    let x = r.left + r.width / 2 - t.width / 2, y = r.top - t.height - 8;
    if (y < 8) y = r.bottom + 8;
    tip.style.left = Math.max(8, Math.min(x, innerWidth - t.width - 8)) + 'px'; tip.style.top = y + 'px';
  };
  const hide = now => { clearTimeout(timer); timer = setTimeout(() => { tip.classList.remove('on'); owner = null; }, now ? 0 : 140); };
  d.addEventListener('pointerover', e => { const el = e.target.closest('[data-tip]'); if (el) show(el); else if (e.target === tip) clearTimeout(timer); else if (owner) hide(); });
  d.addEventListener('focusin', e => { const el = e.target.closest('[data-tip]'); if (el) show(el); });
  d.addEventListener('focusout', () => hide());
  d.addEventListener('keydown', e => { if (e.key === 'Escape') hide(true); });
  addEventListener('scroll', () => owner && hide(true), { passive: true });

  // measuring again: from the day the changes went live to the dates we suggest
  $$('[data-wait]').forEach(box => {
    const input = box.querySelector('input[type="date"]'), out = box.querySelector('[data-wait-out]');
    const fmt = new Intl.DateTimeFormat(root.lang || 'en', { year: 'numeric', month: 'long', day: 'numeric' });
    const key = 'fatcat-live-day:' + box.dataset.wait;
    const show = () => {
      if (!input.value) { out.textContent = out.dataset.none; return; }
      const from = new Date(input.value + 'T00:00:00'), to = new Date(input.value + 'T00:00:00');
      from.setDate(from.getDate() + 14); to.setDate(to.getDate() + 28);
      out.textContent = out.dataset.say.replace('{from}', fmt.format(from)).replace('{to}', fmt.format(to));
    };
    try { if (!input.value) input.value = localStorage.getItem(key) || ''; } catch {}
    input.addEventListener('input', () => { try { localStorage.setItem(key, input.value); } catch {} show(); });
    show();
  });

  // copy a piece of evidence
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => {
    const src = d.getElementById(b.dataset.copy), say = b.nextElementSibling;
    try { await navigator.clipboard.writeText(src.textContent); say.textContent = b.dataset.done; } catch { say.textContent = b.dataset.fail; }
    setTimeout(() => { say.textContent = ''; }, 2400);
  }));

  // the cat at the head of the report watches the pointer
  const pupils = $$('.hero .cat [data-eye]');
  if (pupils.length && matchMedia('(prefers-reduced-motion: no-preference)').matches) {
    addEventListener('pointermove', e => pupils.forEach(p => {
      const r = p.parentNode.getBoundingClientRect(), k = r.width / 40;
      const dx = e.clientX - (r.left + +p.dataset.eye * k), dy = e.clientY - (r.top + 23 * k), far = Math.hypot(dx, dy) || 1;
      const reach = Math.min(1.9, far / 60);
      p.setAttribute('transform', 'translate(' + (dx / far * reach).toFixed(2) + ' ' + (dy / far * reach).toFixed(2) + ')');
    }), { passive: true });
  }

  // paper shows everything
  let forPrint = [];
  addEventListener('beforeprint', () => { forPrint = $$('details:not([open])'); forPrint.forEach(x => { x.open = true; }); });
  addEventListener('afterprint', () => { forPrint.forEach(x => { x.open = false; }); forPrint = []; });
})();
"""

# The cat that stands by every "how to read this part" box: a head, two ears, two round eyes.
CAT = ('<svg class="cat" viewBox="0 0 40 40" aria-hidden="true" focusable="false">'
       '<path d="M6 38V17.5L8.2 5.6c.2-1.2 1.7-1.6 2.5-.7L16.6 12h6.8l5.9-7.1c.8-.9 2.3-.5 2.5.7L34 17.5V38z" fill="#000"/>'
       '<circle cx="14.2" cy="23" r="4.4" fill="#fff"/><circle cx="25.8" cy="23" r="4.4" fill="#fff"/>'
       '<circle data-eye="14.2" cx="14.6" cy="23.2" r="2" fill="#000"/><circle data-eye="25.8" cx="26.2" cy="23.2" r="2" fill="#000"/></svg>')

# A pointing hand, beside the line that says something can be clicked.
CURSOR = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
          '<path d="M9 11V4.5a1.5 1.5 0 0 1 3 0V10m0-.5a1.5 1.5 0 0 1 3 0V11m0-.5a1.5 1.5 0 0 1 3 0V12m0 0a1.5 1.5 0 0 1 3 0v3.5c0 3.6-2.4 6.5-6.2 6.5h-1.3c-2 0-3.3-.9-4.5-2.6L4.6 14.2c-.6-.9-.4-2 .4-2.6.8-.5 1.8-.3 2.4.4L9 14"/></svg>')

_MARK = {"good": "good", "unstable": "unstable", "weak": "weak", "none": "none"}


def esc(text: object) -> str:
    return escape(str(text), quote=True)


def rich(text: str) -> str:
    """Escape, then turn the status marks carried inside a sentence (the measurement tool's emoji) into drawn dots."""
    for emoji, name in (("🟢", "good"), ("🟡", "unstable"), ("🔴", "weak"), ("⚪", "none")):
        text = text.replace(emoji, f"{MARK_OPEN}{name}{MARK_CLOSE}")
    out = esc(text)
    for name in _MARK:
        out = out.replace(f"{MARK_OPEN}{name}{MARK_CLOSE}", f'<span class="mark mark-{name}" aria-hidden="true"></span>')
    return out.replace(MARK_OPEN, "").replace(MARK_CLOSE, "")


def low(score: int | None) -> str:
    return " low" if score is not None and score < 50 else ""


RANK = {"strong": 4, "good": 3, "unstable": 2, "weak": 1, "none": 0}


def band_html(name: str, word: str) -> str:
    pips = "".join(f'<i class="{"on" if i < RANK[name] else ""}"></i>' for i in range(4))
    cls = " low" if name in ("unstable", "weak") else ""
    return f'<span class="band{cls}"><span class="pips" aria-hidden="true">{pips}</span>{esc(word)}</span>'


def bar(value: float | None) -> str:
    if value is None:
        return '<span class="bar none"></span>'
    return f'<span class="bar"><i style="inline-size:{max(0.0, min(100.0, value)):.1f}%"></i></span>'


def strong(text: str) -> str:
    """Escape, then make **this** bold."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(text))


def waffle(value: int, label: str, out_of: str) -> str:
    """A hundred small squares, `value` of them filled: so many of every 100 answers."""
    cells = ""
    for i in range(100):
        # filled from the bottom row up, left to right, the way a level rises
        x, y = (i % 10) * 12, (9 - i // 10) * 12
        cells += f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" class="{"on" if i < value else "off"}"/>'
    return (f'<div class="waffle{" low" if value < 50 else ""}"><svg viewBox="0 0 118 118" aria-hidden="true">{cells}</svg>'
            f'<p><span class="num">{value}<small>{esc(out_of)}</small></span><span>{esc(label)}</span></p></div>')


def howto(title: str, paragraphs: list[str], calc: tuple[str, list[str]] | None = None) -> str:
    body = "".join(f"<p>{strong(p)}</p>" for p in paragraphs)
    extra = ""
    if calc:
        lines = "".join(f"<p>{esc(line)}</p>" for line in calc[1])
        extra = f'<details class="calc"><summary>{esc(calc[0])}</summary><div class="in">{lines}</div></details>'
    return f'<aside class="howto d2">{CAT}<div class="txt"><h3>{esc(title)}</h3>{body}{extra}</div></aside>'


def opener(ident: str, title: str, lede: str, *, number: str | None = None, score: int | None = None,
           band: tuple[str, str] | None = None, out_of: str = "", scored: bool = False) -> str:
    tile = f'<span class="no" aria-hidden="true">{esc(number)}</span>' if number else ""
    chip = ""
    if scored:
        shown = "" if score is None else str(score)
        small = f"<small>{esc(out_of)}</small>" if score is not None else ""
        chip = (f'<div class="scorechip"><span class="num">{shown}{small}</span>{band_html(*band)}</div>')
    lede_html = f'<p class="lede">{rich(lede)}</p>' if lede else ""
    cls = "opener" if number else "opener plain"
    return (f'<header class="{cls}">{tile}<div class="ttl"><h2 id="h-{ident}">{esc(title)}</h2>{lede_html}</div>{chip}</header>')


def table(caption: str, head: list[str], rows: list[list[str]], ident: str, *, lang: str | None = None,
          ai_col: bool = False, ai_of=None) -> str:
    attr = f' lang="{lang}"' if lang else ""
    thead = "".join(f'<th scope="col">{rich(cell)}</th>' for cell in head)
    body = ""
    for row in rows:
        key = f' data-ai="{ai_of(row[0])[0]}"' if ai_col and ai_of else ""
        cells = "".join(f'<th scope="row">{rich(c)}</th>' if i == 0 else f"<td>{rich(c)}</td>" for i, c in enumerate(row))
        body += f"<tr{key}>{cells}</tr>"
    return (f'<div class="table-wrapper" tabindex="0" role="region" aria-labelledby="{ident}"><table class="data"{attr}>'
            f'<caption id="{ident}">{esc(caption)}</caption><thead><tr>{thead}</tr></thead><tbody>{body}</tbody></table></div>')


def more(summary: str, inner: str, ident: str = "") -> str:
    attr = f' id="{ident}"' if ident else ""
    return f'<details class="more d2"{attr}><summary>{esc(summary)}</summary><div class="in">{inner}</div></details>'


def _point(cx: float, cy: float, r: float, angle: float) -> tuple[float, float]:
    rad = math.radians(angle)
    return cx + r * math.cos(rad), cy + r * math.sin(rad)


def dial(parts: list[dict], total: int | None, total_band: tuple[str, str], out_of: str, label: str) -> str:
    """A ring in as many arcs as there are parts. Each arc is a meter of its own; the total stands in the middle.

    parts: {"no", "href", "score", "label"}; the arc links to its part of the report.
    """
    size, cx, cy, r, gap = 300, 150, 150, 112, 5.0
    span = 360 / len(parts) - gap
    arcs = ""
    for i, part in enumerate(parts):
        start = -90 + i * (360 / len(parts)) + gap / 2
        x0, y0 = _point(cx, cy, r, start)
        x1, y1 = _point(cx, cy, r, start + span)
        path = f"M{x0:.2f} {y0:.2f}A{r} {r} 0 0 1 {x1:.2f} {y1:.2f}"
        score = part["score"]
        cls = "arc" + (" none" if score is None else low(score))
        fill = (f'<path class="fill" d="{path}" pathLength="100" stroke-dasharray="{score} 100"/>' if score else "")
        bx, by = _point(cx, cy, r + 26, start + span / 2)
        arcs += (f'<a class="{cls}" href="{esc(part["href"])}" data-link="p{i}" aria-label="{esc(part["label"])}" data-tip="{esc(part["label"])}">'
                 f'<path class="track" d="{path}"/>{fill}<path class="hit" d="{path}"/>'
                 f'<g class="badge"><circle cx="{bx:.1f}" cy="{by:.1f}" r="12"/><text x="{bx:.1f}" y="{by:.1f}">{esc(part["no"])}</text></g></a>')
    shown = "" if total is None else str(total)
    return (f'<div class="dial"><svg viewBox="-14 -14 {size + 28} {size + 28}" role="group" aria-label="{esc(label)}">{arcs}</svg>'
            f'<div class="dial-center"><span class="num">{shown}</span><span class="of">{esc(out_of)}</span>{band_html(*total_band)}</div></div>')


def meters(parts: list[dict]) -> str:
    """The same parts as bars: number, name, bar, score, band. Each row links to its part."""
    rows = ""
    for i, part in enumerate(parts):
        score = part["score"]
        shown = "" if score is None else str(score)
        rows += (f'<a class="meter{low(score)}" href="{esc(part["href"])}" data-link="p{i}">'
                 f'<span class="n" aria-hidden="true">{esc(part["no"])}</span>'
                 f'<span class="nm"><b>{esc(part["name"])}</b><span>{esc(part["what"])}</span></span>'
                 f'{bar(score)}<span class="v">{shown}</span>{band_html(*part["band"])}</a>')
    return f'<div class="meters">{rows}</div>'


def page(*, lang: str, title: str, rail: str, main: str, mode: str = "steps") -> str:
    """One file that works offline: no font files and no outside links (the user, 2026-11-27: 字体用替代字体就行)."""
    return (f'<!doctype html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="color-scheme" content="light">\n'
            f"<title>{esc(title)}</title>\n<style>{CSS}</style>\n</head>\n"
            f'<body data-mode="{mode}">\n{rail}\n{main}\n<script>{JS}</script>\n</body>\n</html>\n')
