from conftest import CONTRASENA_XIMENA, CORREO_XIMENA
from app.seguridad import hashear, verificar_contrasena


def test_la_contrasena_correcta_verifica_y_la_incorrecta_no():
    hash_guardado = hashear(CONTRASENA_XIMENA)
    assert verificar_contrasena(CONTRASENA_XIMENA, hash_guardado)
    assert not verificar_contrasena("contrasena-equivocada", hash_guardado)


def test_login_con_credenciales_correctas_responde_200_con_token_bearer(cliente):
    respuesta = cliente.post(
        "/login", data={"username": CORREO_XIMENA, "password": CONTRASENA_XIMENA}
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["access_token"]
    assert cuerpo["token_type"] == "bearer"


def test_login_con_contrasena_incorrecta_responde_401(cliente):
    respuesta = cliente.post(
        "/login", data={"username": CORREO_XIMENA, "password": "contrasena-equivocada"}
    )
    assert respuesta.status_code == 401


def test_crear_libro_con_token_responde_201_y_devuelve_el_libro(
    cliente, datos, encabezados_con_token
):
    libro_nuevo = {"nombre": "Libro creado en prueba", **datos}
    respuesta = cliente.post("/libros", json=libro_nuevo, headers=encabezados_con_token)
    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Libro creado en prueba"


def test_crear_libro_sin_token_responde_401(cliente, datos):
    libro_nuevo = {"nombre": "Libro sin gafete", **datos}
    respuesta = cliente.post("/libros", json=libro_nuevo)
    assert respuesta.status_code == 401


def test_pedir_el_libro_999999_que_no_existe_responde_404(cliente):
    respuesta = cliente.get("/libros/999999")
    assert respuesta.status_code == 404


def test_crear_libro_con_nombre_vacio_y_con_token_responde_422(
    cliente, datos, encabezados_con_token
):
    libro_invalido = {"nombre": "", **datos}
    respuesta = cliente.post("/libros", json=libro_invalido, headers=encabezados_con_token)
    assert respuesta.status_code == 422


def test_listar_libros_con_skip_0_y_limit_2_trae_exactamente_2_libros(cliente):
    respuesta = cliente.get("/libros", params={"skip": 0, "limit": 2})
    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 2


def test_listar_libros_con_skip_50_responde_200_con_lista_vacia(cliente):
    respuesta = cliente.get("/libros", params={"skip": 50})
    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listar_autores_sin_token_responde_200_ordenados_por_id_con_su_nombre(cliente, datos):
    respuesta = cliente.get("/autores")
    assert respuesta.status_code == 200
    autores = respuesta.json()
    ids = [autor["id"] for autor in autores]
    assert ids == sorted(ids)
    assert {"id": datos["autor_id"], "nombre": "Autora de prueba"} in autores


def test_listar_editoriales_sin_token_responde_200_ordenadas_por_id_con_su_nombre(cliente, datos):
    respuesta = cliente.get("/editoriales")
    assert respuesta.status_code == 200
    editoriales = respuesta.json()
    ids = [editorial["id"] for editorial in editoriales]
    assert ids == sorted(ids)
    assert {"id": datos["editorial_id"], "nombre": "Editorial de prueba"} in editoriales
