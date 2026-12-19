"""Un código QR, sin librerías ni servicios (tarea 578): el de la dirección que abre el móvil. Solo lo que hace falta: texto
en modo byte, corrección de errores M y versiones 1 a 6 (hasta 106 bytes).

  codigo('https://…') → ['1110…', …], una cadena por fila, 1 = oscuro, sin el margen (al pintarlo, 4 módulos claros).
"""
from __future__ import annotations

# Versión → (bytes de corrección por bloque, bloques, bytes de datos por bloque), con corrección M.
TAMANOS = {1: (10, 1, 16), 2: (16, 1, 28), 3: (26, 1, 44), 4: (18, 2, 32), 5: (24, 2, 43), 6: (16, 4, 27)}

# GF(256) con el polinomio 0x11d.
EXP = [1] * 512
for _i in range(1, 512):
    EXP[_i] = (EXP[_i - 1] << 1) ^ (0x11d if EXP[_i - 1] & 0x80 else 0)
LOG = {EXP[_i]: _i for _i in range(255)}

MASCARAS = (lambda f, c: (f + c) % 2 == 0, lambda f, c: f % 2 == 0, lambda f, c: c % 3 == 0, lambda f, c: (f + c) % 3 == 0,
            lambda f, c: (f // 2 + c // 3) % 2 == 0, lambda f, c: f * c % 2 + f * c % 3 == 0,
            lambda f, c: (f * c % 2 + f * c % 3) % 2 == 0, lambda f, c: ((f + c) % 2 + f * c % 3) % 2 == 0)


def correccion(datos: bytes, n: int) -> bytes:
    """Los n bytes de corrección (Reed-Solomon) de un bloque."""
    generador = [1]
    for i in range(n):
        nuevo = generador + [0]
        for j, g in enumerate(generador):
            nuevo[j + 1] ^= EXP[LOG[g] + i] if g else 0
        generador = nuevo
    resto = list(datos) + [0] * n
    for i in range(len(datos)):
        if resto[i]:
            k = LOG[resto[i]]
            for j, g in enumerate(generador):
                resto[i + j] ^= EXP[LOG[g] + k] if g else 0
    return bytes(resto[-n:])


def _bytes(texto: bytes, version: int) -> bytes:
    """Los datos con su cabecera y su relleno, y la corrección, entrelazados por bloques."""
    n, bloques, por_bloque = TAMANOS[version]
    total = bloques * por_bloque
    bits = '0100' + f'{len(texto):08b}' + ''.join(f'{b:08b}' for b in texto)
    bits += '0' * min(4, total * 8 - len(bits))
    bits += '0' * (-len(bits) % 8)
    datos = bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
    datos += bytes((0xec, 0x11)[i % 2] for i in range(total - len(datos)))
    partes = [datos[i * por_bloque:(i + 1) * por_bloque] for i in range(bloques)]
    errores = [correccion(p, n) for p in partes]
    return bytes(b for grupo in (partes, errores) for columna in zip(*grupo) for b in columna)


def _formato(mascara: int) -> int:
    dato = resto = mascara << 10  # la corrección M es 00
    for i in range(14, 9, -1):
        if resto >> i & 1:
            resto ^= 0x537 << (i - 10)
    return (dato | resto) ^ 0x5412


def _pena(m: list[list[int]]) -> int:
    """Lo mal que se lee una máscara, con las cuatro reglas de la norma."""
    lado, pena = len(m), 0
    for lineas in (m, list(zip(*m))):
        for linea in lineas:
            seguidos = 1
            for a, b in zip(linea, (*linea[1:], None)):
                if a == b:
                    seguidos += 1
                    continue
                pena += seguidos - 2 if seguidos >= 5 else 0
                seguidos = 1
            s = ''.join(map(str, linea))
            pena += 40 * sum(s.startswith(p, i) for p in ('10111010000', '00001011101') for i in range(lado - 10))
    pena += 3 * sum(m[f][c] == m[f][c + 1] == m[f + 1][c] == m[f + 1][c + 1] for f in range(lado - 1) for c in range(lado - 1))
    return pena + 10 * int(abs(sum(map(sum, m)) * 100 / lado ** 2 - 50) // 5)


def codigo(texto: str) -> list[str]:
    datos = texto.encode('utf-8')
    version = next((v for v, (_, b, p) in TAMANOS.items() if len(datos) + 2 <= b * p), None)
    if version is None:
        raise ValueError('El texto no cabe en el código QR.')
    lado = 17 + 4 * version
    m = [[0] * lado for _ in range(lado)]
    fijo = [[False] * lado for _ in range(lado)]

    def poner(f: int, c: int, v: int) -> None:
        if 0 <= f < lado and 0 <= c < lado:
            m[f][c], fijo[f][c] = int(v), True

    for i in range(lado):  # las líneas de sincronía
        poner(6, i, i % 2 == 0)
        poner(i, 6, i % 2 == 0)
    for f0, c0 in ((3, 3), (3, lado - 4), (lado - 4, 3)):  # las tres esquinas, con su borde claro
        for f in range(-4, 5):
            for c in range(-4, 5):
                poner(f0 + f, c0 + c, max(abs(f), abs(c)) not in (2, 4))
    if version > 1:  # la marca de alineación (hasta la versión 6, una)
        for f in range(-2, 3):
            for c in range(-2, 3):
                poner(lado - 7 + f, lado - 7 + c, max(abs(f), abs(c)) != 1)

    def formato(mascara: int) -> None:
        bits = _formato(mascara)
        for i in range(15):
            v = bits >> i & 1
            poner(i if i < 6 else i + 1 if i < 8 else lado - 15 + i, 8, v)
            poner(8, lado - 1 - i if i < 8 else 7 if i == 8 else 14 - i, v)
        poner(lado - 8, 8, 1)

    formato(0)  # reserva su sitio
    bits = ''.join(f'{b:08b}' for b in _bytes(datos, version))
    i = 0
    for k, derecha in enumerate(c for c in range(lado - 1, 0, -1) if (c > 6 and c % 2 == 0) or (c < 6 and c % 2 == 1)):
        for f in (range(lado - 1, -1, -1) if k % 2 == 0 else range(lado)):
            for c in (derecha, derecha - 1):
                if not fijo[f][c]:
                    m[f][c] = int(bits[i]) if i < len(bits) else 0
                    i += 1
    datos_en = [(f, c) for f in range(lado) for c in range(lado) if not fijo[f][c]]
    mejor: tuple[int, list[str]] | None = None
    for n, tapa in enumerate(MASCARAS):
        formato(n)
        for f, c in datos_en:
            m[f][c] ^= tapa(f, c)
        pena = _pena(m)
        if mejor is None or pena < mejor[0]:
            mejor = pena, [''.join(map(str, fila)) for fila in m]
        for f, c in datos_en:
            m[f][c] ^= tapa(f, c)
    return mejor[1]
