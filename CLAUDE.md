# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Comandos

El código vive en `backend/`. `python iniciar.py` (desde la raíz) crea la base si falta, migra,
siembra si está vacía y levanta la API en http://127.0.0.1:8000; `--desde-cero` borra y recrea la
base de desarrollo (pide confirmación). Los demás comandos se corren **desde `backend/`** con el entorno
`.venv` de la raíz activado (`..\.venv\Scripts\Activate.ps1` en PowerShell). La carpeta `venv`
de la raíz es un entorno sin las dependencias del proyecto; no la uses.

- Instalar dependencias: `pip install -r requirements.txt` (versiones exactas, generadas con `pip freeze`).
- Levantar solo la API: `uvicorn app.api:app --reload` (documentación interactiva en `/docs`).
- Aplicar migraciones: `alembic upgrade head`.
- Generar una migración tras cambiar `app/modelos.py`: `alembic revision --autogenerate -m "descripcion"`,
  revisar el archivo generado en `alembic/versions/` y luego `alembic upgrade head`.
- Sembrar datos de ejemplo y a la bibliotecaria: `python semilla.py` (se puede correr varias veces).
- Pruebas: `pytest`; una sola: `pytest tests/test_api.py::test_nombre`.

Configuración: `app/config.py` (`Configuracion`, de pydantic-settings) lee `backend/.env`, que no
está en git; `backend/.env.example` documenta las variables. Todo el código toma los valores de
`app.config.configuracion`, nunca de `os.environ` ni escritos a mano. Localmente las URL usan el rol
`biblioteca` (con `CREATEDB`), no `postgres`.

## Arquitectura

`backend/app/` es un paquete; todo se importa como `app.<modulo>`. `alembic.ini` (`prepend_sys_path = .`)
y `pytest.ini` (`pythonpath = .`) ponen `backend/` en el path para que eso funcione.

- `app/config.py`: la configuración (ver arriba).
- `app/preparacion.py`: crear, borrar y migrar (`alembic upgrade head` vía API de Alembic) una base a
  partir de su URL; lo usan `iniciar.py` y `tests/conftest.py`.
- `app/basedatos.py`: `motor`, `Sesion` (sessionmaker), la clase `Base`
  declarativa y `obtener_sesion()`, la dependencia de FastAPI que abre y cierra una sesión por
  petición.
- `app/modelos.py`: modelos ORM (`Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo`,
  `Bibliotecario`). `Prestamo` es la tabla intermedia entre `Usuario` y `Libro`; las relaciones
  `Usuario.libros` y `Libro.usuarios` pasan por `secondary="prestamos"` y son `viewonly`, así que
  los préstamos se crean siempre como objetos `Prestamo`.
- `app/esquemas.py`: modelos Pydantic de entrada/salida (`LibroCrear`, `LibroActualizar`,
  `LibroLeer` con `from_attributes=True`, `Token`).
- `app/catalogo.py`: clase `Catalogo`, la capa de servicio sobre la sesión para libros; lanza
  `LibroNoEncontradoError` (`app/excepciones.py`) que `app/api.py` traduce a HTTP 404.
- `app/api.py`: la app FastAPI. `GET /salud`, `POST /login` (OAuth2 password form → JWT),
  `GET /autores`, `GET /editoriales` y CRUD de `/libros`: las lecturas son abiertas (`GET /libros` con `skip`/`limit` y filtro `autor_id`); POST, PUT y
  DELETE exigen `bibliotecario_actual`. Valida que `autor_id`/`editorial_id` existan (400) y no
  borra libros con préstamos (409).
- `app/web/`: el front (`index.html`, `app.js`, `estilos.css`), sin build. `api.py` lo monta al
  final con `StaticFiles` en `/` (clase `MontajeWeb`: solo atiende `/` y archivos que existen, así
  las rutas de la API no cambian). `app.js` usa rutas relativas y guarda el token en `sessionStorage`.
- `app/ia.py`: `recomendar(gusto, libros)` llama a Gemini (SDK `google-genai`, salida estructurada
  con `RespuestaRecomendador`, 20 s de espera, sin reintentos) y convierte todo error en
  `ErrorDelProveedorIA` (503 sin key, 504 timeout, 502 lo demás). `POST /recomendaciones` en
  `api.py` lo llama como `ia.recomendar` para que las pruebas lo sustituyan con `monkeypatch`;
  ninguna prueba debe llamar a Gemini de verdad.
- `app/seguridad.py`: hash de contraseñas con bcrypt, creación/verificación de JWT (`sub` = correo)
  y la dependencia `bibliotecario_actual`.
- `alembic/`: migraciones. `env.py` usa la `sqlalchemy.url` que le pase quien lo llama desde Python
  y, si viene vacía (como en `alembic.ini`), la URL de desarrollo de la configuración.
- `tests/`: `conftest.py` crea, migra y siembra la base de `URL_BASE_DE_PRUEBAS` una vez por
  corrida (y se niega a correr si es la misma que la de desarrollo). Sustituye `obtener_sesion` por
  una sesión dentro de una transacción (`join_transaction_mode="create_savepoint"`) que se deshace
  al final de cada prueba.
- `docs/contrato-api.md`: contrato de cada ruta con ejemplos y mensajes de error reales; si cambias
  una ruta o un mensaje, actualízalo.
- `semilla.py`: `sembrar(sesion)` siembra el catálogo de ejemplo si está vacío y a la bibliotecaria
  si no existe.

## Reglas del proyecto

- Proyecto escolar del curso de POO de Instituto Inadaptados: la API de una biblioteca con FastAPI,
  SQLAlchemy 2, Alembic, PostgreSQL y pytest. Python 3.14 en Windows.
- Todo el código, los nombres y los mensajes van en español y en snake_case. Excepción: los nombres
  que obliga un estándar (access_token, token_type, username, password).
- El esquema de la base solo cambia con migraciones de Alembic. Nunca Base.metadata.create_all.
- Ningún secreto en el código: la URL de la base, la clave del JWT y la contraseña de la
  bibliotecaria viven en .env, y .env nunca se sube a git.
- No hay Node ni npm en este proyecto. El front es HTML, CSS y JavaScript sin build, servido por
  FastAPI.
- Antes de dar algo por terminado, corre pytest y enséñame el resultado. Si una prueba falla, no la
  borres ni la debilites: arregla el código o pregúntame.
- Al terminar cada tarea, dime qué archivos tocaste y por qué, en máximo cinco viñetas.
