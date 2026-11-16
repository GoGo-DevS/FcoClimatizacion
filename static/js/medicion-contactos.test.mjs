// Prueba el comportamiento del script, no su presencia: simula los clics y
// comprueba que gtag recibe el evento correcto.
// Uso: node medicion-contactos.test.mjs medicion-contactos.js  (sale con 1 si algo falla)
// La corre core/tests_medicion.py dentro de la suite de Django (16-11-2026:
// antes existia pero nadie la corria, y terminaba con un "/8" escrito a mano).
import fs from 'node:fs';
const src = fs.readFileSync(process.argv[2], 'utf8');

const eventos = [];
const oyentes = { click: [], submit: [] };
globalThis.window = {
  gtag: (tipo, nombre, datos) => { if (tipo === 'event') eventos.push([nombre, datos]); },
  location: { pathname: '/contacto/' },
};
globalThis.document = {
  addEventListener: (t, fn) => oyentes[t] && oyentes[t].push(fn),
};
eval(src);

const enlace = (href, attrs = {}) => {
  const todos = { href, ...attrs };
  const a = { getAttribute: (n) => (n in todos ? todos[n] : null) };
  return { target: { closest: (s) => (s === 'a[href]' ? a : null) } };
};

let ok = 0;
let total = 0;
function revisar(nombre, bien, detalle) {
  total += 1;
  ok += bien ? 1 : 0;
  console.log(`  ${bien ? 'OK  ' : 'FALLA'} ${nombre}${bien ? '' : '  -> ' + detalle}`);
}
function clic(href, attrs) {
  eventos.length = 0;
  oyentes.click.forEach((fn) => fn(enlace(href, attrs)));
  return eventos[0] || [null, null];
}

const casos = [
  ['https://wa.me/56912345678', 'contacto_whatsapp'],
  ['tel:+56225590108',          'contacto_telefono'],
  ['mailto:hola@x.cl',          'contacto_email'],
  ['https://instagram.com/x',   'click_instagram'],
  ['/servicios/',               null],
];
for (const [href, esperado] of casos) {
  const [got] = clic(href);
  revisar(`${href.padEnd(30)} -> ${got || '(ninguno)'}`, got === esperado, `esperaba ${esperado}`);
}

// 16-11: el boton se identifica con data-cta, una etiqueta fija.
{
  const [nombre, datos] = clic('https://wa.me/569?text=Hola', { 'data-cta': 'guia_btu_tabla' });
  revisar('data-cta llega como cta', nombre === 'contacto_whatsapp' && datos && datos.cta === 'guia_btu_tabla',
    JSON.stringify(datos));
  revisar('sigue mandando la ubicacion', datos && datos.ubicacion === '/contacto/', JSON.stringify(datos));
}
{
  const [, datos] = clic('https://wa.me/569');
  revisar('sin data-cta no inventa cta', datos && !('cta' in datos), JSON.stringify(datos));
}
{
  // un texto libre (con un nombre o un telefono) NO se manda a GA4
  const [, datos] = clic('https://wa.me/569', { 'data-cta': 'Juan Pérez +56 9 1234 5678' });
  revisar('data-cta con texto libre no se manda', datos && !('cta' in datos), JSON.stringify(datos));
}
{
  // nunca el href ni el mensaje: el de la calculadora lleva los m2 de la persona
  const href = 'https://wa.me/569?text=Estimaci%C3%B3n%3A%2020%20m%C2%B2';
  const [, datos] = clic(href, { 'data-cta': 'calculadora' });
  const plano = JSON.stringify(datos);
  revisar('no manda el href ni el texto', !plano.includes('wa.me') && !plano.includes('text='), plano);
  revisar('solo ubicacion y cta', Object.keys(datos).sort().join(',') === 'cta,ubicacion', plano);
}
{
  const [nombre, datos] = clic('tel:+56956393341', { 'data-cta': 'cta_final' });
  revisar('el telefono tambien lleva su cta', nombre === 'contacto_telefono' && datos.cta === 'cta_final',
    JSON.stringify(datos));
}

// formulario: valido dispara, invalido NO (si no, los intentos fallidos se
// contarian como contactos y el informe mentiria hacia arriba)
for (const [valido, esperado] of [[true, 'formulario_enviado'], [false, null]]) {
  eventos.length = 0;
  const f = { tagName: 'FORM', checkValidity: () => valido, getAttribute: (a) => (a === 'name' ? 'contacto' : null) };
  oyentes.submit.forEach((fn) => fn({ target: f }));
  const got = eventos.length ? eventos[0][0] : null;
  revisar(`formulario ${valido ? 'valido  ' : 'invalido'} -> ${got || '(ninguno)'}`, got === esperado,
    `esperaba ${esperado}`);
}

// sin gtag (medicion apagada o bloqueador) no debe reventar
eventos.length = 0;
delete globalThis.window.gtag;
let revento = false;
try { oyentes.click.forEach((fn) => fn(enlace('https://wa.me/569', { 'data-cta': 'calculadora' }))); } catch { revento = true; }
revisar('sin gtag no revienta', !revento, 'lanzo una excepcion');

console.log(`\n${ok}/${total}`);
process.exit(ok === total ? 0 : 1);
