"""Pruebas de POST /recomendaciones. Ninguna llama a Gemini: corren sin internet y sin gastar
créditos, porque sustituyen ia.recomendar (o genai.Client) por funciones falsas."""

import pytest

from app import ia
from app.config import configuracion
from app.excepciones import ErrorDelProveedorIA
from app.modelos import Libro, Prestamo

GUSTO = {"gusto": "le gustó Pedro Páramo, quiere algo corto y mexicano"}


def test_recomendar_sin_token_responde_401(cliente):
    respuesta = cliente.post("/recomendaciones", json=GUSTO)
    assert respuesta.status_code == 401


def test_recomendar_con_respuesta_falsa_responde_200_y_descarta_el_id_inventado(
    cliente, sesion, encabezados_con_token, monkeypatch
):
    libro_real = sesion.query(Libro).order_by(Libro.id).first()

    def recomendar_falso(gusto, libros):
        assert gusto == GUSTO["gusto"]
        assert libro_real.id in [libro.id for libro in libros]
        return [
            ia.Recomendacion(libro_id=999999, motivo="Un libro que el modelo inventó."),
            ia.Recomendacion(libro_id=libro_real.id, motivo="Es corto y mexicano."),
        ]

    monkeypatch.setattr(ia, "recomendar", recomendar_falso)
    respuesta = cliente.post("/recomendaciones", json=GUSTO, headers=encabezados_con_token)

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {"libro_id": libro_real.id, "nombre": libro_real.nombre, "motivo": "Es corto y mexicano."}
    ]


def test_recomendar_cuando_el_proveedor_falla_responde_502_con_su_mensaje(
    cliente, encabezados_con_token, monkeypatch
):
    def recomendar_que_falla(gusto, libros):
        raise ErrorDelProveedorIA(502, "Gemini respondió con error 500 INTERNAL: falla de prueba")

    monkeypatch.setattr(ia, "recomendar", recomendar_que_falla)
    respuesta = cliente.post("/recomendaciones", json=GUSTO, headers=encabezados_con_token)

    assert respuesta.status_code == 502
    assert respuesta.json() == {"detail": "Gemini respondió con error 500 INTERNAL: falla de prueba"}


def test_recomendar_sin_api_key_responde_503_sin_crear_cliente_de_gemini(
    cliente, encabezados_con_token, monkeypatch
):
    def cliente_prohibido(*args, **kwargs):
        pytest.fail("Sin API key no se debe crear un cliente de Gemini")

    monkeypatch.setattr(configuracion, "GEMINI_API_KEY", "")
    monkeypatch.setattr(ia.genai, "Client", cliente_prohibido)
    respuesta = cliente.post("/recomendaciones", json=GUSTO, headers=encabezados_con_token)

    assert respuesta.status_code == 503
    assert respuesta.json() == {"detail": "Falta configurar GEMINI_API_KEY en backend/.env"}


def test_recomendar_con_catalogo_vacio_responde_404_sin_llamar_a_gemini(
    cliente, sesion, encabezados_con_token, monkeypatch
):
    def recomendar_prohibido(gusto, libros):
        pytest.fail("Con el catálogo vacío no se debe llamar a Gemini")

    # Se borra todo dentro de la transacción de la prueba, que se deshace al terminar.
    sesion.query(Prestamo).delete()
    sesion.query(Libro).delete()
    sesion.flush()
    monkeypatch.setattr(ia, "recomendar", recomendar_prohibido)
    respuesta = cliente.post("/recomendaciones", json=GUSTO, headers=encabezados_con_token)

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "El catálogo está vacío; no hay libros que recomendar"}
