import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.api import app
from app.basedatos import obtener_sesion
from app.config import configuracion
from app.modelos import Autor, Editorial, Libro
from app.preparacion import aplicar_migraciones, crear_base_si_no_existe
from semilla import sembrar

URL_PRUEBAS = configuracion.URL_BASE_DE_PRUEBAS
CORREO_XIMENA = configuracion.CORREO_BIBLIOTECARIA
CONTRASENA_XIMENA = configuracion.CONTRASENA_BIBLIOTECARIA

if make_url(URL_PRUEBAS).database == make_url(configuracion.URL_BASE_DE_DATOS).database:
    raise RuntimeError(
        "URL_BASE_DE_PRUEBAS apunta a la misma base que URL_BASE_DE_DATOS; usa una base distinta."
    )


@pytest.fixture(scope="session")
def motor_pruebas():
    """Deja lista la base de pruebas una vez por corrida: la crea, la migra y la siembra."""
    crear_base_si_no_existe(URL_PRUEBAS)
    aplicar_migraciones(URL_PRUEBAS)
    motor = create_engine(URL_PRUEBAS)
    with Session(motor) as sesion:
        sembrar(sesion)
    yield motor
    motor.dispose()


@pytest.fixture
def sesion(motor_pruebas):
    """Sesión dentro de una transacción que se deshace al terminar cada prueba.

    Los commit() de la API se vuelven savepoints, así que la base queda igual.
    """
    conexion = motor_pruebas.connect()
    transaccion = conexion.begin()
    sesion = Session(bind=conexion, join_transaction_mode="create_savepoint")
    try:
        yield sesion
    finally:
        sesion.close()
        transaccion.rollback()
        conexion.close()


@pytest.fixture
def datos(sesion):
    """Datos propios de cada prueba, además de la semilla."""
    autora = Autor(nombre="Autora de prueba")
    editorial = Editorial(nombre="Editorial de prueba")
    sesion.add_all([autora, editorial])
    sesion.flush()
    sesion.add_all(
        [
            Libro(nombre="Libro de prueba uno", autor_id=autora.id, editorial_id=editorial.id),
            Libro(nombre="Libro de prueba dos", autor_id=autora.id, editorial_id=editorial.id),
        ]
    )
    sesion.flush()
    return {"autor_id": autora.id, "editorial_id": editorial.id}


@pytest.fixture
def cliente(sesion, datos):
    app.dependency_overrides[obtener_sesion] = lambda: sesion
    try:
        with TestClient(app) as cliente:
            yield cliente
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def encabezados_con_token(cliente):
    respuesta = cliente.post(
        "/login", data={"username": CORREO_XIMENA, "password": CONTRASENA_XIMENA}
    )
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}
