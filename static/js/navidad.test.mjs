// Prueba el COMPORTAMIENTO de la nieve de Navidad con el reloj simulado: corre
// navidad.js en un documento falso a distintas horas, con y sin la clase
// tema-navidad que pone el servidor, y mira si nevo (canvas), si la nieve deja
// pasar los toques y si se detiene al bajar.
// Lo fijo (franja, guirnalda, gorro) lo decide el servidor: core/tests_navidad.py.
// Uso: node navidad.test.mjs navidad.js   (sale con 1 si algo falla)
import fs from 'node:fs';
const src = fs.readFileSync(process.argv[2], 'utf8');
const FechaReal = Date;

function entorno(cuando, { reducido = false, ancho = 390, alto = 844, servidor = true } = {}) {
  const fijo = new FechaReal(cuando).getTime();
  class FechaFalsa extends FechaReal {
    constructor(...a) { if (a.length) super(...a); else super(fijo); }
    static now() { return fijo; }
  }

  // El servidor pone html.tema-navidad dentro de la ventana.
  const clases = new Set(servidor ? ['tema-navidad'] : []);
  const cuadros = [];
  const oyentes = {};
  const dibujo = { arc: 0, stroke: 0, clear: 0, color: 0 };
  const agregados = [];

  const ctx = {
    setTransform() {}, clearRect() { dibujo.clear += 1; }, beginPath() {},
    arc() { dibujo.arc += 1; }, fill() {}, moveTo() {}, lineTo() {},
    stroke() { dibujo.stroke += 1; },
    strokeStyle: '', lineWidth: 1, lineCap: 'butt',
  };
  let relleno = '';
  Object.defineProperty(ctx, 'fillStyle', {
    get: () => relleno,
    set: (v) => { relleno = v; dibujo.color += 1; },
  });
  const attrs = {};
  const lienzo = {
    tagName: 'CANVAS', className: '', width: 0, height: 0,
    style: { cssText: '' },
    setAttribute: (a, v) => { attrs[a] = String(v); },
    getAttribute: (a) => (a in attrs ? attrs[a] : null),
    getContext: (tipo) => (tipo === '2d' ? ctx : null),
  };

  const window = {
    devicePixelRatio: 2, innerWidth: ancho, innerHeight: alto, scrollY: 0,
    matchMedia: (q) => ({ matches: reducido && /prefers-reduced-motion:\s*reduce/.test(q) }),
    requestAnimationFrame: (fn) => { cuadros.push(fn); return cuadros.length; },
    addEventListener: (t, fn) => { (oyentes[t] = oyentes[t] || []).push(fn); },
  };
  const document = {
    hidden: false,
    documentElement: {
      clientWidth: ancho,
      classList: { add: (c) => clases.add(c), contains: (c) => clases.has(c) },
    },
    body: { appendChild: (el) => { agregados.push(el); return el; } },
    createElement: (tag) => (tag === 'canvas' ? lienzo : { style: {}, setAttribute() {} }),
    addEventListener: (t, fn) => { (oyentes[t] = oyentes[t] || []).push(fn); },
  };
  let reloj = 1000;
  const performance = { now: () => reloj };
  // Azar con semilla: la prueba da lo mismo en cada corrida.
  let semilla = 12345;
  const MathFijo = Object.create(Math);
  MathFijo.random = () => { semilla = (semilla * 1103515245 + 12345) % 2147483648; return semilla / 2147483648; };

  new Function('window', 'document', 'Date', 'performance', 'Math', src)(window, document, FechaFalsa, performance, MathFijo);

  return {
    nieve: agregados.find((el) => el === lienzo) || null,
    lienzo, attrs, dibujo, cuadros, oyentes, window,
    // Cuantos copos dibuja un cuadro: cada copo pone su color una vez.
    copos() {
      const antes = dibujo.color;
      const fn = cuadros.shift();
      if (!fn) return 0;
      reloj += 16;
      fn(reloj);
      return dibujo.color - antes;
    },
    // Corre n cuadros de animacion, 16 ms cada uno.
    avanzar(n) {
      for (let i = 0; i < n; i++) {
        const fn = cuadros.shift();
        if (!fn) return i;
        reloj += 16;
        fn(reloj);
      }
      return n;
    },
  };
}

let ok = 0;
let total = 0;
function revisar(nombre, condicion, detalle = '') {
  total += 1;
  ok += condicion ? 1 : 0;
  console.log(`  ${condicion ? 'OK  ' : 'FALLA'} ${nombre}${condicion ? '' : '  -> ' + detalle}`);
}

