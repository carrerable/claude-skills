#!/usr/bin/env node
// capturar.mjs - capturas y mediciones automaticas para la skill revisar-ui.
// Uso: node capturar.mjs <ruta-carpeta | index.html | URL> [--salida <dir>] [--perfil landing]
// Salida: <dir>/{movil-390,escritorio-1440,reducido-*}/*.png + mediciones.json
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';

// ---------- argumentos ----------
const args = process.argv.slice(2);
let objetivo = null;
let salidaArg = null;
let perfil = null;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--salida') salidaArg = args[++i];
  else if (args[i] === '--perfil') perfil = args[++i];
  else if (!objetivo) objetivo = args[i];
}
if (!objetivo) {
  console.error('Uso: node capturar.mjs <ruta-carpeta-o-index.html-o-URL> [--salida <dir>] [--perfil landing]');
  process.exit(2);
}
if (perfil !== null && perfil !== 'landing') {
  console.error('Perfil no válido: ' + perfil + '. Opciones: landing');
  process.exit(2);
}

const VIEWPORTS = [
  { nombre: 'movil-390', width: 390, height: 844, dpr: 3, movil: true },
  { nombre: 'escritorio-1440', width: 1440, height: 900, dpr: 1, movil: false },
];

// Solidez por regla: oficial => "fallo"; el resto => "advertencia".
const OFICIAL = new Set([
  'A01', 'A02', 'A03', 'A06', 'A07', 'A09', 'A17', 'A18', 'A19',
  'B01', 'C01', 'C02', 'C04', 'C05', 'C06', 'C07', 'C10', 'C11',
  'D01', 'D03', 'D11', 'B11', 'F01', 'F06', 'F07',
  'G01', 'G02', 'G03', 'G04', 'G05', 'G06', 'G07', 'G08', 'G09', 'G10', 'G11', 'G13',
]);

const MIME = {
  '.html': 'text/html; charset=utf-8', '.htm': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
  '.avif': 'image/avif', '.gif': 'image/gif', '.ico': 'image/x-icon', '.mp4': 'video/mp4',
  '.webm': 'video/webm', '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf',
  '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.txt': 'text/plain; charset=utf-8',
  '.wasm': 'application/wasm', '.map': 'application/json',
};

function servirCarpeta(raiz) {
  const servidor = http.createServer((req, res) => {
    try {
      // Se usa la ruta cruda (sin que URL la normalice) para detectar intentos de salir de la raíz.
      let rel = decodeURIComponent(req.url.split('?')[0].split('#')[0]);
      let ruta = path.normalize(path.join(raiz, rel));
      const fuera = (r, base) => { const relativa = path.relative(base, r); return relativa.startsWith('..') || path.isAbsolute(relativa); };
      if (fuera(ruta, raiz)) { res.writeHead(403); return res.end('403'); }
      if (fs.existsSync(ruta) && fs.statSync(ruta).isDirectory()) ruta = path.join(ruta, 'index.html');
      if (!fs.existsSync(ruta)) { res.writeHead(404); return res.end('404'); }
      // Enlaces simbólicos: la ruta real tampoco puede salir de la raíz real.
      if (fuera(fs.realpathSync(ruta), fs.realpathSync(raiz))) { res.writeHead(403); return res.end('403'); }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(ruta).toLowerCase()] || 'application/octet-stream' });
      fs.createReadStream(ruta).pipe(res);
    } catch { res.writeHead(500); res.end('500'); }
  });
  return new Promise((ok) => servidor.listen(0, '127.0.0.1', () => ok(servidor)));
}

// ---------- resolver objetivo ----------
let servidor = null;
let url;
let nombre;
if (/^https?:\/\//i.test(objetivo)) {
  url = objetivo;
  nombre = new URL(objetivo).hostname.replace(/[^a-z0-9.-]/gi, '_');
} else {
  const abs = path.resolve(objetivo);
  if (!fs.existsSync(abs)) { console.error('No existe: ' + abs); process.exit(2); }
  const esDir = fs.statSync(abs).isDirectory();
  const raiz = esDir ? abs : path.dirname(abs);
  const archivo = esDir ? '' : path.basename(abs);
  nombre = path.basename(raiz).replace(/[^a-z0-9._-]/gi, '_');
  servidor = await servirCarpeta(raiz);
  url = `http://127.0.0.1:${servidor.address().port}/${archivo}`;
}
const fecha = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
const salida = path.resolve(salidaArg || path.join(os.tmpdir(), 'revisar-ui', `${nombre}-${fecha}`));
fs.mkdirSync(salida, { recursive: true });

// ---------- ayudas dentro de la pagina (se inyectan antes de cargar) ----------
const INIT = () => {
  const m = (window.__m = { cls: 0, shifts: [], lcp: null, long: [], canvas: [], raf: 0, errores: [] });
  try {
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) {
        if (e.hadRecentInput) continue;
        m.cls += e.value;
        m.shifts.push({ v: e.value, t: Math.round(e.startTime), nodos: (e.sources || []).map((s) => s.node).filter(Boolean) });
      }
    }).observe({ type: 'layout-shift', buffered: true });
  } catch {}
  try {
    new PerformanceObserver((l) => { const a = l.getEntries(); m.lcp = a[a.length - 1]; })
      .observe({ type: 'largest-contentful-paint', buffered: true });
  } catch {}
  try {
    new PerformanceObserver((l) => { for (const e of l.getEntries()) m.long.push({ t: Math.round(e.startTime), d: Math.round(e.duration) }); })
      .observe({ type: 'longtask', buffered: true });
  } catch {}
  const og = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (tipo, ...r) {
    if (/webgl/i.test(String(tipo)) && !m.canvas.some((c) => c.el === this)) m.canvas.push({ t: Math.round(performance.now()), tipo, el: this });
    return og.call(this, tipo, ...r);
  };
  const raf = window.requestAnimationFrame;
  window.requestAnimationFrame = function (cb) { return raf.call(window, (ts) => { m.raf++; cb(ts); }); };

  window.__h = {
    sel(el) {
      if (!el || el.nodeType !== 1) return '';
      const p = [];
      let e = el;
      for (let i = 0; i < 4 && e && e.nodeType === 1 && e !== document.documentElement; i++) {
        let s = e.tagName.toLowerCase();
        if (e.id) { p.unshift(s + '#' + e.id); break; }
        const c = [...e.classList].slice(0, 2).join('.');
        if (c) s += '.' + c;
        p.unshift(s);
        e = e.parentElement;
      }
      return p.join(' > ');
    },
    vis(el) {
      const r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) return false;
      const c = getComputedStyle(el);
      return c.display !== 'none' && c.visibility !== 'hidden' && parseFloat(c.opacity) > 0.01;
    },
    absY(el) { return Math.round(el.getBoundingClientRect().top + window.scrollY); },
  };
};

