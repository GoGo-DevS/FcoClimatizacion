// Prueba el COMPORTAMIENTO de la nieve de Navidad con el reloj simulado: corre
// navidad.js en un documento falso a distintas horas, con y sin la clase
// tema-navidad que pone el servidor, y mira si nevo (canvas), si la nieve deja
// pasar los toques y si se detiene al bajar.
// v2.1 (17-11, "que no quede pesada"): tambien cuida lo que cuesta. Canvas a
// 1x, tope de copos, 30 cuadros por segundo, nieve congelada durante el
// scroll, sin rehacer el canvas por la barra del celular y arranque despues
// de "load" + 1,2 s.
// Lo fijo (franja, guirnalda, gorro) lo decide el servidor: core/tests_navidad.py.
// Uso: node navidad.test.mjs navidad.js   (sale con 1 si algo falla)
import fs from 'node:fs';
const src = fs.readFileSync(process.argv[2], 'utf8');
const FechaReal = Date;
const CUADRO = 1000 / 60;   // una pantalla de 60 Hz

function entorno(cuando, { reducido = false, ancho = 390, alto = 844, servidor = true, cargar = true,
                           estado = 'interactive', dpr = 2 } = {}) {
  const fijo = new FechaReal(cuando).getTime();
  class FechaFalsa extends FechaReal {
    constructor(...a) { if (a.length) super(...a); else super(fijo); }
    static now() { return fijo; }
  }

  // El servidor pone html.tema-navidad dentro de la ventana.
  const clases = new Set(servidor ? ['tema-navidad'] : []);
  const cuadros = [];
  const oyentes = {};
  const relojes = [];   // window.setTimeout
  const ocios = [];     // window.requestIdleCallback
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
  // Cada asignacion de width/height borra el canvas y pide memoria: se cuentan.
  const medida = { width: 0, height: 0, asignaciones: 0 };
  const lienzo = {
    tagName: 'CANVAS', className: '',
    style: { cssText: '' },
    setAttribute: (a, v) => { attrs[a] = String(v); },
    getAttribute: (a) => (a in attrs ? attrs[a] : null),
    getContext: (tipo) => (tipo === '2d' ? ctx : null),
  };
  for (const k of ['width', 'height']) {
    Object.defineProperty(lienzo, k, {
      get: () => medida[k],
      set: (v) => { medida[k] = v; medida.asignaciones += 1; },
    });
  }

  const window = {
    devicePixelRatio: dpr, innerWidth: ancho, innerHeight: alto, scrollY: 0,
    matchMedia: (q) => ({ matches: reducido && /prefers-reduced-motion:\s*reduce/.test(q) }),
    requestAnimationFrame: (fn) => { cuadros.push(fn); return cuadros.length; },
    addEventListener: (t, fn) => { (oyentes[t] = oyentes[t] || []).push(fn); },
    setTimeout: (fn, ms) => { relojes.push({ fn, ms }); return relojes.length; },
    requestIdleCallback: (fn) => { ocios.push(fn); return ocios.length; },
  };
  const document = {
    hidden: false,
    readyState: estado,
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

  const e = {
    get nieve() { return agregados.find((el) => el === lienzo) || null; },
    lienzo, medida, attrs, dibujo, cuadros, oyentes, window, document, relojes, ocios,
    disparar(tipo) {
      (oyentes[tipo] || []).forEach((fn) => fn({}));
    },
    // La pagina termina de cargar: dispara "load".
    cargar() { e.disparar('load'); },
    // Corren los setTimeout pendientes y despues los momentos libres.
    esperar() {
      for (const r of relojes.splice(0)) { reloj += r.ms; r.fn(); }
      for (const fn of ocios.splice(0)) fn({ didTimeout: false, timeRemaining: () => 50 });
    },
    // Corre n cuadros de animacion de una pantalla de 60 Hz.
    avanzar(n) {
      for (let i = 0; i < n; i++) {
        const fn = cuadros.shift();
        if (!fn) return i;
        reloj += CUADRO;
        fn(reloj);
      }
      return n;
    },
    // Cuantos copos dibuja un cuadro: cada copo pone su color una vez. A 30
    // cuadros por segundo no todos los cuadros de 60 Hz dibujan: corre hasta
    // el primero que dibuja.
    copos() {
      for (let i = 0; i < 6; i++) {
        const antes = dibujo.color;
        if (!e.avanzar(1)) return 0;
        if (dibujo.color > antes) return dibujo.color - antes;
      }
      return 0;
    },
  };
  if (cargar) { e.cargar(); e.esperar(); }
  return e;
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

// --- Arranca despues de la carga: no compite con el primer pintado ni con LCP ---
{
  const e = entorno('2026-11-20T12:00:00-03:00', { cargar: false });
  revisar('antes de "load" no hay canvas ni animacion', !e.nieve && e.cuadros.length === 0 && e.relojes.length === 0,
    `nieve=${!!e.nieve} cuadros=${e.cuadros.length} relojes=${e.relojes.length}`);
  e.cargar();
  revisar('justo en "load" todavia no hay canvas', !e.nieve && e.cuadros.length === 0, `nieve=${!!e.nieve}`);
  revisar('espera 1,2 s despues de "load"', e.relojes.length === 1 && e.relojes[0].ms >= 1200,
    JSON.stringify(e.relojes.map((r) => r.ms)));
  e.esperar();
  revisar('pasada la espera, nieva', !!e.nieve && e.cuadros.length === 1, `nieve=${!!e.nieve} cuadros=${e.cuadros.length}`);
}
{
  // Si el script corre con la pagina ya cargada, igual espera.
  const e = entorno('2026-11-20T12:00:00-03:00', { cargar: false, estado: 'complete' });
  revisar('con la pagina ya cargada tambien espera 1,2 s', !e.nieve && e.relojes.length === 1 && e.relojes[0].ms >= 1200,
    `nieve=${!!e.nieve} relojes=${JSON.stringify(e.relojes.map((r) => r.ms))}`);
  e.esperar();
  revisar('y despues nieva', !!e.nieve, `nieve=${!!e.nieve}`);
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
  revisar('el canvas cubre la pantalla (390 x 844 en CSS)',
    e.lienzo.style.width === '390px' && e.lienzo.style.height === '844px',
    `${e.lienzo.style.width} ${e.lienzo.style.height}`);
  revisar('el canvas va a 1x aunque la densidad sea 2 (390 x 844 pixeles, no 780 x 1688)',
    e.lienzo.width === 390 && e.lienzo.height === 844, `${e.lienzo.width} x ${e.lienzo.height}`);

  const corridos = e.avanzar(30);
  revisar('nieva: 30 cuadros dibujan copos', corridos === 30 && e.dibujo.arc > 0, `cuadros=${corridos} arcos=${e.dibujo.arc}`);
  revisar('hay copos dibujados con brazos, no solo puntos', e.dibujo.stroke > 0, `trazos=${e.dibujo.stroke}`);
  const enCelular = e.copos();
  revisar('en el celular (390 px) nieven 28 copos', enCelular === 28, `copos=${enCelular}`);

  // 30 cuadros por segundo: en 1 s de una pantalla de 60 Hz se dibujan ~30.
  const antes = e.dibujo.clear;
  e.avanzar(60);
  const dibujados = e.dibujo.clear - antes;
  revisar('dibuja a 30 cuadros por segundo, no a 60', dibujados >= 28 && dibujados <= 31, `dibujados=${dibujados}`);

  // Durante el scroll la nieve queda congelada: ni un trazo nuevo.
  e.window.scrollY = 40;
  const quieto = { ...e.dibujo };
  e.disparar('scroll');
  e.avanzar(4);
  e.disparar('scroll');   // el scroll sigue
  e.avanzar(8);
  revisar('durante el scroll la nieve no se redibuja',
    e.dibujo.clear === quieto.clear && e.dibujo.arc === quieto.arc && e.dibujo.stroke === quieto.stroke,
    `clear ${quieto.clear}->${e.dibujo.clear} arc ${quieto.arc}->${e.dibujo.arc}`);
  revisar('durante el scroll la opacidad se actualiza en el evento',
    Number(e.lienzo.style.opacity) < 1 && Number(e.lienzo.style.opacity) > 0.9, e.lienzo.style.opacity);
  revisar('durante el scroll sigue habiendo UN cuadro pendiente (no se duplica el bucle)', e.cuadros.length === 1,
    `pendientes=${e.cuadros.length}`);
  // Pasados 160 ms sin scroll, vuelve a caer.
  e.avanzar(14);
  revisar('160 ms despues del scroll vuelve a nevar', e.dibujo.clear > quieto.clear, `clear ${quieto.clear}->${e.dibujo.clear}`);

  // Al bajar mas alla de la primera pantalla la nieve se apaga y deja de pedir cuadros.
  e.window.scrollY = 2000;
  e.disparar('scroll');
  revisar('al bajar, la nieve se desvanece del todo', Number(e.lienzo.style.opacity) === 0, e.lienzo.style.opacity);
  e.avanzar(1);
  revisar('al bajar, la animacion se detiene (no gasta bateria)', e.cuadros.length === 0, `pendientes=${e.cuadros.length}`);

  // Y vuelve al subir.
  e.window.scrollY = 0;
  e.disparar('scroll');
  e.disparar('scroll');
  revisar('al volver arriba, vuelve a nevar (un solo bucle)', e.cuadros.length === 1, `pendientes=${e.cuadros.length}`);

  // Pestana oculta: se detiene; visible: vuelve.
  e.document.hidden = true;
  e.disparar('visibilitychange');
  e.avanzar(1);
  revisar('con la pestana oculta se detiene', e.cuadros.length === 0, `pendientes=${e.cuadros.length}`);
  e.document.hidden = false;
  e.disparar('visibilitychange');
  revisar('al volver a la pestana sigue nevando', e.cuadros.length === 1, `pendientes=${e.cuadros.length}`);

  // Detenerse y volver dentro del mismo cuadro (bajar y subir rapido, cambiar
  // de pestana y volver) no puede dejar dos bucles dibujando a la vez.
  e.window.scrollY = 2000;
  e.disparar('scroll');
  e.window.scrollY = 0;
  e.disparar('scroll');
  e.document.hidden = true;
  e.disparar('visibilitychange');
  e.document.hidden = false;
  e.disparar('visibilitychange');
  revisar('parar y volver en el mismo cuadro deja UN solo bucle', e.cuadros.length === 1, `pendientes=${e.cuadros.length}`);

  // La barra de direcciones del celular cambia el alto al hacer scroll: si el
  // alto nuevo cabe en el canvas, no se toca (borraria y pediria memoria).
  const a0 = e.medida.asignaciones;
  e.window.innerHeight = 788;
  e.disparar('resize');
  e.window.innerHeight = 844;
  e.disparar('resize');
  revisar('la barra del celular no rehace el canvas', e.medida.asignaciones === a0 && e.lienzo.height === 844,
    `asignaciones ${a0}->${e.medida.asignaciones} alto=${e.lienzo.height}`);
  // Si el alto crece (la barra se esconde), se agranda una vez para no dejar
  // una franja sin nieve abajo; despues ya cabe y no se toca mas.
  const dibAntes = e.dibujo.clear;
  e.window.innerHeight = 900;
  e.disparar('resize');
  revisar('si el alto crece, el canvas se agranda', e.lienzo.height === 900 && e.lienzo.style.height === '900px',
    `${e.lienzo.height} ${e.lienzo.style.height}`);
  revisar('y se repinta al tiro (no queda en blanco)', e.dibujo.clear === dibAntes + 1, `clear ${dibAntes}->${e.dibujo.clear}`);
  const a1 = e.medida.asignaciones;
  e.window.innerHeight = 844;
  e.disparar('resize');
  e.window.innerHeight = 900;
  e.disparar('resize');
  revisar('despues la barra ya no rehace el canvas', e.medida.asignaciones === a1, `asignaciones ${a1}->${e.medida.asignaciones}`);
  // Pero si cambia de verdad (girar el telefono), si.
  e.window.innerWidth = 844;
  e.document.documentElement.clientWidth = 844;
  e.window.innerHeight = 390;
  e.disparar('resize');
  revisar('al girar el telefono el canvas se ajusta (1x)',
    e.lienzo.width === 844 && e.lienzo.height === 390 && e.lienzo.style.height === '390px',
    `${e.lienzo.width} x ${e.lienzo.height} ${e.lienzo.style.height}`);
}

// --- Tope de copos segun el ancho ---
for (const [ancho, alto, esperado] of [[1920, 1080, 90], [1366, 768, 76], [2560, 1440, 90], [390, 844, 28], [320, 640, 28]]) {
  const e = entorno('2026-11-20T12:00:00-03:00', { ancho, alto, dpr: 1.5 });
  const n = e.copos();
  revisar(`a ${ancho} px nieven ${esperado} copos y el canvas mide ${ancho} x ${alto}`,
    n === esperado && e.lienzo.width === ancho && e.lienzo.height === alto,
    `copos=${n} canvas=${e.lienzo.width}x${e.lienzo.height}`);
}

// --- Abierta ya scrolleada: no anima, y al volver arriba hay copos al tiro ---
{
  const e = entorno('2026-11-20T12:00:00-03:00', { cargar: false });
  e.window.scrollY = 3000;
  e.cargar();
  e.esperar();
  revisar('abierta mas abajo de la primera pantalla: canvas invisible y sin animar',
    !!e.nieve && Number(e.lienzo.style.opacity) === 0 && e.cuadros.length === 0,
    `opacidad=${e.lienzo.style.opacity} cuadros=${e.cuadros.length}`);
  const antes = e.dibujo.clear;
  e.window.scrollY = 0;
  e.disparar('scroll');
  revisar('al subir hay copos aunque siga el scroll', e.dibujo.clear === antes + 1 && e.cuadros.length === 1,
    `clear ${antes}->${e.dibujo.clear} cuadros=${e.cuadros.length}`);
}

// --- Quien pidio menos movimiento no ve nieve ---
{
  const e = entorno('2026-11-20T12:00:00-03:00', { reducido: true });
  revisar('con menos movimiento: sin nieve ni animacion', !e.nieve && e.cuadros.length === 0,
    `nieve=${!!e.nieve} cuadros=${e.cuadros.length}`);
}

console.log(`\n${ok}/${total} OK`);
process.exit(ok === total ? 0 : 1);
