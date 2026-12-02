# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Comandos

Todos se corren desde esta carpeta (`CLASES/BIBLIOTECA`) con el entorno `.venv` activado
(`.venv\Scripts\Activate.ps1` en PowerShell). La carpeta `venv` está vacía; no la uses.

- Levantar la API: `uvicorn api:app --reload` (documentación interactiva en `/docs`).
- Aplicar migraciones: `alembic upgrade head`.
- Generar una migración tras cambiar `modelos.py`: `alembic revision --autogenerate -m "descripcion"`,
  revisar el archivo generado en `alembic/versions/` y luego `alembic upgrade head`.
- Pruebas: `pytest`; una sola: `pytest ruta/test_archivo.py::test_nombre`. Todavía no hay pruebas
  ni pytest instalado en `.venv`.

No hay `requirements.txt`; las dependencias son las instaladas en `.venv` (fastapi, uvicorn,
sqlalchemy 2, alembic, psycopg 3, pydantic 2, bcrypt, python-dotenv). `seguridad.py` importa
`jose` (python-jose), que aún no está instalado.

## Arquitectura

Módulos planos en la raíz, importados por nombre (sin paquete), así que todo se ejecuta desde
esta carpeta:

- `basedatos.py`: URL de PostgreSQL, `motor`, `Sesion` (sessionmaker), la clase `Base`
  declarativa y `obtener_sesion()`, la dependencia de FastAPI que abre y cierra una sesión por
  petición.
- `modelos.py`: modelos ORM (`Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo`,
  `Bibliotecario`). `Prestamo` es la tabla intermedia entre `Usuario` y `Libro`; las relaciones
  `Usuario.libros` y `Libro.usuarios` pasan por `secondary="prestamos"` y son `viewonly`, así que
  los préstamos se crean siempre como objetos `Prestamo`.
- `esquemas.py`: modelos Pydantic de entrada/salida (`LibroCrear`, `LibroActualizar`,
  `LibroLeer` con `from_attributes=True`, `Token`).
- `catalogo.py`: clase `Catalogo`, la capa de servicio sobre la sesión para libros; lanza
  `LibroNoEncontradoError` (`excepciones.py`) que `api.py` traduce a HTTP 404.
- `api.py`: la app FastAPI. CRUD de `/libros` y `POST /login` (OAuth2 password form → JWT).
  Valida que `autor_id`/`editorial_id` existan (400) y no borra libros con préstamos (409).
- `seguridad.py`: hash de contraseñas con bcrypt, creación/verificación de JWT y la dependencia
  `bibliotecario_actual` para proteger rutas.
- `alembic/`: migraciones. `env.py` toma la URL y `Base.metadata` de `basedatos.py` e importa
  `modelos` para que el autogenerate vea las tablas.

Scripts sueltos de clase, no parte de la API: `main.py` (siembra datos de ejemplo usando la
sesión directamente), `crear_tablas.py` (borra y recrea todo con `create_all`; obsoleto frente a
Alembic, ver reglas), `huella.py` (demo de bcrypt).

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
