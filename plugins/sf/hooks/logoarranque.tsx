import type { Register } from 'claude-code'
import { ANCHO_LOGO, ANCHO_LOGO_GRANDE, coloresLogo, logoGrandeColor, logoSvg, logoTexto } from './logo'
import { modoLogo } from './tema'
import { NOMBRE_ANCHO } from './bienvenida'
import { FILA_LOGO, YA_PUEDES_EMPEZAR } from './subagentes'

// ── El logo del final del arranque (tarea 538) ──
// La fila del logo: en el terminal, el logo grande en texto, la barra y las letras con sus colores (los del panel,
// claro u oscuro según el tema); si no cabe, el pequeño. En una superficie gráfica, en SVG (los bloques se descuadran
// en su fuente). Debajo, el nombre y «Ya puedes empezar».
export function registrarLogoArranque(on: Parameters<Register>[0]): void {
  on('ui.render', { component: 'Placed' }, async ($, e, next) => {
    if (e.props.plugin !== 'sf' || e.props.id !== FILA_LOGO) return next(e)
    const tabla = $.ui.resolve(e)
    const { Box, Text } = tabla
    const Svg = e.surface !== 'terminal' && 'Svg' in tabla ? tabla.Svg : null
    const color = coloresLogo(await modoLogo($))
    const columnas = e.viewport?.columns ?? ANCHO_LOGO_GRANDE
    const filas = columnas >= ANCHO_LOGO_GRANDE ? logoGrandeColor() : logoTexto(columnas)
    const ancho = columnas >= ANCHO_LOGO_GRANDE ? ANCHO_LOGO_GRANDE : ANCHO_LOGO
    const nombre = ' '.repeat(Math.max(0, Math.floor((ancho - NOMBRE_ANCHO.length) / 2))) + NOMBRE_ANCHO
    return (
      <Box flexDirection="column" marginTop={1}>
        {Svg ? (
          <Svg source={logoSvg()} alt="/SF" />
        ) : (
          filas.map((f, i) => (
            <Box key={`logo:${String(i)}`} flexDirection="row">
              <Text color={color.barra}>{f.barra}</Text>
              <Text color={color.letras}>{f.letras}</Text>
            </Box>
          ))
        )}
        {columnas >= NOMBRE_ANCHO.length && (
          <Box marginTop={1}>
            <Text color={color.letras}>{Svg ? NOMBRE_ANCHO : nombre}</Text>
          </Box>
        )}
        <Box marginTop={1}>
          <Text weight="bold">{YA_PUEDES_EMPEZAR}</Text>
        </Box>
      </Box>
    )
  }).catch(($, e, next) => next(e))
}
