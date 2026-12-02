from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2AuthorizationCodeBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from basedatos import obtener_sesion
from modelos import Bibliotecario

CLAVE_SECRETA = ""
ALGORITMO = "HS256"
MINUTO_VIGENCIA = 30

esquema_oauth2 = OAuth2AuthorizationCodeBearer(tokenUrl="login")

def hashear(contraseña:str) -> str:
    return bcrypt.hashpw(contraseña.encode(), bcrypt.gensalt()).decode()

def verificar_contrasena(contrasena:str, hash_guardado:str) -> bool:
    return bcrypt.checkpw(contrasena.encode(), hash_guardado.encode())

def crear_token(correo:str) -> str:
    vence= datetime.now(timezone.utc) + timedelta(minutes=MINUTO_VIGENCIA)
    return jwt.encode({"sub":correo, "exp":vence}, CLAVE_SECRETA, algorithm=ALGORITMO)

def bibliotecario_actual(
        token: str = Depends(esquema_oauth2),
        sesion: Session = Depends(obtener_sesion),
) -> Bibliotecario:
    try: 
        contenido = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido o vencido")

    bibliotecario = sesion.query(Bibliotecario).filter_by(correo = contenido[""]).first()

    if bibliotecario is None:
        raise HTTPException(status_code=401, detail="Token inválido o vencido")

    return bibliotecario