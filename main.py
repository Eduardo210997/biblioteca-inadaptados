import os
from datetime import date, timedelta

from dotenv import load_dotenv

from basedatos import Sesion
from catalogo import Catalogo
from modelos import Autor, Bibliotecario, Editorial, Prestamo, Usuario
from seguridad import hashear

load_dotenv()

CORREO_XIMENA = "ximena@inadaptados.mx"


def sembrar_catalogo(sesion) -> None:
    catalogo = Catalogo(sesion)
    if catalogo.total_libros() > 0:
        print("Ya hay libros en el catálogo; no se vuelve a sembrar.")
        return

    rulfo = Autor(nombre="Juan Rulfo")
    garro = Autor(nombre="Elena Garro")
    fce = Editorial(nombre="Fondo de Cultura Económica")
    mortiz = Editorial(nombre="Joaquín Mortiz")
    sesion.add_all([rulfo, garro, fce, mortiz])
    sesion.commit()

    pedro_paramo = catalogo.agregar_libro("Pedro Páramo", rulfo.id, fce.id)
    catalogo.agregar_libro("El llano en llamas", rulfo.id, fce.id)
    recuerdos = catalogo.agregar_libro("Los recuerdos del porvenir", garro.id, mortiz.id)

    karla = Usuario(nombre="Karla Pedroza", edad=22, direccion="Calle Nieto 305")
    beto = Usuario(nombre="Beto Rangel", edad=19, direccion="Av. Madero 120")
    sesion.add_all([karla, beto])
    sesion.commit()

    entrega = date.today() + timedelta(days=14)
    sesion.add_all(
        [
            Prestamo(usuario_id=karla.id, libro_id=pedro_paramo.id, fecha_entrega=entrega),
            Prestamo(usuario_id=karla.id, libro_id=recuerdos.id, fecha_entrega=entrega),
            Prestamo(usuario_id=beto.id, libro_id=pedro_paramo.id, fecha_entrega=entrega),
        ]
    )
    sesion.commit()
    print("Catálogo sembrado:", catalogo.total_libros(), "libros.")


def sembrar_bibliotecaria(sesion) -> None:
    if sesion.query(Bibliotecario).filter_by(correo=CORREO_XIMENA).first() is not None:
        print("Ximena ya existe; no se vuelve a crear.")
        return

    ximena = Bibliotecario(
        nombre="Ximena Ruvalcaba",
        correo=CORREO_XIMENA,
        turno="matutino",
        contraseña_hash=hashear(os.environ["CONTRASENA_BIBLIOTECARIA"]),
    )
    sesion.add(ximena)
    sesion.commit()
    print("Bibliotecaria creada:", ximena)


if __name__ == "__main__":
    with Sesion() as sesion:
        sembrar_catalogo(sesion)
        sembrar_bibliotecaria(sesion)
