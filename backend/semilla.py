from datetime import date, timedelta

from app.basedatos import Sesion
from app.catalogo import Catalogo
from app.config import configuracion
from app.modelos import Autor, Bibliotecario, Editorial, Prestamo, Usuario
from app.seguridad import hashear

def sembrar_catalogo(sesion) -> bool:
    catalogo = Catalogo(sesion)
    if catalogo.total_libros() > 0:
        print("Ya hay libros en el catálogo; no se vuelve a sembrar.")
        return False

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
    return True


def sembrar_bibliotecaria(sesion) -> bool:
    correo = configuracion.CORREO_BIBLIOTECARIA
    if sesion.query(Bibliotecario).filter_by(correo=correo).first() is not None:
        print("La bibliotecaria ya existe; no se vuelve a crear.")
        return False

    ximena = Bibliotecario(
        nombre="Ximena Ruvalcaba",
        correo=correo,
        turno="matutino",
        contraseña_hash=hashear(configuracion.CONTRASENA_BIBLIOTECARIA),
    )
    sesion.add(ximena)
    sesion.commit()
    print("Bibliotecaria creada:", ximena)
    return True


def sembrar(sesion) -> None:
    """Siembra lo que falte: el catálogo si está vacío y la bibliotecaria si no existe."""
    sembrar_catalogo(sesion)
    sembrar_bibliotecaria(sesion)


if __name__ == "__main__":
    with Sesion() as sesion:
        sembrar(sesion)
