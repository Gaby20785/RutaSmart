# RutaSmart — Optimiza, asigna y ejecuta rutas de entrega

MVP del proyecto **P05 · RutaSmart** (Bootcamp Gestión de Proyectos TI). Plataforma web y PWA para empresas de reparto de última milla: flota y pedidos, **rutas optimizadas, asignación al conductor, check-in GPS y evidencia de entrega**.

> Entrega 2 · Sprint 2 (20/10–02/11/2026) · Checkpoint H5 (09/11/2026). Avance local: **29/34 SP y 8/18 requisitos comprometidos implementados**; la meta final del MVP es ≥16/20. Los 5 SP de RF17 quedan sujetos a validar Mapbox y SMS con credenciales de proveedor. Las métricas de horas/equipo en el informe están identificadas como simulación académica; pruebas y cobertura se miden al ejecutar el código.

## Funcionalidades de Sprint 1 y Sprint 2

| Req. | Historia | Estado |
| --- | --- | --- |
| EN-01 | Repositorio, estructura del proyecto y Docker | ✅ |
| RF15 | Autenticación JWT con roles (admin, despachador, conductor) | ✅ |
| RF18 | Pipeline CI en GitHub Actions (lint + tests + build) | ✅ |
| RF1 | Alta de flota: conductores y vehículos con capacidad (kg y m³) | ✅ |
| RF2 | Carga de pedidos (formulario e importación CSV) con ventana horaria y peso/volumen | ✅ |
| RF3 | Optimización automática de rutas (VRP con capacidad y ventanas horarias) | ✅ |
| RF4 | Asignación por fecha, disponibilidad de conductores, avisos persistentes y notificación del navegador | ✅ Modo demo |
| RF5 | PWA del conductor, paradas ordenadas, navegación externa y check-in GPS | ✅ |
| RF6 | Firma táctil, fotografía, observaciones, incidencias y consulta de evidencia | ✅ |
| RF17 | Conectores Mapbox y Twilio configurables por entorno | 🟡 Código preparado; falta validar con cuentas reales |

## Stack

- **Backend:** Python 3.12 · FastAPI · SQLAlchemy 2 · Google OR-Tools · JWT (PyJWT + bcrypt) · conectores Mapbox/Twilio
- **Base de datos:** PostgreSQL 16 + PostGIS (Docker) · SQLite para desarrollo local rápido
- **Frontend:** React 18 · Vite · React Router · Leaflet (OpenStreetMap) · PWA instalable · captura táctil/cámara
- **Calidad / DevOps:** pytest + cobertura · Ruff · ESLint · Vitest · GitHub Actions · Docker Compose

## Requisitos

| Herramienta | Versión | Comprobar con |
| --- | --- | --- |
| Python | 3.12 | `python --version` |
| Node.js | 22 LTS | `node --version` |
| Git | cualquiera | `git --version` |
| Docker Desktop | *solo para la opción B* | `docker --version` |

> En Windows, al instalar Python marca **"Add python.exe to PATH"**. Si `python` no se reconoce, prueba con `py`.

## Opción A · Desarrollo local (recomendada)

La primera vez tarda unos minutos (descarga de dependencias). Necesitas **dos terminales** abiertas a la vez.

### 0. Descargar el proyecto

```powershell
git clone https://github.com/Gaby20785/RutaSmart.git
cd RutaSmart
```

### 1. Backend (terminal 1)

**Windows (PowerShell o CMD):**

```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m app.seed --reset
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m app.seed --reset
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

- `app.seed --reset` **borra la base de datos** y crea usuarios, flota y 40 pedidos de prueba **para hoy**. Para otra fecha: `--date 2026-10-19`.
- Está listo cuando aparece `Uvicorn running on http://127.0.0.1:8000`. **Deja esta terminal abierta.**
- No hace falta base de datos ni archivo `.env`: en local se usa SQLite (`backend/rutasmart.db`) y valores por defecto. Para cambiarlos, copia `backend/.env.example` a `backend/.env`.

