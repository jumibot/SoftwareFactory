"""Crea una versión autónoma (offline) de una infografía para enviarla como archivo.

Uso: python empaquetar_autonomo.py <infografia.html> <salida.html> [version_three, por defecto la del import map]
Descarga three.js y los addons usados, los incrusta como scripts de texto, genera un
import map con URL blob en tiempo de ejecución y añade el esqueleto HTML completo.
También mete la letra dentro del archivo (decisión 600): descarga al empaquetar los woff2 que la plantilla pide a
Google Fonts, solo en latin y latin-ext, y los incrusta en base64; al abrir el archivo no se pide nada a Google.
Si no se puede descargar la letra, falla con un mensaje: no entrega un archivo que dependa de Google.
Y añade un aviso para los navegadores sin import maps (Safari anterior a 16.4 y similares): piden actualizarse en vez de
quedarse sin modelo. No se incrusta es-module-shims.
"""
import base64, os, re, sys, time, urllib.request

SUBCONJUNTOS = ('latin', 'latin-ext')   # español e inglés; el resto de escrituras no se incrusta
HOSTS_LETRA = ('fonts.googleapis.com', 'fonts.gstatic.com')
# Google Fonts solo da woff2 y subconjuntos con un navegador moderno
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
CACHE = os.path.join(os.path.expanduser('~'), '.cache', 'infografia_tecnica')
# Familias cuya licencia y titular se conocen; las demás de Google Fonts llevan un aviso genérico
LICENCIAS = {'IBM Plex Sans': 'Copyright © 2017 IBM Corp., SIL Open Font License 1.1',
             'IBM Plex Mono': 'Copyright © 2017 IBM Corp., SIL Open Font License 1.1'}


# Aviso de navegador antiguo. Script clásico y en ES5 (sin ?., ??, let, flechas): tiene que ejecutarse justo donde el módulo no.
# Detecta la capacidad, no la versión. HTMLScriptElement.supports existe desde Chrome 96, Firefox 86 y Safari 15.4, pero los
# import maps llegaron antes a Chrome (89): si falta supports no se puede decidir al instante (Chrome 89-95 daría un falso aviso),
# así que entonces solo se avisa si el módulo falla de verdad (error de página antes de que la escena arranque).
AVISO_ANTIGUO = r"""<script>
(function(){
  var ES='Este navegador es demasiado antiguo para mostrar el modelo. Actual\u00edzalo y vuelve a abrir la infograf\u00eda.';
  var EN='This browser is too old to show the model. Update it and open the infographic again.';
  function lang(){var l='';try{l=(location.hash.match(/lang=(\w+)/)||[])[1]||(location.search.match(/[?&]lang=(\w+)/)||[])[1]||localStorage.getItem('infografia.lang')||'';}catch(e){}
    return /^es/i.test(l||navigator.language||'es')?ES:EN;}
  function avisar(){
    var v=document.getElementById('view')||document.body; if(!v||v.querySelector('[data-clave="navegador-antiguo"]'))return;
    var o=v.querySelectorAll('.err'),i; for(i=0;i<o.length;i++)o[i].parentNode.removeChild(o[i]);
    var d=document.createElement('div'); d.className='err'; d.setAttribute('role','alert'); d.setAttribute('data-clave','navegador-antiguo');
    d.style.width='86%'; d.style.maxWidth='440px'; d.style.boxSizing='border-box'; d.style.lineHeight='1.45';   /* el min() del CSS no vale en los antiguos; con left:50% el ancho solo sería la mitad */
    d.textContent=lang(); v.appendChild(d);
  }
  var S=window.HTMLScriptElement&&HTMLScriptElement.supports;
  if(S){ if(!HTMLScriptElement.supports('importmap'))avisar(); }
  else window.addEventListener('error',function(){ if(!window.__sceneReady)avisar(); });
})();
</script>
"""


def descargar(url, binario=False):
    """Descarga con caché local y reintentos; si no puede, termina con un mensaje en español."""
    local = os.path.join(CACHE, 'cdn', re.sub(r'[^\w.-]', '_', url))
    if os.path.exists(local):
        return open(local, 'rb').read() if binario else open(local, encoding='utf-8').read()
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            datos = urllib.request.urlopen(req, timeout=60).read()
            os.makedirs(os.path.dirname(local), exist_ok=True)
            open(local, 'wb').write(datos)
            return datos if binario else datos.decode('utf-8')
        except Exception as e:
            print('reintento', i + 1, url, e); time.sleep(2 + 2 * i)
    raise SystemExit('No se pudo descargar ' + url + '. Sin ella no se puede empaquetar: la versión autónoma lleva '
                     'la letra dentro y no debe depender de Google. Comprueba la conexión y vuelve a probar.')


