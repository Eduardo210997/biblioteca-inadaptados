import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from api import app
from basedatos import motor, obtener_sesion
from modelos import Autor, Bibliotecario, Editorial, Libro
from seguridad import hashear

CORREO_XIMENA = "ximena@inadaptados.mx"
CONTRASENA_XIMENA = os.environ["CONTRASENA_BIBLIOTECARIA"]


@pytest.fixture
def sesion():
    """Sesión dentro de una transacción que se deshace al terminar cada prueba.

    Los commit() de la API se vuelven savepoints, así que la base queda igual.
    """
    conexion = motor.connect()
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
    """Siembra lo mínimo que necesitan las pruebas, sin depender de main.py."""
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
    if sesion.query(Bibliotecario).filter_by(correo=CORREO_XIMENA).first() is None:
        sesion.add(
            Bibliotecario(
                nombre="Ximena Ruvalcaba",
                correo=CORREO_XIMENA,
                turno="matutino",
                contraseña_hash=hashear(CONTRASENA_XIMENA),
            )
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