### 2. Frontend (terminal 2)

```powershell
cd frontend
npm install
npm run dev
```

### 3. Abrir

- Aplicación: <http://localhost:5173>
- Documentación interactiva de la API (Swagger): <http://localhost:8000/docs>

Para parar: `Ctrl + C` en cada terminal. Las siguientes veces solo hace falta el último comando de cada terminal (`uvicorn …` y `npm run dev`).

## Opción B · Entorno completo con Docker (PostgreSQL + PostGIS)

Con Docker Desktop **abierto** y las terminales de la opción A paradas (usan los mismos puertos):

```powershell
docker compose up --build -d
docker compose exec backend python -m app.seed
```

- Aplicación en <http://localhost:8080> · API en <http://localhost:8000/docs>
- Parar: `docker compose down` (los datos se conservan). Borrar también los datos: `docker compose down -v`.

## Usuarios de demo

| Rol | Email | Contraseña |
| --- | --- | --- |
| Administrador | admin@rutasmart.dev | Admin1234 |
| Despachador | despacho@rutasmart.dev | Despacho1234 |
| Conductor | conductor1@rutasmart.dev | Conductor1234 |
| Conductora | conductor2@rutasmart.dev | Conductor1234 |
| Conductor | conductor3@rutasmart.dev | Conductor1234 |
| Conductora | conductor4@rutasmart.dev | Conductor1234 |

La pantalla de login tiene botones para rellenarlos automáticamente.

## Guion de la demo (Entrega 2 · H4/H5)

1. Inicia sesión como **Despachador** (`despacho@rutasmart.dev`): en *Rutas* optimiza la fecha de demo; revisa el estado y el conductor asignado. La asignación comprueba que una persona no reciba dos rutas activas el mismo día.
2. Verifica el aviso en *Mis rutas* como **Carlos** (`conductor1@rutasmart.dev`). El aviso queda en el centro de notificaciones; con el permiso del navegador se muestra además un aviso del sistema. En modo demo, la pestaña debe permanecer abierta.
3. En la app del conductor abre la navegación de una parada. Pulsa **He llegado** y acepta compartir la ubicación; si el equipo no tiene GPS, usa *Usar ubicación demo* y explica que guarda las coordenadas sintéticas del pedido.
4. Captura una foto y una firma dibujada, añade una observación y confirma la entrega. Una ruta solo avanza en orden y la pantalla indica el progreso.
5. Vuelve como despachador y abre la ruta: *Ver evidencia* enseña firma, foto, hora y coordenadas de llegada. Prueba también el registro fallido con motivo en otra parada.
6. En `/docs`, muestra `GET /api/routes/integrations/status` y `GET /api/routes/{route_id}/directions`. Sin claves, la API informa del modo demo. No presentes los conectores como una prueba real de Mapbox/Twilio.

## Tests

Son las mismas comprobaciones que ejecuta el CI en GitHub; si pasan aquí, pasarán allí. Desde la carpeta raíz del proyecto:

```powershell
cd backend
.venv\Scripts\ruff check .
.venv\Scripts\python -m pytest --cov=app
cd ..\frontend
npm run lint
npm test
npm run build
```

Resultado verificado en esta copia: **61 tests de backend y 8 de frontend**; la última cobertura total medida fue **81 %**. En macOS/Linux usa `.venv/bin/` y `cd ../frontend`.

### Integraciones externas (opcionales)

En local, copia `backend/.env.example` a `backend/.env`. Para el entorno Docker, copia el archivo a `.env` en la raíz del repositorio, porque Compose lee las variables del proyecto:

```dotenv
GEOCODER=mapbox
MAPBOX_ACCESS_TOKEN=tu_token
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=tu_sid
TWILIO_AUTH_TOKEN=tu_token
TWILIO_FROM_NUMBER=+15551234567
```

Mapbox usa geocodificación y Directions; Twilio envía el SMS de asignación. Sin secretos, la app usa geometría de demo y avisos dentro de la aplicación. No guardes claves reales en Git.

