# RutaSmart — Sprint 3 y cierre del MVP

Versión final del MVP: seguimiento de conductores, reasignación por avería, KPIs de entrega, simulación reproducible, aviso al cliente con enlace de seguimiento, latencia medida, privacidad en logs, modo guantes para el conductor y despliegue configurable.

> **Alcance:** este paquete incluye el Sprint 3 completo (03/11–30/11). **16 de 20 requerimientos completos**; RF17 y RF18 parciales (faltan credenciales de proveedor y un servidor de staging); RF12 y RF13 fuera del compromiso. Las horas y costos del equipo son simulados (6 h por persona a la semana).

## Sprint 3 · historias y estado

| Historia | Incremento | Estado de código |
|---|---|---|
| HU-07 / RF7 | Posiciones de conductores, mapa en despacho y canal WebSocket autenticado por rol. | Implementado localmente; la comprobación GPS en móviles reales depende de HTTPS y permisos. |
| HU-08 / RF8 | Avería con recálculo CVRPTW de paradas abiertas, conservación de las entregas cerradas e historial de reasignación. | Implementado y cubierto con pruebas de API; la ruta original queda interrumpida, una parada con check-in en curso bloquea la maniobra y capacidad insuficiente produce rollback. |
| HU-09 / RF9 | Entregas/día, fallos, tiempo medio de servicio, tasa de éxito, filtro por fechas/conductor y CSV. | Implementado; usa las marcas de tiempo disponibles en la aplicación. |
| HU-19 / RF19 | Generación de datos sintéticos y comparación reproducible contra secuencia de alta. | Script y test implementados; resultados dependen de la semilla y el entorno. |
| HU-18b / RF18 | CI desde la raíz, job PostgreSQL y workflow manual de despliegue a un host configurado. | Configuración preparada; falta un servidor de staging con HTTPS. |

### Historias de cliente y calidad del Sprint 3

| Historia | Incremento | Estado |
|---|---|---|
| HU-10 / RF10 | SMS al cliente con ventana de llegada (ETA ± 15 min) y enlace público `/rastreo/{token}`; nueva hora tras una avería. Despacho ve los avisos en **Rutas** (botón «Ver como cliente»). | Completo; SMS en modo demo sin Twilio. |
| HU-11 / RF11 | Hora de envío en cada posición, KPI «Latencia p95» en **Seguimiento** y script `app.latency_check`. | Completo: 50 conductores, p95 = 1,15 s. |
| HU-14 / RF14 | Filtro de logs que enmascara teléfonos, correos y RUT; avisos con teléfono enmascarado. | Completo. |
| HU-16 / RF16 | «Modo guantes» en **Mis rutas** (activado por defecto): botones grandes y barra inferior con la acción principal. | Completo. |
| HU-20 / RF20 | Documentación del algoritmo v2.0. | Completo: [`docs/algoritmo_optimizacion.md`](docs/algoritmo_optimizacion.md). |

El detalle de criterios y las restricciones conocidas están en [`docs/12_Sprint3_Trazabilidad.md`](docs/12_Sprint3_Trazabilidad.md) y la review en [`docs/11_Sprint3_Review_Retro.md`](docs/11_Sprint3_Review_Retro.md).

## Stack

- Python 3.12 · FastAPI · SQLAlchemy · SQLite local / PostgreSQL 16 + PostGIS en Docker · OR-Tools.
- React 18 · Vite · Leaflet/OpenStreetMap.
- pytest + cobertura · Ruff · Vitest · ESLint · GitHub Actions · Docker Compose.

## Requisitos

- Python 3.12 (el proyecto también se verificó en el entorno local Python 3.14).
- Node.js 22 LTS o superior.
- Docker Desktop, solo para el entorno de PostgreSQL.

## Desarrollo local

Abre tres terminales desde `sprint 3/RutaSmart`.

### API (PowerShell)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m app.seed --reset
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

`app.seed --reset` **reemplaza la base SQLite local** y carga flota y pedidos sintéticos para la fecha actual. Para ensayar otra fecha:

```powershell
.venv\Scripts\python.exe -m app.seed --reset --date 2026-11-10
```

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Abre <http://localhost:5173>; Swagger queda en <http://localhost:8000/docs>. Si el puerto 5173 está ocupado por otra aplicación, Vite usa el siguiente libre (5174…): revisa la URL que muestra la terminal. Para que el navegador pueda compartir GPS desde un dispositivo distinto, hace falta `localhost` o HTTPS.

### Usuarios de demo

| Rol | Email | Contraseña |
|---|---|---|
| Administrador | `admin@rutasmart.dev` | `Admin1234` |
| Despachador | `despacho@rutasmart.dev` | `Despacho1234` |
| Conductor | `conductor1@rutasmart.dev` | `Conductor1234` |
| Conductora | `conductor2@rutasmart.dev` | `Conductor1234` |
| Conductor | `conductor3@rutasmart.dev` | `Conductor1234` |
| Conductora | `conductor4@rutasmart.dev` | `Conductor1234` |

## Recorrido de demo (3 minutos)