// ---------- mediciones estaticas (pagina arriba, ya cargada y recorrida) ----------
function medirEstatico({ vw, vh, movil }) {
  const H = window.__h;
  const out = [];
  const add = (id, el, detalle, extra = {}) => out.push({ id, selector: el ? H.sel(el) : '', detalle, y: el ? H.absY(el) : null, ...extra });
  const todos = [...document.querySelectorAll('body *')].filter((e) => !['SCRIPT', 'STYLE', 'NOSCRIPT', 'LINK', 'META', 'BR', 'PATH', 'DEFS', 'G'].includes(e.tagName.toUpperCase()));

  // D01 / D02 overflow horizontal
  const doc = document.documentElement;
  if (doc.scrollWidth > doc.clientWidth + 1) add('D01', doc, `scrollWidth ${doc.scrollWidth} > clientWidth ${doc.clientWidth}`);
  const culpables = [];
  for (const e of todos) {
    if (e.closest('svg') && e.tagName.toLowerCase() !== 'svg') continue;
    const r = e.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    if (!(r.right > vw + 1 || r.left < -1)) continue;
    const c = getComputedStyle(e);
    if (c.display === 'none' || c.visibility === 'hidden') continue;
    let recortado = false;
    for (let a = e.parentElement; a && a !== document.body && a !== doc; a = a.parentElement) {
      const ca = getComputedStyle(a);
      if (/(hidden|clip|auto|scroll)/.test(ca.overflowX)) {
        const ra = a.getBoundingClientRect();
        if (ra.right <= vw + 1 && ra.left >= -1) { recortado = true; break; }
      }
    }
    if (recortado) continue;
    culpables.push({ e, r });
  }
  culpables.slice(0, 12).forEach(({ e, r }) => add('D02', e, `sobresale del viewport: left ${Math.round(r.left)}, right ${Math.round(r.right)} (viewport ${vw})`));

  // D03 texto truncado
  const trunc = [];
  for (const e of todos) {
    if (!e.innerText || !e.innerText.trim()) continue;
    if (e.closest('.sr,.sr-only,.visually-hidden') || !H.vis(e)) continue; // solo texto visible (D03 = fallo)
    const c = getComputedStyle(e);
    const clamp = c.webkitLineClamp && c.webkitLineClamp !== 'none';
    const oculto = /(hidden|clip)/.test(c.overflowX) || c.textOverflow === 'ellipsis';
    if (oculto && e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 4) trunc.push([e, `scrollWidth ${e.scrollWidth} > clientWidth ${e.clientWidth} («${e.innerText.trim().slice(0, 40)}»)`]);
    else if ((clamp || /(hidden|clip)/.test(c.overflowY)) && e.scrollHeight > e.clientHeight + 2 && e.clientHeight > 4 && e.clientWidth > 4 && e.clientHeight < 400)
      trunc.push([e, `scrollHeight ${e.scrollHeight} > clientHeight ${e.clientHeight}${clamp ? ' (line-clamp)' : ''} («${e.innerText.trim().slice(0, 40)}»)`]);
  }
  trunc.slice(0, 20).forEach(([e, d]) => add('D03', e, d));

  // objetivos tactiles
  const interact = todos.filter((e) => e.matches('a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[onclick]') && H.vis(e));
  const rects = interact.map((e) => ({ e, r: e.getBoundingClientRect() }));
  const enLinea = (e) => {
    if (e.tagName !== 'A') return false;
    const p = e.parentElement;
    return getComputedStyle(e).display === 'inline' && p && /^(P|LI|SPAN|TD|DD|SMALL|EM|STRONG)$/.test(p.tagName) && (p.innerText || '').length > (e.innerText || '').length + 15;
  };
  let nB01 = 0, nB02 = 0;
  for (const { e, r } of rects) {
    if (enLinea(e)) continue;
    const w = Math.round(r.width), h = Math.round(r.height);
    if (w < 24 || h < 24) {
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const choca = rects.some(({ e: o, r: q }) => o !== e && !e.contains(o) && !o.contains(e) && Math.hypot(Math.max(q.left - cx, 0, cx - q.right), Math.max(q.top - cy, 0, cy - q.bottom)) < 12);
      if (choca && nB01++ < 25) add('B01', e, `objetivo ${w}x${h} px (< 24x24) y otro objetivo dentro del circulo de 24 px`);
      else if (!choca && movil && nB02++ < 25) add('B02', e, `objetivo ${w}x${h} px (< 44); pasa 2.5.8 por espacio libre`);
    } else if (movil && (w < 44 || h < 44) && nB02++ < 25) add('B02', e, `objetivo ${w}x${h} px (< 44x44 recomendado)`);
    if (movil) {
      const txt = ((e.innerText || '') + ' ' + (e.getAttribute('href') || '')).toLowerCase();
      if (/wa\.me|whatsapp|c[oó]mo llegar|^tel:|llamar/.test(txt) && h < 48 && w >= 24 && /wa\.me|whatsapp|c[oó]mo llegar|llamar|tel:/.test(txt) && e.tagName !== 'INPUT')
        add('B03', e, `CTA de ${h} px de alto (< 48)`);
    }
  }

  // tipografia (solo movil para cuerpo)
  const fuentes = new Map();
  for (const e of todos) {
    const propio = [...e.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim().length > 0).map((n) => n.textContent.trim()).join(' ');
    if (!propio || !H.vis(e) || e.getBoundingClientRect().width <= 4) continue;
    const c = getComputedStyle(e);
    const px = parseFloat(c.fontSize);
    const lh = c.lineHeight === 'normal' ? 1.2 : parseFloat(c.lineHeight) / px;
    if (px < 12) fuentes.set(H.sel(e) + '|A11', [e, 'A11', `texto de ${px.toFixed(1)} px (< 12)`]);
    else if (movil && px < 16 && propio.length >= 30) fuentes.set(H.sel(e) + '|A10', [e, 'A10', `cuerpo de ${px.toFixed(1)} px en movil (< 16): «${propio.slice(0, 40)}»`]);
    if (movil && propio.length >= 60 && lh < 1.4) fuentes.set(H.sel(e) + '|A13', [e, 'A13', `interlineado ${lh.toFixed(2)} (< 1.4)`]);
    if (e.matches('input,select,textarea') && movil && px < 16) fuentes.set(H.sel(e) + '|A12', [e, 'A12', `campo de ${px.toFixed(1)} px (< 16, zoom en iOS)`]);
  }
  [...fuentes.values()].slice(0, 40).forEach(([e, id, d]) => add(id, e, d));
  for (const e of todos.filter((x) => x.matches('input,select,textarea') && H.vis(x))) {
    const px = parseFloat(getComputedStyle(e).fontSize);
    if (movil && px < 16 && !fuentes.has(H.sel(e) + '|A12')) add('A12', e, `campo de ${px.toFixed(1)} px (< 16)`);
  }

  // telefonos sin enlace
  const reTel = /(\+?52\s?)?\(?\d{2,3}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}/;
  let nTel = 0;
  for (const e of todos) {
    if (nTel >= 5) break;
    if (e.closest('a') || ['SCRIPT', 'STYLE'].includes(e.tagName) || !H.vis(e)) continue;
    const propio = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ');
    if (reTel.test(propio) && propio.replace(/\D/g, '').length >= 10 && propio.replace(/\D/g, '').length <= 13) { add('A20', e, `telefono sin enlace tel:/wa.me: «${propio.trim().slice(0, 40)}»`); nTel++; }
  }

  // imagenes y video
  const bajoPliegue = (e) => e.getBoundingClientRect().top + window.scrollY > vh;
  for (const im of document.querySelectorAll('img,video')) {
    if (!H.vis(im) && im.tagName === 'IMG' && im.loading !== 'lazy') continue;
    const cs = getComputedStyle(im);
    const conDim = (im.getAttribute('width') && im.getAttribute('height')) || (cs.aspectRatio && cs.aspectRatio !== 'auto');
    if (!conDim) add('C06', im, `${im.tagName.toLowerCase()} sin width/height ni aspect-ratio`);
    if (im.tagName === 'IMG') {
      if (!bajoPliegue(im) && im.loading === 'lazy' && H.vis(im)) add('C07', im, 'imagen sobre el pliegue con loading="lazy"');
      if (im.naturalWidth && im.clientWidth && im.naturalWidth > im.clientWidth * 2.4 * (movil ? 1 : 1)) add('C08', im, `naturalWidth ${im.naturalWidth} > 2.4x ancho mostrado ${im.clientWidth}`);
      if (im.currentSrc && !/\.(avif|webp|svg)(\?|$)/i.test(im.currentSrc) && !/^data:/.test(im.currentSrc) && im.naturalWidth > 300) add('C09', im, `formato no AVIF/WebP: ${im.currentSrc.split('/').pop().slice(0, 50)}`);
    }
  }
  // C10 font-display
  try {
    for (const hoja of document.styleSheets) {
      let reglas; try { reglas = hoja.cssRules; } catch { continue; }
      for (const r of reglas) if (r.type === CSSRule.FONT_FACE_RULE) {
        const fd = r.style.getPropertyValue('font-display');
        if (!fd || fd === 'auto' || fd === 'block') out.push({ id: 'C10', selector: '@font-face ' + (r.style.getPropertyValue('font-family') || ''), detalle: `font-display: ${fd || '(sin definir)'}`, y: null });
      }
    }
  } catch {}

  // D04 / E04 espacio vacio y tarjetas vacias
  const cand = [...document.querySelectorAll('section,header,footer,main > div,article,li,[class*=card i],[class*=tarjeta i],[class*=servicio i],[class*=bento i]')]
    .filter((e) => H.vis(e) && e.getBoundingClientRect().height >= 60);
  let nD04 = 0;
  for (const e of cand) {
    if (nD04 >= 25) break;
    const r = e.getBoundingClientRect();
    const hojas = [...e.querySelectorAll('*')].filter((x) => {
      if (!H.vis(x)) return false;
      const t = [...x.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      return t || /^(IMG|SVG|VIDEO|CANVAS|BUTTON|INPUT|PICTURE|IFRAME)$/i.test(x.tagName);
    });
    const esTarjeta = /card|tarjeta|servicio|bento|item/i.test(e.className && e.className.toString()) || e.tagName === 'LI' || e.tagName === 'ARTICLE';
    if (!hojas.length && !(e.innerText || '').trim()) {
      if (esTarjeta && r.height >= 80) { add('E04', e, `tarjeta/bloque vacio (${Math.round(r.width)}x${Math.round(r.height)} px, sin texto ni imagen)`); nD04++; }
      continue;
    }
    if (!hojas.length) continue;
    let top = Infinity, bot = -Infinity, sumaH = 0;
    for (const x of hojas) { const q = x.getBoundingClientRect(); top = Math.min(top, q.top); bot = Math.max(bot, q.bottom); }
    sumaH = bot - top;
    const ratio = sumaH / r.height;
    const huecoArr = top - r.top, huecoAbj = r.bottom - bot;
    const fondo = getComputedStyle(e).backgroundImage !== 'none' || e.querySelector('canvas,video');
    if (r.height > 120 && !fondo && (ratio < 0.5 || huecoArr > 160 || huecoAbj > 160)) {
      add('D04', e, `contenido ocupa ${(ratio * 100).toFixed(0)} % del alto (${Math.round(r.height)} px); hueco arriba ${Math.round(huecoArr)} px, abajo ${Math.round(huecoAbj)} px`);
      nD04++;
    } else if (esTarjeta && e.tagName !== 'SECTION' && r.height > 100 && (e.innerText || '').trim().length < 12 && !e.querySelector('img,svg,video,canvas')) {
      add('E04', e, `tarjeta casi vacia: «${(e.innerText || '').trim()}» en ${Math.round(r.height)} px de alto`); nD04++;
    }
  }

  // D08/D09 hero (movil)
  const h1 = document.querySelector('h1');
  if (h1 && H.vis(h1)) {
    const palabras = h1.innerText.trim().split(/\s+/).length;
    const lh = parseFloat(getComputedStyle(h1).lineHeight) || parseFloat(getComputedStyle(h1).fontSize) * 1.2;
    const lineas = Math.round(h1.getBoundingClientRect().height / lh);
    if (movil && (palabras > 10 || lineas > 3)) add('D09', h1, `titular de ${palabras} palabras y ~${lineas} lineas`);
    const fs = parseFloat(getComputedStyle(h1).fontSize);
    if (movil && (fs < 28 || fs > 34)) add('A14', h1, `H1 de ${fs.toFixed(0)} px (referencia 28-34 en movil)`);
  }
  // C13 / reveal que se quedo oculto
  let nOp = 0;
  for (const e of todos) {
    if (nOp >= 15) break;
    const r = e.getBoundingClientRect();
    if (r.height < 20 || r.width < 20) continue;
    const c = getComputedStyle(e);
    if (parseFloat(c.opacity) === 0 && c.display !== 'none' && c.visibility !== 'hidden' && !e.closest('[aria-hidden=true]') && ((e.innerText || '').trim() || e.querySelector('img'))) {
      add('C13', e, 'opacity: 0 tras recorrer toda la pagina (reveal que no se disparo o contenido oculto)'); nOp++;
    }
  }
  // F04 will-change, F01 animaciones no permitidas
  const wc = todos.filter((e) => { const w = getComputedStyle(e).willChange; return w && w !== 'auto'; });
  if (wc.length > 5) add('F04', wc[0], `${wc.length} elementos con will-change permanente (> 5)`);
  const ok = /^(offset|computedOffset|easing|composite|transform|opacity|translate|rotate|scale|clipPath|clip-path)$/;
  const malas = new Map();
  for (const a of document.getAnimations()) {
    const t = a.effect && a.effect.target;
    if (!t || !a.effect.getKeyframes) continue;
    for (const kf of a.effect.getKeyframes()) for (const k of Object.keys(kf)) if (!ok.test(k)) malas.set(H.sel(t) + '|' + k, [t, k]);
  }
  [...malas.values()].slice(0, 15).forEach(([t, k]) => add('F01', t, `animacion de la propiedad "${k}" (solo transform/opacity/clip-path)`));

  // E / B fijos globales (pagina arriba)
  return out;
}

// ---------- perfil «landing» (--perfil landing): reglas G01-G14 de una landing de negocio local ----------
// Contrato: data-sec="hero|servicios|galeria|resenas|ubicacion|faq|cta|pie". Sin el atributo se busca por id, clase o
// encabezado (heuristica) y se avisa con G12. "presente" = con caja y sin display:none/visibility:hidden (no mira
// opacity: las tarjetas apiladas y los reveal cuentan).
function medirEstandar({ vw, vh, movil }) {
  const H = window.__h;
  const out = [];
  const add = (id, el, detalle) => out.push({ id, selector: el ? H.sel(el) : '', detalle, y: el ? H.absY(el) : null });
  const pres = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return false;
    const c = getComputedStyle(el);
    return c.display !== 'none' && c.visibility !== 'hidden';
  };
  const texto = (el) => (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
  const SEL = {
    hero: '[data-hero], #inicio, section.hero, header.hero',
    servicios: '#servicios, #menu, #tratamientos, section.serv, section.svc, section.menu',
    galeria: '#galeria, #fotos, section.gal, section.gallery, section.fotos',
    resenas: '#opiniones, #resenas, section.rate, section.rating',
    ubicacion: '#ubicacion, #visita, #como-llegar, #directo, section.visit, section.loc',
    faq: '#preguntas, #faq, section.faq',
    cta: 'section.cta, #cta, section[class*="cta"]',
    pie: 'footer',
  };
  const ENC = {
    servicios: /servicios|lo que hacemos|qu[eé] hacemos|tratamientos|men[uú]/i,
    galeria: /galer[ií]a|fotos|im[aá]genes de referencia/i,
    resenas: /opiniones|rese[ñn]as|calificaci[oó]n|dicen en google/i,
    ubicacion: /ubicaci[oó]n|c[oó]mo llegar|encu[eé]ntranos|vis[ií]tanos|contacto/i,
    faq: /preguntas|faq|dudas/i,
  };
  const CONT = 'section,header,footer,main > div';
  const buscar = (k) => {
    const dato = document.querySelector('[data-sec="' + k + '"]');
    if (dato) return { el: dato, heur: false };
    const porSel = document.querySelector(SEL[k]);
    if (porSel) return { el: porSel, heur: true };
    if (k === 'hero') { const h1 = document.querySelector('h1'); const c = h1 && h1.closest(CONT); return c ? { el: c, heur: true } : null; }
    if (ENC[k]) {
      const h = [...document.querySelectorAll('h2,h3')].find((e) => ENC[k].test(texto(e)));
      const c = h && h.closest(CONT);
      if (c) return { el: c, heur: true };
    }
    return null;
  };
  const sec = {};
  for (const k of Object.keys(SEL)) {
    sec[k] = buscar(k);
    if (sec[k] && sec[k].heur) add('G12', sec[k].el, 'seccion «' + k + '» detectada por heuristica; añade data-sec="' + k + '"');
  }
  const falta = (id, k) => add(id, null, 'no hay seccion «' + k + '» (data-sec="' + k + '")');
  const grande = (e, w, h) => { const r = e.getBoundingClientRect(); return r.width >= w && r.height >= h; };

  // G01 hero con imagen o 3D
  if (!sec.hero) falta('G01', 'hero');
  else {
    const visual = [sec.hero.el, ...sec.hero.el.querySelectorAll('*')].some((e) => {
      if (!pres(e) || !grande(e, 160, 120)) return false;
      if (/^(IMG|PICTURE|VIDEO|CANVAS)$/.test(e.tagName)) return true;
      return /url\(/.test(getComputedStyle(e).backgroundImage);
    });
    if (!visual) add('G01', sec.hero.el, 'el hero no tiene imagen, video, canvas 3D ni fondo con imagen de al menos 160x120 px');
  }

  // G02 servicios: >= 3 tarjetas con titulo, descripcion y foto o icono
  if (!sec.servicios) falta('G02', 'servicios');
  else {
    const raiz = sec.servicios.el;
    const tarjeta = (h) => { let c = h; while (c.parentElement && c.parentElement !== raiz && c.parentElement.querySelectorAll('h3,h4').length === 1) c = c.parentElement; return c; };
    const buenas = [...raiz.querySelectorAll('h3,h4')].filter(pres).filter((h) => {
      const c = tarjeta(h);
      return texto(c).length >= texto(h).length + 20 && !!c.querySelector('img,svg,picture,video');
    });
    if (buenas.length < 3) add('G02', raiz, buenas.length + ' tarjeta(s) de servicio completas (titulo + descripcion de 20 o mas caracteres + foto o icono); minimo 3');
  }

  // G03 galeria >= 4 imagenes
  if (!sec.galeria) falta('G03', 'galeria');
  else {
    const n = [...sec.galeria.el.querySelectorAll('img')].filter((i) => pres(i) && grande(i, 80, 80)).length;
    if (n < 4) add('G03', sec.galeria.el, n + ' imagen(es) de al menos 80x80 px en la galeria; minimo 4');
  }

  // G04 resenas de Google
  if (!sec.resenas) falta('G04', 'resenas');
  else {
    const t = texto(sec.resenas.el);
    const cita = [...sec.resenas.el.querySelectorAll('blockquote,figure,article,li,[data-resena]')].some((e) => texto(e).length >= 20);
    if (!/google/i.test(t) || !/\d/.test(t) || !cita) add('G04', sec.resenas.el, 'la seccion de resenas debe nombrar a Google, traer la calificacion (numero) y al menos una cita o tarjeta de 20 o mas caracteres');
  }

  // G05 ubicacion: mapa embebido + direccion + Como llegar + horario de ejemplo
  if (!sec.ubicacion) falta('G05', 'ubicacion');
  else {
    const u = sec.ubicacion.el;
    const faltan = [];
    const mapa = [...u.querySelectorAll('iframe')].find((f) => /google\.[a-z.]+\/maps/.test(f.getAttribute('src') || f.getAttribute('data-src') || '') && grande(f, 240, 160));
    if (!mapa) faltan.push('mapa de Google embebido (iframe de google.com/maps de al menos 240x160 px)');
    else {
      if (mapa.getAttribute('loading') !== 'lazy') faltan.push('loading="lazy" en el iframe del mapa');
      if (!(mapa.getAttribute('title') || '').trim()) faltan.push('title en el iframe del mapa');
    }
    const t = texto(u);
    if (!/CDMX|Ciudad de M[eé]xico|Col\.|C\.P\.|\d{5}/i.test(t)) faltan.push('direccion en texto (CDMX, colonia o codigo postal)');
    if (![...u.querySelectorAll('a')].some((a) => /c[oó]mo llegar/i.test(texto(a)) && /google\.[a-z.]+\/maps|goo\.gl|maps\.app/.test(a.href))) faltan.push('enlace «Como llegar» a Google Maps');
    if (!/horario/i.test(t) || !/de ejemplo/i.test(t)) faltan.push('horario rotulado «de ejemplo»');
    if (faltan.length) add('G05', u, 'ubicacion incompleta, falta: ' + faltan.join('; '));
  }

  // G06 FAQ >= 4
  if (!sec.faq) falta('G06', 'faq');
  else {
    const n = sec.faq.el.querySelectorAll('details, [aria-expanded]').length;
    if (n < 4) add('G06', sec.faq.el, n + ' pregunta(s) en la FAQ; minimo 4');
  }

  // G07 CTA final con WhatsApp >= 48 px
  if (!sec.cta) falta('G07', 'cta');
  else {
    const wa = [...sec.cta.el.querySelectorAll('a[href*="wa.me"],a[href*="api.whatsapp.com"]')].find(pres);
    const alto = wa ? Math.round(wa.getBoundingClientRect().height) : 0;
    if (!sec.cta.el.querySelector('h1,h2,h3') || !wa || alto < 48) add('G07', sec.cta.el, 'el CTA final necesita un encabezado y un enlace de WhatsApp de al menos 48 px de alto (alto actual ' + alto + ' px)');
  }

  // G08 pie
  if (!sec.pie) falta('G08', 'pie');
  else if (texto(sec.pie.el).length < 20 || !sec.pie.el.querySelector('a[href]')) add('G08', sec.pie.el, 'el pie necesita al menos 20 caracteres de texto y un enlace');

  // G09 imagenes en total
  const total = [...document.querySelectorAll('img')].filter((i) => pres(i) && grande(i, 80, 80)).length;
  if (total < 6) add('G09', null, total + ' imagen(es) visibles de al menos 80x80 px en total; minimo 6');

  // G10 scroll nativo en tactil
  const m = window.__maqueta;
  if (movil && (document.documentElement.classList.contains('lenis') || (m && m.lenis))) add('G10', document.documentElement, 'Lenis esta activo en la vista tactil (390 px); crearlo solo con (hover:hover) and (pointer:fine)');

  // G11 scroll ligero
  const todos = [document.documentElement, document.body, ...document.querySelectorAll('body *')];
  const conFijo = todos.filter((e) => /fixed/.test(getComputedStyle(e).backgroundAttachment));
  if (conFijo.length) add('G11', conFijo[0], conFijo.length + ' elemento(s) con background-attachment: fixed (repinta el fondo en cada cuadro del scroll); usar un ::before con position:fixed');
  const blur = todos.filter((e) => { if (!pres(e)) return false; const c = getComputedStyle(e); return (c.backdropFilter && c.backdropFilter !== 'none') || /blur\(/.test(c.filter || ''); });
  if (blur.length > 3) add('G11', blur[0], blur.length + ' elementos con backdrop-filter o filter: blur (maximo 3)');
  const lerp = m && m.lenis && m.lenis.options ? m.lenis.options.lerp : null;
  if (!movil && lerp != null && lerp < 0.15) add('G11', document.documentElement, 'Lenis con lerp ' + lerp + ' (< 0.15) se siente lento; usar 0.2');

  // G13 imagen deformada o mal recortada: tira (alto/ancho > 2 o < 0.33) o recorte/estiramiento fuerte (object-fit cover/fill, proporcion renderizada vs natural > 1.8)
  for (const im of document.querySelectorAll('img')) {
    if (!pres(im)) continue;
    const rr = im.getBoundingClientRect();
    if (rr.width < 80 || !im.complete || !im.naturalWidth || !im.naturalHeight) continue;
    const r = rr.height / rr.width;
    const n = im.naturalHeight / im.naturalWidth;
    const of = getComputedStyle(im).objectFit;
    const rel = Math.max(r / n, n / r);
    const info = Math.round(rr.width) + 'x' + Math.round(rr.height) + ' renderizado, ' + im.naturalWidth + 'x' + im.naturalHeight + ' natural, object-fit ' + of;
    if (r > 2 || r < 0.33) add('G13', im, 'imagen en forma de tira (' + info + '; alto/ancho ' + r.toFixed(2) + '); suele ser height de atributo sin height:auto');
    else if ((of === 'cover' || of === 'fill') && rel > 2.5) add('G13', im, 'imagen deformada o recortada en exceso (' + info + '; proporcion ' + rel.toFixed(2) + 'x la natural)');
    else if ((of === 'cover' || of === 'fill') && rel > 1.8) add('G14', im, 'recorte fuerte, revisa en la captura que se vea el sujeto (' + info + '; proporcion ' + rel.toFixed(2) + 'x la natural)');
  }
  return out;
}

// ---------- solapes de fijos en una altura de scroll ----------
function medirSolapes({ vw, vh, movil, pos }) {
  const H = window.__h;
  const out = [];
  const add = (id, el, detalle, extra = {}) => out.push({ id, selector: H.sel(el), detalle, y: H.absY(el), ...extra });
  const todos = [...document.querySelectorAll('body *')];
  const fijos = todos.filter((e) => {
    const c = getComputedStyle(e);
    if (c.position !== 'fixed' && c.position !== 'sticky') return false;
    if (!H.vis(e)) return false;
    const r = e.getBoundingClientRect();
    if (r.bottom <= 0 || r.top >= vh || r.right <= 0 || r.left >= vw) return false;
    if (c.pointerEvents === 'none' && !(e.innerText || '').trim()) return false;
    const bg = c.backgroundColor;
    const transp = bg === 'rgba(0, 0, 0, 0)' && c.backgroundImage === 'none' && !(e.innerText || '').trim() && !e.querySelector('img,svg,button,a');
    return !transp;
  });
  // solo los de mas alto nivel
  const raiz = fijos.filter((e) => !fijos.some((o) => o !== e && o.contains(e)));
  const area = (r) => Math.max(0, r.width) * Math.max(0, r.height);
  let ocupado = 0;
  const rr = raiz.map((e) => ({ e, r: e.getBoundingClientRect() }));
  for (const { r } of rr) ocupado += area({ width: Math.min(r.right, vw) - Math.max(r.left, 0), height: Math.min(r.bottom, vh) - Math.max(r.top, 0) });
  let ocupadoAncho = 0;
  for (const { r } of rr) if (r.width >= vw * 0.9) ocupadoAncho += area({ width: Math.min(r.right, vw) - Math.max(r.left, 0), height: Math.min(r.bottom, vh) - Math.max(r.top, 0) });
  if (movil && ocupado / (vw * vh) > 0.25) add('B09', raiz[0], `elementos fijos ocupan ${(ocupado / (vw * vh) * 100).toFixed(0)} % del viewport (> 25 %)`);
  for (const { e, r } of rr) {
    if (movil && r.top < vh * 0.3 && r.height > 64 && /header|nav/i.test(e.tagName + ' ' + e.className) && r.height > 64) add('B08', e, `header fijo de ${Math.round(r.height)} px (> 64)`);
    const c = getComputedStyle(e);
    if (movil && r.bottom > vh - 4 && r.top > vh * 0.4 && !/env\(safe-area/.test(e.style.cssText + ' ' + (e.getAttribute('style') || ''))) { /* B07 se revisa por CSS abajo */ }
  }
  const inferiores = rr.filter(({ r }) => r.top > vh * 0.5 && r.bottom >= vh - 2);
  if (movil && inferiores.length > 1) add('B05', inferiores[0].e, `${inferiores.length} elementos fijos inferiores a la vez (barra y flotante)`, {});
  for (let i = 0; i < rr.length; i++) for (let j = i + 1; j < rr.length; j++) {
    const a = rr[i].r, b = rr[j].r;
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 4 && h > 4) add('B10', rr[i].e, `se solapa con ${H.sel(rr[j].e)} (${Math.round(w)}x${Math.round(h)} px)`);
  }
  // contenido tapado
  const contenido = todos.filter((e) => e.matches('h1,h2,h3,h4,a[href],button,input,select,textarea,p,li,[role=button],img') && H.vis(e) && !raiz.some((f) => f.contains(e) || e.contains(f)));
  let n = 0;
  for (const e of contenido) {
    if (n >= 12) break;
    const r = e.getBoundingClientRect();
    if (r.bottom <= 0 || r.top >= vh) continue;
    for (const { e: f, r: fr } of rr) {
      const w = Math.min(r.right, fr.right) - Math.max(r.left, fr.left), h = Math.min(r.bottom, fr.bottom) - Math.max(r.top, fr.top);
      if (w <= 2 || h <= 2) continue;
      const frac = (w * h) / Math.max(1, r.width * r.height);
      const cx = Math.min(Math.max(r.left + r.width / 2, 0), vw - 1), cy = Math.min(Math.max(r.top + r.height / 2, 0), vh - 1);
      const top = document.elementFromPoint(cx, cy);
      const tapado = top && (f === top || f.contains(top));
      const esCta = e.matches('a[href],button,input,[role=button]') || e.matches('h1,h2,h3,h4');
      // B11 solo es fallo en primera pantalla, final de pagina, fijos > 25 % del alto o elemento con foco; a media pagina un fijo de borde que pasa por encima no se reporta
      const enFoco = document.activeElement && (document.activeElement === e || e.contains(document.activeElement));
      if (!(pos === 'arriba' || pos === 'abajo' || ocupadoAncho / (vw * vh) > 0.25 || enFoco)) continue;
      // primera pantalla (scrollY = 0): una barra inferior siempre tapa el fondo; solo es fallo si tapa el h1 o un enlace/boton del hero fuera de tablas y listas de datos
      if (pos === 'arriba' && !enFoco && !(ocupadoAncho / (vw * vh) > 0.25)) {
        const h1p = document.querySelector('h1');
        const hero = h1p ? (h1p.closest('section') || h1p.parentElement) : null;
        const esHero = e === h1p || (e.matches('a[href],button,[role=button]') && hero && hero.contains(e) && !e.closest('table,dl'));
        if (!esHero) continue;
      }
      if (tapado && frac > 0.3 && (esCta || (e.innerText || '').trim().length > 3)) {
        add('B11', e, `tapado por ${H.sel(f)} (${Math.round(frac * 100)} % de su area; texto «${(e.innerText || e.alt || '').trim().slice(0, 30)}»)`); n++; break;
      } else if (frac > 0.5 && esCta && (e.innerText || '').trim().length > 3) {
        add('B11', e, `solapado por ${H.sel(f)} (${Math.round(frac * 100)} % de su area; texto «${(e.innerText || '').trim().slice(0, 30)}»)`, { sev: 'advertencia' }); n++; break;
      }
    }
  }
  return out;
}

// ---------- metricas de carga ----------
function leerMetricas() {
  const m = window.__m, H = window.__h;
  const out = [];
  const lcpT = m.lcp ? Math.round(m.lcp.startTime) : null;
  const dat = { cls: +m.cls.toFixed(3), lcp_ms: lcpT, long_tasks: m.long.length, long_max_ms: m.long.reduce((a, b) => Math.max(a, b.d), 0), errores: m.errores.length };
  if (m.lcp && m.lcp.element) {
    const el = m.lcp.element;
    dat.lcp_elemento = H.sel(el);
    if (el.tagName === 'IMG') {
      if (el.loading === 'lazy') out.push({ id: 'C04', selector: H.sel(el), detalle: 'imagen del LCP con loading="lazy"', y: H.absY(el) });
      if (el.getAttribute('fetchpriority') !== 'high') out.push({ id: 'C04', selector: H.sel(el), detalle: 'imagen del LCP sin fetchpriority="high"', y: H.absY(el), sev: 'advertencia' });
      if (el.getAttribute('data-src') && !el.getAttribute('src')) out.push({ id: 'C05', selector: H.sel(el), detalle: 'imagen del LCP solo con data-src', y: H.absY(el) });
    }
  }
  if (lcpT > 4000) out.push({ id: 'C01', selector: dat.lcp_elemento || '', detalle: `LCP ${lcpT} ms (> 4000; orientativo, laboratorio local)`, y: null });
  else if (lcpT > 2500) out.push({ id: 'C01', selector: dat.lcp_elemento || '', detalle: `LCP ${lcpT} ms (2500-4000; orientativo)`, y: null, sev: 'advertencia' });
  if (m.cls > 0.25) out.push({ id: 'C02', selector: '', detalle: `CLS ${m.cls.toFixed(3)} (> 0.25)`, y: null });
  else if (m.cls > 0.1) out.push({ id: 'C02', selector: '', detalle: `CLS ${m.cls.toFixed(3)} (> 0.1)`, y: null, sev: 'advertencia' });
  if (m.cls > 0.1) {
    const top = [...m.shifts].sort((a, b) => b.v - a.v).slice(0, 3);
    top.forEach((s) => out.push({ id: 'C11', selector: s.nodos.map((n) => H.sel(n)).join(' , '), detalle: `desplazamiento de ${s.v.toFixed(3)} a los ${s.t} ms`, y: s.nodos[0] ? H.absY(s.nodos[0]) : null, sev: 'advertencia' }));
  }
  if (m.long.length) out.push({ id: 'C03', selector: '', detalle: `${m.long.length} long tasks > 50 ms durante carga y scroll (max ${dat.long_max_ms} ms)`, y: null, sev: 'advertencia' });
  dat.canvas = m.canvas.map((c) => ({ t_creacion_ms: c.t, tipo: c.tipo }));
  return { hallazgos: out, datos: dat, lcpT };
}

// ---------- 3D ----------
function medir3D({ vw, vh, lcpT }) {
  const m = window.__m, H = window.__h;
  const out = [];
  const lienzos = m.canvas.map((c) => c.el).filter((e) => e.isConnected);
  const datos = { lienzos: lienzos.length };
  lienzos.forEach((cv, i) => {
    const r = cv.getBoundingClientRect();
    const dpr = r.width ? cv.width / r.width : 0;
    datos['canvas' + i] = { selector: H.sel(cv), dpr_efectivo: +dpr.toFixed(2), px: `${cv.width}x${cv.height}` };
    if (dpr > 2.05) out.push({ id: 'F14', selector: H.sel(cv), detalle: `DPR efectivo ${dpr.toFixed(2)} (> 2; tope recomendado 2, meta 1.5 en movil)`, y: H.absY(cv) });
    const t = m.canvas.find((c) => c.el === cv).t;
    if (lcpT && t < lcpT) out.push({ id: 'F12', selector: H.sel(cv), detalle: `canvas WebGL creado a ${t} ms, antes del LCP (${lcpT} ms): deberia montarse despues`, y: H.absY(cv) });
    const cont = cv.closest('section,header,main') || cv.parentElement;
    const poster = cont && ([...cont.querySelectorAll('img,picture,video[poster]')].some((x) => !cv.contains(x)) || getComputedStyle(cont).backgroundImage !== 'none' || cv.textContent.trim().length > 0);
    if (!poster) out.push({ id: 'F12', selector: H.sel(cv), detalle: 'no se detecta poster ni fallback junto al canvas (best effort)', y: H.absY(cv) });
    const c = getComputedStyle(cv);
    if ((c.position === 'fixed' || c.position === 'absolute') && c.pointerEvents !== 'none') out.push({ id: 'F17', selector: H.sel(cv), detalle: 'canvas posicionado sin pointer-events: none (puede bloquear clics)', y: H.absY(cv) });
  });
  return { hallazgos: out, datos };
}

// ---------- utilidades Node ----------
const pausa = (ms) => new Promise((r) => setTimeout(r, ms));
const todosHallazgos = [];
const capturas = [];
const datosPorVista = {};
const vistos = new Set();

function registrar(vista, h, secciones, capturaPorDefecto) {
  const sev = h.sev || (OFICIAL.has(h.id) ? 'fallo' : 'advertencia');
  const clave = [vista, h.id, h.selector, h.detalle].join('|');
  if (vistos.has(clave)) return;
  vistos.add(clave);
  let captura = h.captura || capturaPorDefecto;
  if (h.y != null && !h.captura && secciones) {
    const s = secciones.find((x) => h.y >= x.top - 2 && h.y < x.bottom);
    if (s) captura = s.archivo;
  }
  todosHallazgos.push({ id: h.id, severidad: sev, viewport: vista, selector: h.selector || '', detalle: h.detalle, captura });
}

// ---------- scroll determinista y comprobacion del h1 (2026-11-30, hero en blanco de D1) ----------
// html{scroll-behavior:smooth} hace que window.scrollTo(0, y) tarde ~1 s: una captura tomada a mitad del viaje
// parece una pagina rota (hero en blanco, cabecera y barra fijas a la vez). irA() salta sin animacion y espera a que
// scrollY deje de cambiar y a que terminen el scrub de ScrollTrigger y los fundidos (~0.5 s).
async function irA(page, y) {
  await page.evaluate((v) => window.scrollTo({ top: v, left: 0, behavior: 'instant' }), y);
  let previo = -1, estables = 0;
  for (let i = 0; i < 40 && estables < 4; i++) {
    await pausa(150);
    const actual = await page.evaluate(() => Math.round(window.scrollY));
    if (actual === previo) estables++; else { estables = 0; previo = actual; }
  }
  await pausa(900);
}

// D11: primera pantalla (scrollY = 0) con el h1 visible. Se mide al cargar y al volver arriba.
function medirH1({ vw, vh }) {
  const h1 = document.querySelector('h1');
  const y = Math.round(window.scrollY);
  if (!h1) return { ok: false, y, detalle: 'no hay h1 en la pagina' };
  const r = h1.getBoundingClientRect();
  const c = getComputedStyle(h1);
  let op = 1;
  for (let e = h1; e && e.nodeType === 1; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity);
  const enPantalla = r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < vh && r.right > 0 && r.left < vw;
  const ok = y <= 24 && enPantalla && c.display !== 'none' && c.visibility !== 'hidden' && op > 0.5;
  return { ok, y, detalle: `scrollY ${y}, h1 ${enPantalla ? 'en' : 'fuera de'} pantalla (top ${Math.round(r.top)}, alto ${Math.round(r.height)}), visibility ${c.visibility}, opacidad efectiva ${op.toFixed(2)}` };
}
async function comprobarH1(page, vp, etapa, captura, tope = 6000) {
  const arg = { vw: vp.width, vh: vp.height };
  let m = await page.evaluate(medirH1, arg);
  for (let t = 0; !m.ok && t < tope; t += 250) { await pausa(250); m = await page.evaluate(medirH1, arg); }
  if (!m.ok) registrar(vp.nombre, { id: 'D11', selector: 'h1', detalle: `primera pantalla sin h1 visible ${etapa} (tras ${tope} ms): ${m.detalle}`, captura }, null, captura);
  return m;
}

async function recorrer(page, vh) {
  let y = 0, pasos = 0, alto = 0;
  while (pasos++ < 80) {
    alto = await page.evaluate(() => document.documentElement.scrollHeight);
    if (y >= alto - vh) break;
    y += Math.round(vh * 0.7);
    await page.evaluate((v) => window.scrollTo(0, v), y);
    await pausa(150);
  }
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  await pausa(300);
  await page.evaluate(async () => {
    await Promise.race([Promise.all([...document.images].map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; })))), new Promise((r) => setTimeout(r, 4000))]);
  });
}

