/* ===========================================================================
   Navidad 2026 en fcoclimatizacion.cl: la nieve que cae
   ===========================================================================

   Regalo de GoGoDevS incluido en la mantencion. v1 el 16-11-2026; v2 el
   17-11, porque Diego la encontro sosa ("ni se nota que es Navidad").

   Que hace cada parte:
     - franja de saludo, guirnalda de pino con esferas y luces, nieve acumulada
       sobre el menu, gorro en el logo, mono en el boton y gorrito en el
       WhatsApp: los dibuja el SERVIDOR (core/navidad.py pone
       html.tema-navidad y la franja). Se ven aunque no haya JS y aunque la
       persona haya pedido menos movimiento.
     - la nieve que cae: este archivo, un <canvas>. Es lo unico que se mueve
       ademas del titileo de las luces, y por eso se apaga con
       prefers-reduced-motion.

   Doble seguro: solo nieva si el servidor encendio la Navidad (clase
   tema-navidad) Y la fecha del navegador cae en la ventana. Es la misma
   ventana de core/navidad.py; core/tests_navidad.py revisa que coincidan.

   La nieve es celeste hielo y no solo blanca: el sitio es blanco y la nieve
   blanca solo se veia sobre el hero oscuro. Los copos medianos tienen la forma
   del copo del logo (seis brazos con punta redonda) y los grandes, ramitas.

   Se prueba con node: static/js/navidad.test.mjs (lo corre core/tests_navidad.py).
   =========================================================================== */
(function () {
  "use strict";

  // Hora de Chile: UTC-3 entre septiembre y abril, asi que toda la ventana es
  // -03:00. El fin es exclusivo: hasta el 26-12 a las 23:59:59.
  var VENTANA = { inicio: "2026-11-16T00:00:00-03:00", fin: "2026-12-27T00:00:00-03:00" };

  var raiz = document.documentElement;
  if (!raiz.classList.contains("tema-navidad")) return;

  var ahora = new Date();
  if (ahora < new Date(VENTANA.inicio) || ahora >= new Date(VENTANA.fin)) return;

  // Quien pidio menos movimiento al sistema no ve nieve que cae (lo fijo se
  // queda). Nunca quitar este respeto "para que se vea": a algunas personas
  // el movimiento les da mareo o migrana.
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

    // Del blanco al azul del logo: los claros se ven sobre el hero oscuro y
    // los azules sobre el fondo blanco.
    var COLORES = ["255,255,255", "220,235,255", "169,203,255", "127,178,255", "92,155,255"];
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
      // v2: bastante mas nieve que la v1 (18 a 56), con techo para que un PC
      // grande no dibuje cientos de copos.
      var cuantos = Math.round(Math.min(120, Math.max(40, ancho / 13)));
      while (copos.length < cuantos) copos.push(nuevo(true));
      copos.length = cuantos;
    }

    function nuevo(enCualquierAltura) {
      var tipo = Math.random();
      // 45% puntos, 35% copo del logo, 20% copo grande con ramitas.
      var forma = tipo < 0.45 ? 0 : tipo < 0.8 ? 1 : 2;
      var r = forma === 0 ? 1.2 + Math.random() * 1.8
            : forma === 1 ? 3 + Math.random() * 1.8
            : 5 + Math.random() * 2.6;
      return {
        x: Math.random() * ancho,
        y: enCualquierAltura ? Math.random() * alto : -14,
        r: r,
        forma: forma,
        v: 20 + r * 7 + Math.random() * 14,      // px por segundo
        fase: Math.random() * Math.PI * 2,
        vaiven: 10 + Math.random() * 18,
        giro: Math.random() * Math.PI,
        vgiro: (Math.random() - 0.5) * 0.9,
        a: 0.6 + Math.random() * 0.4,
        color: COLORES[Math.floor(Math.random() * COLORES.length)]
      };
    }

    function brazos(x, y, largo, giro) {
      ctx.beginPath();
      for (var k = 0; k < 6; k++) {
        var ang = giro + k * Math.PI / 3;
        ctx.moveTo(x, y);
        ctx.lineTo(x + Math.cos(ang) * largo, y + Math.sin(ang) * largo);
      }
      ctx.stroke();
    }

    // El copo del logo: seis brazos con una punta redonda en cada uno.
    function copoFco(x, y, r, giro) {
      var largo = r * 1.25;
      brazos(x, y, largo, giro);
      for (var p = 0; p < 6; p++) {
        var a = giro + p * Math.PI / 3;
        ctx.beginPath();
        ctx.arc(x + Math.cos(a) * largo, y + Math.sin(a) * largo, Math.max(0.9, r * 0.26), 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // El copo grande: seis brazos con dos ramitas en V cada uno.
    function copoGrande(x, y, r, giro) {
      brazos(x, y, r, giro);
      ctx.beginPath();
      for (var k = 0; k < 6; k++) {
        var ang = giro + k * Math.PI / 3;
        var mx = x + Math.cos(ang) * r * 0.58;
        var my = y + Math.sin(ang) * r * 0.58;
        var rama = r * 0.36;
        ctx.moveTo(mx, my);
        ctx.lineTo(mx + Math.cos(ang + 0.75) * rama, my + Math.sin(ang + 0.75) * rama);
        ctx.moveTo(mx, my);
        ctx.lineTo(mx + Math.cos(ang - 0.75) * rama, my + Math.sin(ang - 0.75) * rama);
      }
      ctx.stroke();
    }

    // La nieve es para la llegada: se desvanece al bajar y se detiene del todo
    // cuando ya no se ve, para no gastar bateria mientras alguien lee.
    function opacidad() {
      return Math.max(0, 1 - (window.scrollY || 0) / (alto * 1.1 || 1));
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
        c.giro += dt * c.vgiro;
        if (c.y > alto + 14) { copos[i] = nuevo(false); continue; }
        var x = c.x + Math.sin(c.fase) * c.vaiven;
        var tinta = "rgba(" + c.color + "," + c.a + ")";
        ctx.fillStyle = tinta;
        ctx.strokeStyle = tinta;
        if (c.forma === 0) {
          ctx.beginPath();
          ctx.arc(x, c.y, c.r, 0, Math.PI * 2);
          ctx.fill();
        } else if (c.forma === 1) {
          ctx.lineWidth = Math.max(1, c.r * 0.3);
          copoFco(x, c.y, c.r, c.giro);
        } else {
          ctx.lineWidth = Math.max(1.1, c.r * 0.2);
          copoGrande(x, c.y, c.r, c.giro);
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
