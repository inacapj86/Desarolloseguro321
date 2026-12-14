# API de productos

Base local: `http://localhost:8000`. Formato: JSON (`Content-Type: application/json`).
Autenticación: token en la cabecera `Authorization: Token <token>`.

| Método | Ruta | Autenticación | Entrada | Respuestas |
|---|---|---|---|---|
| POST | `/api/auth/token/` | No | `username`, `password` | 200 `{token, usuario, es_personal}` · 401 credenciales inválidas · 400 faltan campos · 429 demasiados intentos (10/min por usuario) |
| POST | `/api/auth/logout/` | Sí | — | 204 (invalida el token) · 401 |
| GET | `/api/productos/` | Sí | — | 200 lista de los productos del usuario (el personal ve todos) · 401 |
| POST | `/api/productos/` | Sí | `nombre`, `descripcion`, `precio`, `stock` (+ `costo_interno` solo personal) | 201 producto creado · 400 entrada inválida · 401 · 415 si no es JSON |
| GET | `/api/productos/<id>/` | Sí | — | 200 · 404 si no existe **o no es del usuario** · 401 |
| PUT / PATCH | `/api/productos/<id>/` | Sí | igual que POST (PATCH admite campos parciales) | 200 · 400 · 404 · 401 |
| DELETE | `/api/productos/<id>/` | Sí | — | 204 · 404 · 401 |
| GET | `/healthz/` | No | — | 200 `{status: "ok", revision: "<SHA>"}` · 503 `{status: "error"}` |

## Reglas de validación (servidor)

- `nombre`: obligatorio, hasta 100 caracteres, no puede quedar vacío.
- `descripcion`: obligatoria.
- `precio`: decimal, mínimo 0,01, hasta 2 decimales.
- `stock`: entero entre 0 y 10000.
- `costo_interno`: solo personal; no negativo. Para usuarios normales el campo no se muestra ni se acepta.
- `id` y `propietario` nunca se aceptan desde el cliente: el propietario es el usuario del token.

## Registros privados

Cada producto pertenece a quien lo creó. Un usuario normal solo lista, consulta, edita y elimina los suyos;
pedir el de otro por su identificador responde 404 (no 403, para no revelar que existe).
El personal (`is_staff`) administra todos.

## CORS

Solo el origen de la variable `CORS_ALLOWED_ORIGINS` (local: `http://localhost:5500`) y solo para rutas `/api/`.
Sin comodín ni credenciales. La API usa token (no cookies), por lo que no depende de CSRF.
