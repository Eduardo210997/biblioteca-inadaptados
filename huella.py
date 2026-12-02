import bcrypt 

hash_guardado=bcrypt.hashpw("contraseña_ximena".encode(), bcrypt.gensalt())
print("longitud del hash: ", len(hash_guardado))
print("empieza con: ", hash_guardado[:7].decode())
print("contraseña correcta: ", bcrypt.checkpw("contraseña-ximena".encode(), hash_guardado))