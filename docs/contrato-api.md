# Contrato de la API · Biblioteca Inadaptados

Base: `http://127.0.0.1:8000` · Todo es JSON salvo `/login` (formulario) · Esquema completo: `/openapi.json`

**Token:** `POST /login` devuelve `access_token`; las rutas marcadas con 🔒 lo piden en el encabezado
`Authorization: Bearer <access_token>`. Dura `MINUTOS_VIGENCIA` minutos (30 por omisión).

| Método | Ruta | 🔒 | Recibe | Devuelve |
|---|---|---|---|---|
| GET | `/salud` | no | — | 200 `{"mensaje": "Biblioteca Inadaptados, en linea"}` |
| POST | `/login` | no | formulario `application/x-www-form-urlencoded`: `username` (el correo), `password` | 200 `{"access_token": "eyJhbGciOiJIUzI1NiIs...", "token_type": "bearer"}` |
| GET | `/autores` | no | — | 200 lista ordenada por id: `[{"id": 1, "nombre": "Juan Rulfo"}, {"id": 2, "nombre": "Elena Garro"}]` |
| GET | `/editoriales` | no | — | 200 lista ordenada por id: `[{"id": 1, "nombre": "Fondo de Cultura Económica"}, {"id": 2, "nombre": "Joaquín Mortiz"}]` |
| GET | `/libros` | no | query: `skip` (entero ≥ 0, por omisión 0), `limit` (1 a 100, por omisión 10), `autor_id` (opcional; se filtra antes de recortar) | 200 lista ordenada por id: `[{"id": 1, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1}, ...]`; `[]` si `skip` pasa del final |
| GET | `/libros/{libro_id}` | no | `libro_id` entero | 200 `{"id": 1, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1}` |
| POST | `/libros` | 🔒 | JSON `{"nombre": "Balún Canán", "autor_id": 2, "editorial_id": 1}` | 201 `{"id": 4, "nombre": "Balún Canán", "autor_id": 2, "editorial_id": 1}` |
| PUT | `/libros/{libro_id}` | 🔒 | JSON completo, igual que POST: `{"nombre": "Balún Canán (2a ed.)", "autor_id": 2, "editorial_id": 1}` | 200 `{"id": 4, "nombre": "Balún Canán (2a ed.)", "autor_id": 2, "editorial_id": 1}` |
| DELETE | `/libros/{libro_id}` | 🔒 | — | 204 sin cuerpo |
| POST | `/recomendaciones` | 🔒 | JSON `{"gusto": "le gustó Pedro Páramo, quiere algo corto y mexicano"}` | 200 lista de 0 a 3: `[{"libro_id": 2, "nombre": "El llano en llamas", "motivo": "Son cuentos breves de Rulfo, con el mismo México rural de Pedro Páramo."}]` |

Reglas de un libro (POST y PUT): `nombre` de 1 a 200 caracteres y no solo espacios; `autor_id` y
`editorial_id` enteros ≥ 1 que existan.

Recomendaciones: `gusto` de 3 a 300 caracteres y no solo espacios. Las elige Gemini entre todo el
catálogo (espera máximo 20 segundos); la API descarta los `libro_id` que no existan o se repitan, y
`nombre` sale del catálogo, no del modelo. La lista puede venir vacía si ningún libro le queda.

## Errores

Todos responden `{"detail": ...}`. En 400, 401, 404, 409, 502, 503 y 504 `detail` es un texto; en
422 es una lista.

| Código | Cuándo | `detail` exacto |
|---|---|---|
| 400 | POST/PUT con `autor_id` que no existe | `"No existe un autor con ese id: 999"` |
| 400 | POST/PUT con `editorial_id` que no existe | `"No existe una editorial con ese id: 999"` |
| 401 | `/login` con correo o contraseña incorrectos | `"Correo o contraseña incorrecta"` |
| 401 | ruta 🔒 sin encabezado `Authorization` (además manda `WWW-Authenticate: Bearer`) | `"Not authenticated"` |
| 401 | ruta 🔒 con token inválido, vencido o de una bibliotecaria que ya no existe | `"Token inválido o vencido"` |
| 404 | GET, PUT o DELETE de `/libros/{libro_id}` que no existe | `"No existe un libro con id 999999"` |
| 404 | POST `/recomendaciones` con el catálogo vacío (no se llama a Gemini) | `"El catálogo está vacío; no hay libros que recomendar"` |
| 409 | DELETE de un libro que tiene préstamos | `"El libro 1 tiene 2 préstamos"` |
| 422 | datos que no cumplen el esquema (lo genera FastAPI) | lista de errores, ver abajo |
| 502 | POST `/recomendaciones` y Gemini respondió con error | `"Gemini respondió con error 429 RESOURCE_EXHAUSTED: Resource exhausted"` (código, estado y mensaje del proveedor; máximo 300 caracteres) |
| 502 | POST `/recomendaciones` y la respuesta de Gemini no cumple el esquema | `"Gemini devolvió una respuesta que no cumple el esquema"` |
| 502 | POST `/recomendaciones` y falló la conexión u otro error | `"Error al llamar a Gemini (ConnectError): ..."` |
| 503 | POST `/recomendaciones` sin `GEMINI_API_KEY` en `backend/.env` | `"Falta configurar GEMINI_API_KEY en backend/.env"` |
| 504 | POST `/recomendaciones` y Gemini no contestó en 20 segundos | `"Gemini no respondió en 20 segundos"` |

Cada error 422 trae `type`, `loc` (dónde: `body`, `query` o `path` y el campo), `msg` e `input`.
Casos reales:

| Caso | `type` | `msg` |
|---|---|---|
| `nombre` vacío | `string_too_short` | `String should have at least 1 character` |
| `nombre` solo espacios | `value_error` | `Value error, El nombre no puede ser solo espacios` |
| `nombre` de más de 200 | `string_too_long` | `String should have at most 200 characters` |
| `gusto` de menos de 3 | `string_too_short` | `String should have at least 3 characters` |
| `gusto` solo espacios | `value_error` | `Value error, El gusto no puede ser solo espacios` |
| `gusto` de más de 300 | `string_too_long` | `String should have at most 300 characters` |
| `autor_id` o `editorial_id` < 1 | `greater_than_equal` | `Input should be greater than or equal to 1` |
| falta un campo (también en `/login`) | `missing` | `Field required` |
| `skip` < 0 | `greater_than_equal` | `Input should be greater than or equal to 0` |
| `limit` > 100 (o < 1) | `less_than_equal` (`greater_than_equal`) | `Input should be less than or equal to 100` |
| `libro_id` no es entero | `int_parsing` | `Input should be a valid integer, unable to parse string as an integer` |

Ejemplo: `{"detail": [{"type": "string_too_short", "loc": ["body", "nombre"], "msg": "String should have at least 1 character", "input": "", "ctx": {"min_length": 1}}]}`