// --- La ventana: 16-11-2026 00:00:00 a 26-12-2026 23:59:59, hora de Chile ---
// Aunque el HTML traiga la clase (pagina guardada en cache, reloj del servidor
// corrido), fuera de fecha no nieva.
const apagada = [
  ['2026-11-15T23:59:59-03:00', 'un segundo antes del 16-11'],
  ['2026-11-15T12:00:00-03:00', 'el 15-11'],
  ['2026-12-27T00:00:00-03:00', 'el 27-12 a las 00:00'],
  ['2026-12-27T12:00:00-03:00', 'el 27-12 a mediodia'],
  ['2027-11-20T12:00:00-03:00', 'la Navidad del 2027 (la fecha es fija, no se repite sola)'],
];
for (const [cuando, nombre] of apagada) {
  const e = entorno(cuando);
  revisar(`sin nieve ${nombre}`, !e.nieve && e.cuadros.length === 0, `nieve=${!!e.nieve}`);
}

const encendida = [
  ['2026-11-16T00:00:00-03:00', 'el 16-11 a las 00:00'],
  ['2026-11-17T10:00:00-03:00', 'el 17-11'],
  ['2026-12-24T23:00:00-03:00', 'Nochebuena'],
  ['2026-12-26T23:59:59-03:00', 'el 26-12 a las 23:59:59'],
];
for (const [cuando, nombre] of encendida) {
  const e = entorno(cuando);
  revisar(`nieva ${nombre}`, !!e.nieve, `nieve=${!!e.nieve}`);
}

// Si el servidor no encendio la Navidad (sin la clase), el script no hace nada.
{
  const e = entorno('2026-11-20T12:00:00-03:00', { servidor: false });
  revisar('sin la clase del servidor no nieva', !e.nieve && e.cuadros.length === 0, `nieve=${!!e.nieve}`);
}

// --- La nieve no tapa nada y no mueve el layout ---
{
  const e = entorno('2026-11-20T12:00:00-03:00');
  const css = e.lienzo.style.cssText.replace(/\s+/g, '');
  revisar('la nieve deja pasar los toques (pointer-events:none)', css.includes('pointer-events:none'), css);
  revisar('la nieve va fija, fuera del flujo (no mueve el layout)', css.includes('position:fixed'), css);
  revisar('la nieve queda bajo el menu (1050) y el WhatsApp flotante (999)',
    /z-index:(\d+)/.test(css) && Number(css.match(/z-index:(\d+)/)[1]) < 999, css);
  revisar('la nieve es invisible para lectores de pantalla', e.attrs['aria-hidden'] === 'true', JSON.stringify(e.attrs));
  revisar('el canvas cubre la pantalla (390 x 844 en CSS, x2 por la densidad)',
    e.lienzo.style.width === '390px' && e.lienzo.style.height === '844px' && e.lienzo.width === 780,
    `${e.lienzo.style.width} ${e.lienzo.style.height} ${e.lienzo.width}`);

  const corridos = e.avanzar(30);
  revisar('nieva: 30 cuadros dibujan copos', corridos === 30 && e.dibujo.arc > 0, `cuadros=${corridos} arcos=${e.dibujo.arc}`);
  revisar('hay copos dibujados con brazos, no solo puntos', e.dibujo.stroke > 0, `trazos=${e.dibujo.stroke}`);
  revisar('la v2 tiene mas nieve: 40 copos como minimo en el celular', e.copos() >= 40, `copos=${e.copos()}`);

  // Al bajar mas alla de la primera pantalla la nieve se apaga y deja de pedir cuadros.
  e.window.scrollY = 2000;
  e.avanzar(1);
  revisar('al bajar, la nieve se desvanece del todo', Number(e.lienzo.style.opacity) === 0, e.lienzo.style.opacity);
  revisar('al bajar, la animacion se detiene (no gasta bateria)', e.cuadros.length === 0, `pendientes=${e.cuadros.length}`);

  // Y vuelve al subir.
  e.window.scrollY = 0;
  (e.oyentes.scroll || []).forEach((fn) => fn({}));
  revisar('al volver arriba, vuelve a nevar', e.cuadros.length === 1, `pendientes=${e.cuadros.length}`);

  // La barra de direcciones del celular cambia el alto al hacer scroll: no se
  // redimensiona el canvas por eso (borraria y reservaria memoria en pleno scroll).
  e.window.innerHeight = 900;
  (e.oyentes.resize || []).forEach((fn) => fn({}));
  revisar('no se redimensiona por la barra del celular', e.lienzo.style.height === '844px', e.lienzo.style.height);
  // Pero si cambia de verdad (girar el telefono), si.
  e.window.innerHeight = 390;
  (e.oyentes.resize || []).forEach((fn) => fn({}));
  revisar('al girar el telefono el canvas se ajusta', e.lienzo.style.height === '390px', e.lienzo.style.height);
}

// --- Quien pidio menos movimiento no ve nieve ---
{
  const e = entorno('2026-11-20T12:00:00-03:00', { reducido: true });
  revisar('con menos movimiento: sin nieve ni animacion', !e.nieve && e.cuadros.length === 0,
    `nieve=${!!e.nieve} cuadros=${e.cuadros.length}`);
}

console.log(`\n${ok}/${total} OK`);
process.exit(ok === total ? 0 : 1);
