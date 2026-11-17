/* ===========================================================================
   Navidad 2026 en fcoclimatizacion.cl: decoracion que se enciende y se apaga SOLA
   ===========================================================================

   Regalo de GoGoDevS incluido en la mantencion (pedido de Diego, 16-11-2026).
   Es solo adorno: no hay oferta, precio ni texto nuevo.

   Lo que se ve dentro de la ventana:
     - luces bajo el menu                 (CSS, html.tema-navidad .site-nav::after)
     - gorro sobre el aro del logo        (CSS, html.tema-navidad .navbar-brand::before)
     - nieve suave en la primera pantalla (este archivo, un <canvas>)

   POR QUE NACE OCULTA
   Si el fin dependiera de que alguien haga otro deploy, la decoracion se queda
   publicada en marzo. Entonces la regla es al reves: el HTML no trae nada y este
   script lo ENCIENDE solo si hoy cae dentro de la ventana.

       sin JS            -> no se ve nada
       antes del 16-11   -> no se ve nada
       dentro            -> luces, gorro y nieve
       desde el 26-12 23:59 -> no se ve nada, sin tocar un archivo

   La nieve es celeste hielo y no blanca: el sitio es blanco y la nieve blanca
   solo se veia sobre el hero oscuro. Los copos grandes tienen la forma del copo
   del logo (seis brazos con punta redonda).

   PARA SACARLA ANTES: borrar el <script> de navidad.js en templates/base.html.
   Se prueba con node: static/js/navidad.test.mjs (lo corre core/tests_navidad.py).
   =========================================================================== */
(function () {
  "use strict";

  // Hora de Chile: UTC-3 entre septiembre y abril, asi que toda la ventana es -03:00.
  // El fin es EXCLUSIVO: a las 23:59:00 del 26-12 ya no se enciende.
  var VENTANA = { inicio: "2026-11-16T00:00:00-03:00", fin: "2026-12-26T23:59:00-03:00" };

  var ahora = new Date();
  if (ahora < new Date(VENTANA.inicio) || ahora >= new Date(VENTANA.fin)) return;

  document.documentElement.classList.add("tema-navidad");

  // Quien pidio menos movimiento al sistema no ve nieve, y las luces quedan
  // quietas por CSS. Nunca quitar este respeto "para que se vea": a algunas
  // personas el movimiento les da mareo o migrana.
  var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!quieto) nevar();

  function nevar() {
    var lienzo = document.createElement("canvas");
    lienzo.className = "navidad-nieve";
    lienzo.setAttribute("aria-hidden", "true");
    // Tambien en linea por si el CSS no cargo: fijo, fuera del flujo (CLS 0),
    // debajo del menu (z 1050) y del WhatsApp flotante (z 999), y sin recibir
    // nunca un toque.
    lienzo.style.cssText = "position:fixed;left:0;top:0;z-index:15;pointer-events:none;";
    document.body.appendChild(lienzo);
    var ctx = lienzo.getContext && lienzo.getContext("2d");
    if (!ctx) return;

    var COLORES = ["255,255,255", "214,230,255", "160,196,255", "127,178,255"];
    var copos = [];
    var ancho = 0, alto = 0, escala = 1, corriendo = false, ultimo = 0;

    function medir() {
      var nuevoAncho = document.documentElement.clientWidth || window.innerWidth;
      var nuevoAlto = window.innerHeight;
      // En el celular la barra de direcciones aparece y desaparece al hacer
      // scroll y dispara "resize" a cada rato. Redimensionar el canvas ahi
      // borra y reserva memoria en pleno scroll: se ignora si solo cambio un
      // poco el alto.
      if (nuevoAncho === ancho && Math.abs(nuevoAlto - alto) < 160) return;
      ancho = nuevoAncho;
      alto = nuevoAlto;
      escala = Math.min(window.devicePixelRatio || 1, 2);
      lienzo.width = Math.round(ancho * escala);
      lienzo.height = Math.round(alto * escala);
      lienzo.style.width = ancho + "px";
      lienzo.style.height = alto + "px";
      ctx.setTransform(escala, 0, 0, escala, 0, 0);
      // Pocos copos: es un adorno, no una tormenta que tape el texto.
      var cuantos = Math.round(Math.min(56, Math.max(18, ancho / 24)));
      while (copos.length < cuantos) copos.push(nuevo(true));
      copos.length = cuantos;
    }

    function nuevo(enCualquierAltura) {
      var r = 0.9 + Math.random() * 2.3;
      return {
        x: Math.random() * ancho,
        y: enCualquierAltura ? Math.random() * alto : -8,
        r: r,
        v: 16 + r * 12 + Math.random() * 10,     // px por segundo
        fase: Math.random() * Math.PI * 2,
        vaiven: 8 + Math.random() * 16,
        giro: Math.random() * Math.PI,
        a: 0.45 + Math.random() * 0.45,
        color: COLORES[Math.floor(Math.random() * COLORES.length)]
      };
    }

    // El copo del logo: seis brazos con una punta redonda en cada uno.
    function copoFco(x, y, r, giro) {
      var largo = r * 2.1;
      ctx.beginPath();
      for (var k = 0; k < 6; k++) {
        var ang = giro + k * Math.PI / 3;
        ctx.moveTo(x, y);
        ctx.lineTo(x + Math.cos(ang) * largo, y + Math.sin(ang) * largo);
      }
      ctx.stroke();
      for (var p = 0; p < 6; p++) {
        var a = giro + p * Math.PI / 3;
        ctx.beginPath();
        ctx.arc(x + Math.cos(a) * largo, y + Math.sin(a) * largo, r * 0.42, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // La nieve es para la llegada: se desvanece al bajar y se detiene del todo
    // cuando ya no se ve, para no gastar bateria mientras alguien lee.
    function opacidad() {
      return Math.max(0, 1 - (window.scrollY || 0) / (alto * 0.9 || 1));
    }

    function cuadro(t) {
      if (!corriendo) return;
      var dt = Math.min(0.05, ((t - ultimo) / 1000) || 0);
      ultimo = t;
      var op = opacidad();
      lienzo.style.opacity = op.toFixed(3);
      if (op <= 0) { corriendo = false; ctx.clearRect(0, 0, ancho, alto); return; }
      ctx.clearRect(0, 0, ancho, alto);
      ctx.lineCap = "round";
      for (var i = 0; i < copos.length; i++) {
        var c = copos[i];
        c.y += c.v * dt;
        c.fase += dt * 0.9;
        c.giro += dt * 0.35;
        if (c.y > alto + 8) { copos[i] = nuevo(false); continue; }
        var x = c.x + Math.sin(c.fase) * c.vaiven;
        var tinta = "rgba(" + c.color + "," + c.a + ")";
        ctx.fillStyle = tinta;
        if (c.r > 2.5) {
          ctx.strokeStyle = tinta;
          ctx.lineWidth = Math.max(0.8, c.r * 0.32);
          copoFco(x, c.y, c.r, c.giro);
        } else {
          ctx.beginPath();
          ctx.arc(x, c.y, c.r, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      window.requestAnimationFrame(cuadro);
    }

    function arrancar() {
      if (corriendo || document.hidden || opacidad() <= 0) return;
      corriendo = true;
      ultimo = performance.now();
      window.requestAnimationFrame(cuadro);
    }

    medir();
    arrancar();
    window.addEventListener("resize", medir, { passive: true });
    window.addEventListener("scroll", arrancar, { passive: true });
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) corriendo = false; else arrancar();
    });
  }
})();