## Problemas frecuentes

| Síntoma | Causa y solución |
| --- | --- |
| `python` no se reconoce (Windows) | Python no está en el PATH: reinstálalo marcando "Add python.exe to PATH", o usa `py` en lugar de `python`. |
| `El token '&&' no es un separador válido` | PowerShell de Windows no admite `&&`: ejecuta los comandos uno por línea, como en este README. |
| No se pueden ejecutar scripts (`Activate.ps1`…) | No hace falta activar el entorno: usa las rutas `.venv\Scripts\python` tal como aparecen arriba. |
| Error de puerto en uso, **o la app muestra datos antiguos** | Hay otro backend abierto en el puerto 8000 (en Windows pueden convivir dos sin avisar). Cierra todas las terminales del proyecto, o en PowerShell: `Get-NetTCPConnection -LocalPort 8000 -State Listen` y `Stop-Process -Id <OwningProcess>`. |
| La pantalla de login dice «Email o contraseña incorrectos» con los usuarios de demo | No se ha cargado la demo: ejecuta `.venv\Scripts\python -m app.seed --reset`. |
| «No hay pedidos para planificar en esa fecha» | La fecha de la pantalla no coincide con la de los datos. Cambia la fecha o vuelve a cargar la demo con `--date AAAA-MM-DD`. |
| El mapa se ve gris | El mapa (OpenStreetMap) necesita conexión a internet. |
| Error al crear un pedido sin latitud/longitud | La geocodificación usa Nominatim y necesita internet; o indica las coordenadas a mano. |
| `docker compose` no conecta | Abre Docker Desktop y espera a que indique que está en marcha. |

## Estructura

```text
backend/
  app/
    main.py            # API FastAPI
    models.py          # Modelo de datos (SQLAlchemy)
    schemas.py         # Validación (Pydantic)
    routers/           # auth, drivers, vehicles, orders, routes
    services/
      optimizer.py     # Motor VRP (OR-Tools)
      geo.py           # Distancias y geocodificación
      integrations.py  # Adaptadores opcionales Mapbox / Twilio
    seed.py            # Datos de demo sintéticos
  tests/               # pytest
frontend/src/
  pages/               # Login, Rutas, Pedidos, Vehículos, Conductores, Mis rutas
  components/          # Layout, RouteMap
docs/                  # Documentación de gestión del proyecto
.github/workflows/     # CI
```

La presentación y el guion de voz de la Entrega 2 están en la carpeta `sprint 2/`, junto a `recursos/` (capturas locales e ilustraciones sintéticas de apoyo).

## Limitaciones conocidas y siguiente validación

- **RF17:** se añadió el conector Mapbox (geocodificación/Directions) y Twilio (SMS), pero esta entrega no incluye credenciales de proveedor ni pruebas de extremo a extremo con cuentas reales. La UI identifica el modo demo.
- Las notificaciones quedan persistidas y la página del conductor consulta avisos cada 5 s; si está abierta y el usuario da permiso, muestra una notificación del navegador. La entrega push en segundo plano con VAPID/proveedor móvil queda por validar (riesgo R13).
- El plan queda protegido al asignar la primera ruta para evitar borrar evidencia o trabajo en ejecución. Genera una fecha nueva o finaliza el turno antes de volver a planificar.
- Sin Mapbox configurado, las distancias del optimizador siguen siendo línea recta × factor de carretera 1,3; el mapa de demo une paradas y las instrucciones nombran cada destino. El botón de navegación abre el destino en Google Maps.
- La geocodificación usa Nominatim (OpenStreetMap) como solución provisional; requiere conexión a internet.
- Las coordenadas se guardan como latitud/longitud; el uso de tipos geográficos PostGIS y migraciones Alembic está previsto para Sprint 3.
- Firma y foto se almacenan como imágenes Base64 en la base de datos para la demo. El entorno local debe usar solo datos sintéticos; la retención y almacenamiento de objetos se endurecerán antes de producción.
- Un único almacén de salida (configurable en `backend/.env`).
