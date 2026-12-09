from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

CARPETA_BACKEND = Path(__file__).resolve().parents[1]
RUTA_ENV = CARPETA_BACKEND / ".env"


class Configuracion(BaseSettings):
    """Lee la configuración de backend/.env; las variables de entorno tienen prioridad."""

    model_config = SettingsConfigDict(env_file=RUTA_ENV, env_file_encoding="utf-8")

    URL_BASE_DE_DATOS: str
    URL_BASE_DE_PRUEBAS: str
    CLAVE_SECRETA: str
    MINUTOS_VIGENCIA: int = 30
    CORREO_BIBLIOTECARIA: str
    CONTRASENA_BIBLIOTECARIA: str


configuracion = Configuracion()
