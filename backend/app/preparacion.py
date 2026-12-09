"""Crear, borrar y migrar una base de PostgreSQL a partir de su URL.

Lo usan iniciar.py (base de desarrollo) y tests/conftest.py (base de pruebas).
"""

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import CARPETA_BACKEND


def _motor_de_mantenimiento(url: str):
    # Para crear o borrar una base hay que conectarse a otra: la de mantenimiento "postgres".
    return create_engine(
        make_url(url).set(database="postgres"), isolation_level="AUTOCOMMIT"
    )


def _nombre_entre_comillas(nombre: str) -> str:
    return '"' + nombre.replace('"', '""') + '"'


def existe_la_base(url: str) -> bool:
    nombre = make_url(url).database
    motor = _motor_de_mantenimiento(url)
    try:
        with motor.connect() as conexion:
            return bool(
                conexion.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :nombre"),
                    {"nombre": nombre},
                ).scalar()
            )
    finally:
        motor.dispose()


def crear_base_si_no_existe(url: str) -> bool:
    """Crea la base si falta. Devuelve True si la creó."""
    if existe_la_base(url):
        return False
    nombre = make_url(url).database
    motor = _motor_de_mantenimiento(url)
    try:
        with motor.connect() as conexion:
            conexion.execute(text(f"CREATE DATABASE {_nombre_entre_comillas(nombre)}"))
    finally:
        motor.dispose()
    return True


def borrar_base(url: str) -> None:
    nombre = make_url(url).database
    motor = _motor_de_mantenimiento(url)
    try:
        with motor.connect() as conexion:
            conexion.execute(
                text(f"DROP DATABASE IF EXISTS {_nombre_entre_comillas(nombre)} WITH (FORCE)")
            )
    finally:
        motor.dispose()


def aplicar_migraciones(url: str) -> None:
    """Equivale a `alembic upgrade head` contra la base de esa URL."""
    configuracion_alembic = Config(str(CARPETA_BACKEND / "alembic.ini"))
    configuracion_alembic.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(configuracion_alembic, "head")