1. Entra como despachador, selecciona la fecha de los pedidos y pulsa **Optimizar rutas**. Comprueba que hay más de una ruta asignada.
2. Abre **Seguimiento**. En otra sesión entra como conductor, ve a **Mis rutas** y pulsa **Enviar ubicación de demo**. El marcador del vehículo aparece en el mapa y se actualiza por WebSocket. La etiqueta del panel permite distinguir posiciones sin refrescar.
3. En despacho, abre **Rutas** y reporta una avería en una ruta que permanezca asignada y no tenga una parada en estado “En el lugar”. La API redistribuye las paradas pendientes entre las rutas asignadas compatibles y crea notificaciones para los conductores.
4. Abre **KPIs**, filtra fechas/conductor y descarga el CSV. Si todavía no se cerraron paradas, los indicadores aparecen vacíos en vez de mostrar porcentajes engañosos.
5. En **Rutas**, despliega una ruta y abre «Avisos a clientes» → **Ver como cliente**: es la página pública que recibe el cliente por SMS (no necesita sesión).
6. Muestra `/docs` para enseñar `GET /api/routes/tracking`, `PUT /api/routes/{route_id}/position`, `POST /api/routes/{route_id}/breakdown` y `GET /api/reports/kpis`.

**Modo demo:** la posición enviada manualmente corresponde a la siguiente parada. Es un dato sintético. En operación real, la app intenta publicar GPS cada 3 s mientras está abierta; no se garantiza tracking en segundo plano cuando el navegador suspende la PWA.

## Simulador y pruebas

```powershell
cd backend
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-fail-under=40
.venv\Scripts\python.exe -m app.simulate --orders 40 --seed 20261128
# RF11: con la API encendida en otra terminal
.venv\Scripts\python.exe -m app.latency_check --drivers 50 --rounds 10
cd ..\frontend
npm run lint
npm test
npm run build
```

El simulador acepta 1–500 pedidos sintéticos y una semilla; devuelve distancia secuencial, distancia optimizada, ahorro, pedidos asignados y tiempo de cálculo. La semilla hace reproducible la entrada, pero el tiempo del solver varía por máquina.

## Docker local

Desde `sprint 3/RutaSmart`:

```powershell
docker compose up --build -d
docker compose exec backend python -m app.seed --reset
```

La aplicación queda en `http://localhost:8080`, la API en `http://localhost:8000/docs`. PostgreSQL/PostGIS corre en el puerto 5432, ligado a loopback. La prueba PostgreSQL en CI comprueba el esquema de este Sprint; las coordenadas de pedidos siguen modeladas como latitud/longitud y **todavía no son geometrías PostGIS**.

## Staging y producción configurables

Se incluyen `.env.staging.example`, `.env.production.example`, `ops/deploy.ps1`, `ops/deploy.sh` y el workflow manual [`sprint3-deploy.yml`](../../.github/workflows/sprint3-deploy.yml).

1. Copia el ejemplo correspondiente a `.env.staging` o `.env.production`; sustituye las claves y contraseñas por secretos diferentes, aleatorios y de alta entropía.
2. En el host, limita el acceso a los puertos ligados a `127.0.0.1` y configura un proxy TLS/HTTPS frontal hacia el puerto de frontend indicado. No expongas la base de datos ni la API a Internet.
3. Desde el directorio de la aplicación ejecuta `bash ops/deploy.sh staging` (Linux) o `./ops/deploy.ps1 -Environment staging` (PowerShell).
4. Para automatizarlo desde GitHub, configura los environments protegidos `staging` y `production` con `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_PATH`, `DEPLOY_PORT`, y los secretos `DEPLOY_SSH_PRIVATE_KEY` y `DEPLOY_KNOWN_HOSTS`; luego ejecuta **Actions → RutaSmart · Deploy manual a entorno**.

La acción remota actualiza al commit seleccionado y reconstruye Compose; el owner del entorno sigue siendo responsable de TLS, respaldos, rotación de claves, migraciones versionadas, restauración y rollback probado. El WebSocket usa memoria en el proceso: despliega una sola réplica de API hasta que exista un broker compartido.

Sin servidor/secretos suministrados, el único estado comprobable es **configuración preparada**, no staging publicado. Mapbox y Twilio permanecen en modo demo si no se entregan credenciales.

## Limitaciones conocidas

- WebSocket en memoria: una instancia de backend; no es escalado horizontal.
- Web GPS requiere permisos y un contexto seguro; el envío periódico depende de que la PWA permanezca activa.
- El panel marca posiciones con más de 15 s como desactualizadas. La latencia RF11 se midió en local (p95 1,15 s con 50 conductores); en un servidor y con red móvil será mayor.
- RF12 (modo sin conexión) quedó fuera del compromiso por la RFC-004: sin señal, el conductor no puede cerrar paradas.
- La reasignación usa rutas `assigned` aún no iniciadas como receptoras, reoptimiza la carga completa de esos vehículos y rechaza propuestas que no respeten capacidades/ventanas. La ruta de origen queda `cancelled`/interrumpida. Si hay una parada ya iniciada debe registrarse su resultado. La distancia de su tramo cerrado se estima con los check-in existentes; no equivale a kilometraje GPS continuo.
- El promedio de servicio cuenta desde el check-in hasta el cierre; no es el tiempo total de recorrido.
- Los workflows están versionados; la protección de ramas y el servidor de despliegue se configuran en GitHub y en el host.
- Mantén solo datos sintéticos en pruebas. La firma y las fotos continúan en Base64 para el prototipo local.
