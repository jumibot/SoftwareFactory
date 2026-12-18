/* Aplicacion React minima para probar el kit de comentarios de la SF (tarea 558). Sin JSX ni compilador: React 18 en desarrollo
 * (UMD) y createElement. Cada elemento lleva __source, como lo pone el JSX de desarrollo de Vite (_debugSource en su fibra):
 * el archivo del componente que lo dibuja. */
(function () {
  const h = React.createElement;
  const fuente = (archivo, linea) => ({ fileName: '/work/clinica/' + archivo, lineNumber: linea, columnNumber: 5 });

  function BotonGuardar(props) {
    return h('button', { 'data-testid': 'guardar', onClick: props.alPulsar, __source: fuente('src/components/BotonGuardar.jsx', 7) }, 'Guardar');
  }
  function FormularioPaciente() {
    const [guardados, setGuardados] = React.useState(0);
    window.__pulsaciones = guardados;
    return h('div', { className: 'formulario', __source: fuente('src/pages/FormularioPaciente.jsx', 12) },
      h('h2', { __source: fuente('src/pages/FormularioPaciente.jsx', 13) }, 'Ficha del paciente'),
      h('label', { htmlFor: 'nombre', __source: fuente('src/pages/FormularioPaciente.jsx', 14) }, 'Nombre'),
      h('input', { id: 'nombre', name: 'nombre', __source: fuente('src/pages/FormularioPaciente.jsx', 15) }),
      h('div', { className: 'acciones', __source: fuente('src/pages/FormularioPaciente.jsx', 16) },
        h('div', { __source: fuente('src/pages/FormularioPaciente.jsx', 17) },
          h(BotonGuardar, { alPulsar: () => setGuardados(guardados + 1), __source: fuente('src/pages/FormularioPaciente.jsx', 18) }))));
  }
  function PacientesPagina() {
    return h('main', { __source: fuente('src/pages/Pacientes.jsx', 5) },
      h('h1', { __source: fuente('src/pages/Pacientes.jsx', 6) }, 'Pacientes'),
      h(FormularioPaciente, { __source: fuente('src/pages/Pacientes.jsx', 7) }));
  }
  function App() { return h(PacientesPagina, { __source: fuente('src/App.jsx', 9) }); }
  ReactDOM.createRoot(document.getElementById('root')).render(h(App));
})();