def rangos(unicode_range):
    """'U+0000-00FF, U+0131' → [(0, 255), (305, 305)]"""
    r = []
    for x in re.findall(r'U\+([0-9A-Fa-f?]+)(?:-([0-9A-Fa-f]+))?', unicode_range):
        a, b = x
        if '?' in a:
            r.append((int(a.replace('?', '0'), 16), int(a.replace('?', 'F'), 16)))
        else:
            r.append((int(a, 16), int(b or a, 16)))
    return r


def incrustar_letra(s, descargar=descargar):
    """Quita los enlaces a Google Fonts y pone en su lugar los @font-face con los woff2 en base64.
    Devuelve (html, aviso con los glifos que caen en la letra de respaldo del sistema)."""
    enlaces = re.findall(r'<link\b[^>]*href="(https://fonts\.googleapis\.com/[^"]+)"[^>]*>', s)
    if not enlaces:
        return s, ''
    caras, sin_subconjunto = [], 0
    for url in enlaces:
        css = descargar(url.replace('&amp;', '&'))
        for sub, bloque in re.findall(r'/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{.*?\})', css, re.S):
            if sub not in SUBCONJUNTOS:
                continue
            f = lambda k: (re.search(k + r':\s*([^;]+);', bloque) or [None, ''])[1].strip().strip("'\"")
            u = re.search(r'url\((https://[^)]+\.woff2)\)', bloque)
            if not u:
                sin_subconjunto += 1; continue
            caras.append(dict(familia=f('font-family'), estilo=f('font-style'), peso=f('font-weight'),
                              rango=f('unicode-range'), sub=sub, url=u.group(1)))
    if not caras:
        raise SystemExit('La hoja de letra de Google Fonts no ha dado ningún woff2 de latin o latin-ext: '
                         'no se puede meter la letra dentro del archivo. Revisa la dirección de la hoja de letra.')
    css = ['/* Letra incrustada al empaquetar (latin y latin-ext): el archivo no pide nada a Google Fonts.']
    for fam in dict.fromkeys(c['familia'] for c in caras):
        css.append(f"   {fam}: {LICENCIAS.get(fam, 'fuente de Google Fonts con licencia abierta (normalmente SIL Open Font License 1.1)')}")
    css.append('*/')
    for c in caras:
        b64 = base64.b64encode(descargar(c['url'], binario=True)).decode()
        if not b64.startswith('d09GMg'):   # «wOF2»: cabecera de un woff2 de verdad
            raise SystemExit('Lo descargado de ' + c['url'] + ' no es un woff2: no se puede meter la letra.')
        css.append(f"@font-face{{font-family:'{c['familia']}';font-style:{c['estilo']};font-weight:{c['peso']};font-display:swap;"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2');unicode-range:{c['rango']}}}")
    # fuera los enlaces y preconnect a Google; la letra va al principio del primer <style>
    s = re.sub(r'<link\b[^>]*(?:fonts\.googleapis\.com|fonts\.gstatic\.com)[^>]*>\n?', '', s)
    s = re.sub(r'<style[^>]*>', lambda m: m.group(0) + '\n' + '\n'.join(css), s, count=1)
    # glifos fuera de lo incrustado (el navegador los saca de la letra del sistema)
    cubiertos = [r for c in caras for r in rangos(c['rango'])]
    fuera = sorted({ch for ch in s if ord(ch) > 127 and not any(a <= ord(ch) <= b for a, b in cubiertos)})
    return s, ''.join(fuera)


def main():
    src, out = sys.argv[1], sys.argv[2]
    s = open(src, encoding='utf-8').read()
    # versión de three: la del argumento o, si no, la del import map de la propia página
    m = re.search(r'three@([\d.]+)/', s)
    ver = sys.argv[3] if len(sys.argv) > 3 else (m.group(1) if m else '0.186.1')
    s, sin_letra = incrustar_letra(s)
    if sin_letra:
        print('AVISO: estos caracteres no están en la letra incrustada y salen con la del sistema: ' + ' '.join(sin_letra))
    s = re.sub(r'^<meta charset="utf-8">\n', '', s)
    s = re.sub(r'<meta name="viewport"[^>]*>\n?', '', s)   # un solo viewport: el del esqueleto, con viewport-fit=cover
    s = re.sub(r'<!-- respaldo para Safari.*?</script>\n', '', s, flags=re.S)
    s = re.sub(r'<script type="importmap">.*?</script>\n', '', s, flags=re.S)
    addons = sorted(set(re.findall(r"from 'three/addons/([^']+)'", s)))
    specs = {'three': 'build/three.module.js', **{f'three/addons/{a}': f'examples/jsm/{a}' for a in addons}}
    cache = os.path.join(CACHE, f'three-{ver}')
    def fetch(path):
        # caché local + reintentos: la descarga del CDN a veces se corta
        local = os.path.join(cache, path.replace('/', '_'))
        if os.path.exists(local):
            return open(local, encoding='utf-8').read()
        for i in range(4):
            try:
                code = urllib.request.urlopen(f'https://cdn.jsdelivr.net/npm/three@{ver}/{path}', timeout=60).read().decode('utf-8')
                os.makedirs(cache, exist_ok=True); open(local, 'w', encoding='utf-8').write(code)
                return code
            except Exception as e:
                print('reintento', i + 1, path, e); time.sleep(2 + 2 * i)
        raise SystemExit('No se pudo descargar ' + path)
    def fetch_url(url):
        # scripts clásicos de CDN (GSAP y sus plugins): misma caché y reintentos
        local = os.path.join(os.path.expanduser('~'), '.cache', 'infografia_tecnica', 'cdn', re.sub(r'[^\w.-]', '_', url))
        if os.path.exists(local):
            return open(local, encoding='utf-8').read()
        for i in range(4):
            try:
                code = urllib.request.urlopen(url, timeout=60).read().decode('utf-8')
                os.makedirs(os.path.dirname(local), exist_ok=True); open(local, 'w', encoding='utf-8').write(code)
                return code
            except Exception as e:
                print('reintento', i + 1, url, e); time.sleep(2 + 2 * i)
        raise SystemExit('No se pudo descargar ' + url)
    s = re.sub(r'<script src="(https://(?:cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net|unpkg\.com)/[^"]+)"></script>',
               lambda m: '<script>' + fetch_url(m.group(1)).replace('</script', '<' + chr(92) + '/script') + '</script>', s)
    blocks = []
    queue = list(specs.items()); done = set()
    while queue:
        spec, path = queue.pop(0)
        if spec in done: continue
        done.add(spec)
        code = fetch(path)
        # los addons se importan entre sí con rutas relativas (../shaders/CopyShader.js): con URL blob
        # no se resuelven, así que se pasan a especificadores 'three/addons/…' y se incluyen también
        def rel(m):
            target = os.path.normpath(os.path.join(os.path.dirname(path), m.group(2))).replace(os.sep, '/')
            # three.core.js vive en build/, no en examples/jsm/
            sp = ('three/addons/' + target[len('examples/jsm/'):]) if target.startswith('examples/jsm/') else 'three/' + target[len('build/'):]
            queue.append((sp, target))
            return m.group(1) + sp + m.group(3)
        code = re.sub(r"""(from\s*['"])(\.{1,2}/[^'"]+)(['"])""", rel, code)
        blocks.append(f'<script type="text/plain" data-spec="{spec}">' + code.replace('</script', '<' + chr(92) + '/script') + '</script>')
    loader = """<script>
    (function(){var m={imports:{}};document.querySelectorAll('script[data-spec]').forEach(function(e){m.imports[e.getAttribute('data-spec')]=URL.createObjectURL(new Blob([e.textContent],{type:'text/javascript'}));});
    var i=document.createElement('script');i.type='importmap';i.textContent=JSON.stringify(m);document.currentScript.after(i);})();
    </script>
    """
    i = s.index('<script type="module">')
    s = s[:i] + '\n'.join(blocks) + '\n' + loader + AVISO_ANTIGUO + s[i:]
    j = s.index('</style>') + len('</style>')
    s = ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
         '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
         + s[:j] + '\n</head>\n<body>\n' + s[j:] + '\n</body>\n</html>\n')
    if any(h in s for h in HOSTS_LETRA):
        raise SystemExit('El archivo autónomo aún nombra a Google Fonts (' + ', '.join(HOSTS_LETRA) + '): no se entrega.')
    open(out, 'w', encoding='utf-8').write(s)
    print(out, len(s) // 1024, 'KB')


USO = 'Uso: empaquetar_autonomo.py ENTRADA.html SALIDA.html [VERSION_THREE]'

if __name__ == '__main__':
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows sin UTF-8
        if hasattr(_flujo, 'reconfigure'):
            _flujo.reconfigure(encoding='utf-8')
    if any(a in ('-h', '--help') for a in sys.argv[1:]):
        print(USO)
        sys.exit(0)
    if len(sys.argv) < 3:
        print(USO, file=sys.stderr)
        sys.exit(2)
    main()
