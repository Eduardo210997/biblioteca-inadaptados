# Biblioteca Inadaptados

API de una biblioteca hecha en el curso de POO de Instituto Inadaptados. Permite consultar el
catálogo de libros, autores y editoriales sin iniciar sesión, y a la bibliotecaria agregar,
modificar y borrar libros después de iniciar sesión con un token JWT. Incluye el Recomendador del
mostrador: la bibliotecaria describe lo que busca un lector y Gemini sugiere hasta 3 libros del
catálogo, cada uno con una frase de por qué.

Está hecha con FastAPI, SQLAlchemy 2, Alembic, PostgreSQL y pytest. El contrato de cada ruta está
en [docs/contrato-api.md](docs/contrato-api.md).

## Requisitos

- Python 3.14
- PostgreSQL, con un usuario que pueda crear bases (permiso `CREATEDB`) o que sea dueño de las dos
  bases que usa el proyecto (desarrollo y pruebas)

## Instalación

1. Clona el repositorio y entra a la carpeta:

   ```
   git clone <url-del-repositorio> biblioteca
   cd biblioteca
   ```

2. Crea y activa un entorno virtual:

   ```
   python -m venv .venv
   .venv\Scripts\activate          (Windows)
   source .venv/bin/activate       (macOS y Linux)
   ```

3. Instala las dependencias:

   ```
   pip install -r backend/requirements.txt
   ```

4. Crea tu configuración: copia `backend/.env.example` como `backend/.env` y pon tus valores
   (ver la tabla de abajo). Si te lo saltas, `iniciar.py` lo copia por ti y te pide que lo revises.

## Cómo correrlo

Con el entorno virtual activado, desde la raíz:

```
python iniciar.py
```

Crea la base si no existe, aplica las migraciones, siembra los datos de ejemplo si está vacía y
levanta la API en http://127.0.0.1:8000 (documentación interactiva en http://127.0.0.1:8000/docs).
Se apaga con Ctrl+C.

Para empezar con la base limpia (borra todos los datos de desarrollo; pide confirmación):

```
python iniciar.py --desde-cero
```

## Cómo probarlo

Desde `backend/`:

```
cd backend
pytest
```

Las pruebas usan su propia base (`URL_BASE_DE_PRUEBAS`): la crean si no existe, le aplican las
migraciones y la siembran antes de correr. Cada prueba trabaja dentro de una transacción que se
deshace al terminar, así que no hace falta haber sembrado nada ni tener la API levantada.

## Variables de `backend/.env`

| Variable | Para qué sirve | Ejemplo |
|---|---|---|
| `URL_BASE_DE_DATOS` | Base de desarrollo que usa la API | `postgresql+psycopg://usuario:contrasena@localhost:5432/biblioteca` |
| `URL_BASE_DE_PRUEBAS` | Base que usa pytest; debe ser distinta de la de desarrollo | `postgresql+psycopg://usuario:contrasena@localhost:5432/biblioteca_pruebas` |
| `CLAVE_SECRETA` | Clave con la que se firman los tokens JWT; debe ser aleatoria | salida de `python -c "import secrets; print(secrets.token_hex(32))"` |
| `MINUTOS_VIGENCIA` | Minutos que dura un token (opcional, por omisión 30) | `30` |
| `CORREO_BIBLIOTECARIA` | Correo de la bibliotecaria que crea la semilla; es el `username` del login | `ximena@inadaptados.mx` |
| `CONTRASENA_BIBLIOTECARIA` | Su contraseña; se guarda hasheada con bcrypt | `una-contrasena-segura` |
| `GEMINI_API_KEY` | API key de Gemini para `POST /recomendaciones` (opcional: sin ella esa ruta responde 503 y lo demás funciona) | la que te da Google AI Studio |
| `MODELO_GEMINI` | Modelo de Gemini que usa el recomendador (opcional, por omisión `gemini-4-hydrogen`) | `gemini-4-hydrogen` |

`backend/.env` nunca se sube a git.

## Cómo conseguir la API key de Gemini

1. Entra a https://aistudio.google.com/apikey con tu cuenta de Google.
2. Da clic en **Create API key**. Si es tu primera vez, AI Studio te crea un proyecto y una key; si
   ya usas Google Cloud, puedes elegir o importar un proyecto.
3. Copia la key y pégala en `backend/.env` como `GEMINI_API_KEY=...`. Reinicia la API.

Hay un nivel gratuito con límites de uso; si lo rebasas, Gemini responde 429 y la API devuelve 502
con ese mensaje. La key es un secreto: va solo en `backend/.env`, nunca en el código ni en git. Las
pruebas no la necesitan: sustituyen la llamada a Gemini por una función falsa y corren sin internet.
