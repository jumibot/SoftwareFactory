/* Figura explicada (skill crear_documentos, decisión 520): centra la figura en la parte visible de su columna (la que queda
 * bajo la cabecera y el título de sección fijos y dentro de la ventana), sin salir nunca de ella; si es más alta que lo visible, queda bajo la cabecera.
 * Solo en pantalla ancha (>= 860 px); sin JavaScript, la figura va fija bajo la cabecera. */
(function () {
  const bloques = [...document.querySelectorAll('.figura-explicada')];
  // Borde inferior de lo fijo de arriba: la cabecera, el título de sección fijo y cualquier otro elemento fijo o pegado arriba.
  const fijo = () => {
    let y = 0;
    document.querySelectorAll('.menu, .seccion-titulo, header, nav').forEach(e => {
      const pos = getComputedStyle(e).position;
      if (pos !== 'sticky' && pos !== 'fixed') return;
      const r = e.getBoundingClientRect();
      if (r.height && r.top <= 1 && r.bottom > 0 && r.bottom < innerHeight / 2) y = Math.max(y, r.bottom);
    });
    return y;
  };
  const colocar = () => {
    const ancho = innerWidth >= 860, cab = fijo();
    bloques.forEach(b => {
      const fig = b.querySelector('.figura-pegada'), col = b.querySelector('.figura-fija');
      if (!fig || !col) return;
      b.classList.add('figura-js');
      fig.style.transform = '';
      if (!ancho) return;
      const c = col.getBoundingClientRect(), h = fig.getBoundingClientRect().height;
      if (!h) return;                                 // sección plegada
      const v0 = Math.max(c.top, cab), v1 = Math.min(c.bottom, innerHeight);
      const deseada = h >= v1 - v0 ? v0 : (v0 + v1) / 2 - h / 2;
      const y = Math.min(Math.max(deseada, c.top), c.bottom - h) - c.top;
      fig.style.transform = 'translateY(' + Math.max(0, y).toFixed(1) + 'px)';
    });
  };
  let espera = false;
  const pedir = () => { if (!espera) { espera = true; requestAnimationFrame(() => { espera = false; colocar(); }); } };
  addEventListener('scroll', pedir, { passive: true });
  addEventListener('resize', pedir);
  addEventListener('load', pedir);
  document.addEventListener('toggle', pedir, true);
  if (window.ResizeObserver) { const ro = new ResizeObserver(pedir); bloques.forEach(b => ro.observe(b)); }
  colocar();
})();
