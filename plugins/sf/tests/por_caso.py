"""Una prueba por caso, en lugar de un bucle con subTest: cada una sale con su nombre y su tiempo, y comprobar.py puede
repartirlas entre varios procesos (un bucle largo va entero a uno)."""
import re


def por_caso(casos, nombre=str):
    """Decora el método prueba(self, caso): en su clase queda un método por caso, «prueba__<nombre del caso>»."""
    casos = list(casos)
    if not casos:
        raise ValueError('sin casos: no se probaría nada')

    class Reparte:
        def __init__(self, fn):
            self.fn = fn

        def __set_name__(self, clase, prueba):
            delattr(clase, prueba)
            for caso in casos:
                def una(yo, fn=self.fn, caso=caso):
                    fn(yo, caso)
                una.__name__ = f'{prueba}__{re.sub(r"[^0-9a-zA-Z]+", "_", nombre(caso))}'
                una.__qualname__ = f'{clase.__qualname__}.{una.__name__}'
                una.__doc__ = self.fn.__doc__
                if hasattr(clase, una.__name__):
                    raise ValueError(f'dos casos con el mismo nombre: {una.__name__}')
                setattr(clase, una.__name__, una)
    return Reparte
