from basedatos import Base, motor, crear_base_si_no_existe
import modelos  # importarlo es lo que registra los modelos en Base.metadata

crear_base_si_no_existe()

#Script de desarrollo: deja la base como reciÃ©n nacida. Borra lo que haya.
Base.metadata.drop_all(motor)
Base.metadata.create_all(motor)
print("Tablas registradas:", sorted(Base.metadata.tables))