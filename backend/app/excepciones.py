class LibroNoEncontradoError(Exception):
    pass


class ErrorDelProveedorIA(Exception):
    """Un problema con Gemini, ya traducido al código HTTP con el que responde la API:
    503 si falta la API key, 504 si se agotó el tiempo y 502 para cualquier otro error."""

    def __init__(self, codigo: int, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