const navegador = await chromium.launch({ headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const consola = [];

async function nuevaPagina(vp, reducido) {
  const ctx = await navegador.newContext({
    viewport: { width: vp.width, height: vp.height },
    deviceScaleFactor: vp.dpr, isMobile: vp.movil, hasTouch: vp.movil,
    reducedMotion: reducido ? 'reduce' : 'no-preference', locale: 'es-MX', timezoneId: 'America/Mexico_City',
  });
  const page = await ctx.newPage();
  await page.addInitScript(INIT);
  page.on('pageerror', (e) => consola.push({ vista: vp.nombre + (reducido ? '-reducido' : ''), tipo: 'pageerror', texto: String(e.message).slice(0, 200) }));
  page.on('console', (m) => { if (m.type() === 'error') consola.push({ vista: vp.nombre + (reducido ? '-reducido' : ''), tipo: 'console.error', texto: m.text().slice(0, 200) }); });
  await page.goto(url, { waitUntil: 'load', timeout: 45000 });
  await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
  await pausa(800);
  return { ctx, page };
}

for (const vp of VIEWPORTS) {
  const dir = path.join(salida, vp.nombre);
  fs.mkdirSync(dir, { recursive: true });
  const rel = (f) => path.join(vp.nombre, f);
  const { ctx, page } = await nuevaPagina(vp, false);
  const arg = { vw: vp.width, vh: vp.height, movil: vp.movil };

  // metricas de carga se leen antes de interactuar
  const met = await page.evaluate(leerMetricas);
  await comprobarH1(page, vp, 'al cargar la pagina', rel('scroll-arriba.png'));
  await recorrer(page, vp.height);
  await page.evaluate(() => window.scrollTo(0, 0));
  await pausa(500);

  // capturas: pagina completa y secciones
  const alto = await page.evaluate(() => Math.ceil(document.documentElement.scrollHeight));
  await page.screenshot({ path: path.join(dir, 'pagina-completa.png'), fullPage: true, scale: 'css', timeout: 60000 }).catch((e) => consola.push({ vista: vp.nombre, tipo: 'captura', texto: String(e.message).slice(0, 150) }));
  capturas.push(rel('pagina-completa.png'));
  const secs = await page.evaluate(() => {
    const H = window.__h;
    return [...document.querySelectorAll('header,section,footer,main > div')]
      .filter((e) => H.vis(e) && e.getBoundingClientRect().height > 40 && e.getBoundingClientRect().width > 200)
      .map((e) => { const r = e.getBoundingClientRect(); return { sel: H.sel(e), x: Math.max(0, Math.round(r.left)), top: Math.round(r.top + window.scrollY), height: Math.round(r.height), width: Math.round(Math.min(r.width, document.documentElement.clientWidth)) }; })
      .slice(0, 30);
  });
  const secciones = [];
  let k = 0;
  for (const s of secs) {
    k++;
    const archivo = rel(`seccion-${String(k).padStart(2, '0')}.png`);
    try {
      const h = Math.min(s.height, 6000);
      await page.screenshot({ path: path.join(salida, archivo), fullPage: true, scale: 'css', clip: { x: s.x, y: s.top, width: s.width, height: Math.max(1, Math.min(h, alto - s.top)) }, timeout: 30000 });
      secciones.push({ archivo, top: s.top, bottom: s.top + s.height, sel: s.sel });
      capturas.push(archivo);
    } catch (e) { consola.push({ vista: vp.nombre, tipo: 'captura-seccion', texto: s.sel + ': ' + String(e.message).slice(0, 100) }); }
  }
  // mas especifica primero (secciones mas bajas en alto)
  secciones.sort((a, b) => (a.bottom - a.top) - (b.bottom - b.top));

  // tres alturas de scroll
  const maxScroll = Math.max(0, alto - vp.height);
  const alturas = [['arriba', 0], ['medio', Math.round(maxScroll / 2)], ['abajo', maxScroll]];
  for (const [nom, y] of alturas) {
    await irA(page, y);
    const archivo = rel(`scroll-${nom}.png`);
    if (nom === 'arriba') await comprobarH1(page, vp, 'al volver arriba tras recorrer la pagina', archivo, 3000);
    await page.screenshot({ path: path.join(salida, archivo), scale: 'css' }).catch(() => {});
    capturas.push(archivo);
    const sol = await page.evaluate(medirSolapes, { ...arg, pos: nom });
    sol.forEach((h) => registrar(vp.nombre, { ...h, captura: archivo }, null, archivo));
  }
  await irA(page, 0);

  // mediciones estaticas
  const est = await page.evaluate(medirEstatico, arg);
  est.forEach((h) => registrar(vp.nombre, h, secciones, rel('pagina-completa.png')));
  met.hallazgos.forEach((h) => registrar(vp.nombre, h, secciones, rel('pagina-completa.png')));

  // perfil landing (G01-G14): solo con --perfil landing
  if (perfil === 'landing') {
    const estd = await page.evaluate(medirEstandar, arg);
    estd.forEach((h) => registrar(vp.nombre, h, secciones, rel('pagina-completa.png')));
  }

  // F10: fluidez del scroll en escritorio (solo alarma en headless)
  let fluidez = null;
  if (!vp.movil) {
    fluidez = await page.evaluate(async ({ vh }) => {
      const dts = []; let prev = performance.now(); let sigue = true;
      const tick = (n) => { dts.push(n - prev); prev = n; if (sigue) requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
      const tope = Math.max(0, document.documentElement.scrollHeight - vh);
      for (let i = 1; i <= 40; i++) { window.scrollTo({ top: Math.round(tope * i / 40), left: 0, behavior: 'instant' }); await new Promise((r) => setTimeout(r, 50)); }
      sigue = false; dts.shift(); dts.sort((a, b) => a - b);
      return { cuadros: dts.length, mediana: Math.round(dts[dts.length >> 1] || 0), p95: Math.round(dts[Math.floor(dts.length * 0.95)] || 0) };
    }, { vh: vp.height });
    await irA(page, 0);
    if (fluidez.p95 > 50) registrar(vp.nombre, { id: 'F10', selector: '', detalle: `p95 del intervalo entre cuadros ${fluidez.p95} ms (> 50) al recorrer la pagina a ${vp.width} px; mediana ${fluidez.mediana} ms (en headless es solo alarma)`, captura: rel('scroll-arriba.png') }, null, rel('pagina-completa.png'));
  }

  // 3D
  const d3 = await page.evaluate(medir3D, { ...arg, lcpT: met.lcpT });
  d3.hallazgos.forEach((h) => registrar(vp.nombre, h, secciones, rel('pagina-completa.png')));
  if (d3.datos.lienzos > 0) {
    // pausa fuera de pantalla (best effort): rAF dentro y fuera de vista
    try {
      const f = await page.evaluate(async ({ vh }) => {
        const m = window.__m;
        const cv = m.canvas.map((c) => c.el).find((e) => e.isConnected);
        const dentro = async () => { const a = m.raf; await new Promise((r) => setTimeout(r, 1000)); return m.raf - a; };
        window.scrollTo(0, Math.max(0, cv.getBoundingClientRect().top + window.scrollY - 40));
        await new Promise((r) => setTimeout(r, 400));
        const visible = await dentro();
        window.scrollTo(0, document.documentElement.scrollHeight);
        await new Promise((r) => setTimeout(r, 400));
        const r = cv.getBoundingClientRect();
        const fuera = r.bottom < 0 || r.top > vh;
        const oculto = fuera ? await dentro() : null;
        return { visible, oculto, fuera };
      }, { vh: vp.height });
      d3.datos.pausa_fuera = f;
      if (f.fuera && f.oculto != null && f.oculto >= 30 && f.oculto > f.visible * 0.7)
        registrar(vp.nombre, { id: 'F13', selector: d3.datos.canvas0 ? d3.datos.canvas0.selector : 'canvas', detalle: `rAF sigue a ${f.oculto}/s con el canvas fuera de vista (${f.visible}/s a la vista); best effort, puede ser otro bucle (Lenis/GSAP)` }, secciones, rel('pagina-completa.png'));
    } catch (e) { d3.datos.pausa_fuera = 'error: ' + String(e.message).slice(0, 80); }
  }

  // axe (reglas por tag y target-size aparte)
  try {
    await page.evaluate(() => window.scrollTo(0, 0));
    const MAPA = { 'color-contrast': 'A01', 'meta-viewport': 'A07', 'image-alt': 'A18', 'target-size': 'B01' };
    for (const constructor of [
      () => new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']),
      () => new AxeBuilder({ page }).withRules(['target-size']),
    ]) {
      const r = await constructor().analyze();
      for (const v of r.violations) for (const n of v.nodes.slice(0, 6)) {
        const id = MAPA[v.id] || 'AXE:' + v.id;
        const sev = MAPA[v.id] ? undefined : (v.impact === 'serious' || v.impact === 'critical' ? 'fallo' : 'advertencia');
        registrar(vp.nombre, { id, sev, selector: Array.isArray(n.target) ? n.target.join(' ') : String(n.target), detalle: `axe ${v.id} (${v.impact}): ${(n.failureSummary || v.help).split('\n').slice(0, 2).join(' ').slice(0, 220)}` }, secciones, rel('pagina-completa.png'));
      }
    }
  } catch (e) { consola.push({ vista: vp.nombre, tipo: 'axe', texto: String(e.message).slice(0, 150) }); }

  datosPorVista[vp.nombre] = { ...met.datos, alto_pagina: alto, ...d3.datos, secciones: secciones.length, fluidez_scroll: fluidez };
  await ctx.close();

  // pasada con prefers-reduced-motion: reduce
  {
    const { ctx: c2, page: p2 } = await nuevaPagina(vp, true);
    const dir2 = path.join(salida, 'reducido-' + vp.nombre);
    fs.mkdirSync(dir2, { recursive: true });
    await recorrer(p2, vp.height);
    await irA(p2, 0);
    const arch = path.join('reducido-' + vp.nombre, 'pagina-completa.png');
    await comprobarH1(p2, vp, 'con movimiento reducido al volver arriba', arch, 3000);
    await p2.screenshot({ path: path.join(salida, arch), fullPage: true, scale: 'css', timeout: 60000 }).catch(() => {});
    capturas.push(arch);
    const inf = await p2.evaluate(() => {
      const H = window.__h;
      const infinitas = document.getAnimations().filter((a) => a.playState === 'running' && a.effect && a.effect.getComputedTiming().iterations === Infinity && a.effect.target);
      const ocultos = [...document.querySelectorAll('body *')].filter((e) => { const r = e.getBoundingClientRect(); return r.height > 20 && r.width > 20 && getComputedStyle(e).opacity === '0' && getComputedStyle(e).display !== 'none' && ((e.innerText || '').trim() || e.querySelector('img')) && !e.closest('[aria-hidden=true]'); });
      const cvs = window.__m.canvas.length;
      return { infinitas: infinitas.map((a) => H.sel(a.effect.target)), ocultos: ocultos.slice(0, 10).map((e) => H.sel(e)), canvas: cvs, raf: 0 };
    });
    inf.infinitas.slice(0, 8).forEach((s) => registrar(vp.nombre, { id: 'F05', selector: s, detalle: 'con prefers-reduced-motion: reduce sigue habiendo una animacion infinita en ejecucion', captura: arch }, null, arch));
    inf.ocultos.forEach((s) => registrar(vp.nombre, { id: 'F05', selector: s, detalle: 'con prefers-reduced-motion: reduce el elemento queda con opacity: 0 (contenido que depende de la animacion para aparecer)', captura: arch }, null, arch));
    if (inf.canvas > 0) {
      const f = await p2.evaluate(async () => { const m = window.__m; const a = m.raf; await new Promise((r) => setTimeout(r, 1000)); return m.raf - a; });
      datosPorVista[vp.nombre].reducido_raf_por_s = f;
      if (f >= 30) registrar(vp.nombre, { id: 'F18', selector: 'canvas', detalle: `con reduced-motion el canvas 3D sigue con ~${f} rAF/s (deberia mostrar poster o frame estatico; best effort)`, captura: arch }, null, arch);
    }
    datosPorVista[vp.nombre].reducido = inf;
    await c2.close();
  }
}

// A06 reflow a 320 px
{
  const ctx = await navegador.newContext({ viewport: { width: 320, height: 640 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const page = await ctx.newPage();
  await page.addInitScript(INIT);
  await page.goto(url, { waitUntil: 'load', timeout: 45000 }).catch(() => {});
  await page.waitForLoadState('networkidle', { timeout: 6000 }).catch(() => {});
  await pausa(600);
  const o = await page.evaluate(() => { const d = document.documentElement; return { sw: d.scrollWidth, cw: d.clientWidth }; });
  datosPorVista['reflow-320'] = o;
  if (o.sw > o.cw + 1) registrar('movil-320', { id: 'A06', selector: 'html', detalle: `scrollWidth ${o.sw} > ${o.cw} a 320 px` }, null, 'movil-390/pagina-completa.png');
  await ctx.close();
}

await navegador.close();
if (servidor) servidor.close();

consola.forEach((c) => { if (c.tipo === 'pageerror' || c.tipo === 'console.error') registrar(c.vista, { id: 'CONSOLA', sev: 'advertencia', selector: '', detalle: `${c.tipo}: ${c.texto}` }, null, ''); });

const resumen = { fallo: 0, advertencia: 0 };
todosHallazgos.forEach((h) => resumen[h.severidad]++);
const porId = {};
todosHallazgos.forEach((h) => { porId[h.id] = (porId[h.id] || 0) + 1; });
const resultado = {
  objetivo: url, origen: objetivo, perfil: perfil || 'nucleo', fecha: new Date().toISOString(), salida,
  resumen, hallazgos_por_regla: porId, datos: datosPorVista, consola: consola.slice(0, 30),
  capturas, hallazgos: todosHallazgos,
};
fs.writeFileSync(path.join(salida, 'mediciones.json'), JSON.stringify(resultado, null, 2));
console.log(`Salida: ${salida}`);
console.log(`Hallazgos: ${resumen.fallo} fallo(s), ${resumen.advertencia} advertencia(s)`);
console.log(`Capturas: ${capturas.length} · mediciones: ${path.join(salida, 'mediciones.json')}`);
