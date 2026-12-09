from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import configuracion

motor = create_engine(configuracion.URL_BASE_DE_DATOS)
Sesion = sessionmaker(bind=motor)


class Base(DeclarativeBase):
    pass


def obtener_sesion():
    sesion = Sesion()
    try:
        yield sesion
    finally:
        sesion.close()
