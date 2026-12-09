"""Prepara la base de desarrollo y levanta la API de la biblioteca.

Uso (desde cualquier carpeta, en Windows, macOS o Linux, con el entorno virtual activado):

    python iniciar.py               crea la base si falta, migra, siembra si está vacía y levanta la API
    python iniciar.py --desde-cero  igual, pero antes borra y vuelve a crear la base de desarrollo
"""

import argparse
import shutil
import sys
from pathlib import Path

CARPETA_RAIZ = Path(__file__).resolve().parent
CARPETA_BACKEND = CARPETA_RAIZ / "backend"
RUTA_ENV = CARPETA_BACKEND / ".env"
RUTA_ENV_EJEMPLO = CARPETA_BACKEND / ".env.example"
ANFITRION = "127.0.0.1"
PUERTO = 8000


def asegurar_env() -> bool:
    """Copia .env.example a .env si falta. Devuelve True si lo acaba de crear."""
    if RUTA_ENV.exists():
        return False
    shutil.copyfile(RUTA_ENV_EJEMPLO, RUTA_ENV)
    return True


def confirmar_borrado(nombre_base: str) -> bool:
    print(f"Esto BORRA la base '{nombre_base}' con todos sus datos y la vuelve a crear.")
    try:
        respuesta = input("Escribe 'si' para continuar: ")
    except EOFError:
        return False
    return respuesta.strip().lower() in {"si", "sí"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara la base y levanta la API de la biblioteca.")
    parser.add_argument(
        "--desde-cero",
        action="store_true",
        help="borra y vuelve a crear la base de desarrollo (pide confirmación)",
    )
    argumentos = parser.parse_args()

    if asegurar_env():
        print(f"No había {RUTA_ENV.relative_to(CARPETA_RAIZ)}; lo creé copiando .env.example.")
        print("Revísalo y pon tus valores reales (URL de PostgreSQL, CLAVE_SECRETA, contraseña)")
        print("y vuelve a correr: python iniciar.py")
        return 1

    sys.path.insert(0, str(CARPETA_BACKEND))
    try:
        import uvicorn
        from pydantic import ValidationError
        from sqlalchemy.engine import make_url
        from sqlalchemy.exc import OperationalError
    except ImportError as error:
        print(f"Falta una dependencia ({error.name}). Activa el entorno virtual e instala:")
        print(f"    pip install -r {Path('backend') / 'requirements.txt'}")
        return 1

    try:
        from app.config import configuracion
    except ValidationError as error:
        print("A backend/.env le faltan variables o tienen valores inválidos:")
        print(error)
        return 1

    from app.preparacion import aplicar_migraciones, borrar_base, crear_base_si_no_existe

    url = configuracion.URL_BASE_DE_DATOS
    nombre_base = make_url(url).database

    try:
        if argumentos.desde_cero:
            if not confirmar_borrado(nombre_base):
                print("Cancelado; no se borró nada.")
                return 1
            borrar_base(url)
            print(f"Base '{nombre_base}' borrada.")

        if crear_base_si_no_existe(url):
            print(f"Base '{nombre_base}' creada.")
        else:
            print(f"Base '{nombre_base}' ya existía.")

        print("Aplicando migraciones (alembic upgrade head)...")
        aplicar_migraciones(url)

        from app.basedatos import Sesion
        from semilla import sembrar

        with Sesion() as sesion:
            sembrar(sesion)
    except OperationalError as error:
        print("No pude conectarme a PostgreSQL. Revisa que esté encendido y la URL de backend/.env.")
        print(f"Detalle: {error.orig}")
        return 1

    direccion = f"http://{ANFITRION}:{PUERTO}"
    print()
    print(f"API:            {direccion}")
    print(f"Documentación:  {direccion}/docs")
    print(f"Salud:          {direccion}/salud")
    print("Apágala con Ctrl+C.")
    print()

    uvicorn.run("app.api:app", host=ANFITRION, port=PUERTO, app_dir=str(CARPETA_BACKEND))
    return 0


if __name__ == "__main__":
    sys.exit(main())
