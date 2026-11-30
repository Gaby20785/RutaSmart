# Algoritmo de optimización de rutas — RutaSmart

> Versión 2.0 · cierre del MVP (RF20) · Responsable: M5 (Dev) · revisión: M1 (PM)
> Código: [backend/app/services/optimizer.py](../backend/app/services/optimizer.py) · reasignación: [backend/app/routers/incidents.py](../backend/app/routers/incidents.py) · simulador: [backend/app/simulate.py](../backend/app/simulate.py)

Este documento explica **qué problema resuelve el optimizador, con qué restricciones, cómo se resuelve, cuánto tarda, cómo se prueba y qué límites tiene**, para que cualquier integrante pueda mantenerlo o ajustarlo.

---

## 1. Problema

RutaSmart resuelve un **CVRPTW** (*Capacitated Vehicle Routing Problem with Time Windows*): dado un almacén, una flota de vehículos y un conjunto de pedidos, decidir **qué vehículo entrega cada pedido y en qué orden**, minimizando los kilómetros recorridos.

| Elemento | Modelado |
| --- | --- |
| Almacén | Un único punto de salida y llegada (configurable) |
| Vehículos | Capacidad en peso (kg) y volumen (m³) |
| Pedidos | Ubicación, peso, volumen, ventana horaria y tiempo de servicio |
| Turno | 08:00–20:00 (configurable) |
| Distancia | Haversine × factor de carretera 1,3 |
| Tiempo de viaje | Distancia / velocidad media (30 km/h en ciudad) |

### 1.1 Entradas y salidas

| | Estructura (`optimizer.py`) | Contenido |
| --- | --- | --- |
| Entrada | `Location` | Coordenadas del almacén |
| Entrada | `VehicleInput` | `id`, `capacity_kg`, `capacity_m3` |
| Entrada | `OrderInput` | `id`, `lat`, `lng`, `weight_kg`, `volume_m3`, `window_start`, `window_end` (minutos desde medianoche), `service_minutes` |
| Salida | `OptimizationResult.routes` | Por vehículo: paradas en orden con hora de llegada (ETA), km, carga, hora de salida y de vuelta |
| Salida | `OptimizationResult.unassigned` | Pedidos no servidos con su **motivo** |
| Salida | `total_distance_km`, `baseline_distance_km`, `savings_pct` | Km optimizados, km de referencia y ahorro |

### 1.2 Unidades internas

OR-Tools trabaja con enteros. Para no perder precisión se convierten las unidades: distancia en **metros**, peso en **décimas de kg**, volumen en **litros** y tiempo en **minutos**.

---

## 2. Restricciones

1. **Capacidad:** la suma de peso y la de volumen de cada ruta no superan las del vehículo (dos dimensiones independientes: `Weight` y `Volume`).
2. **Ventanas horarias:** la llegada a cada parada está dentro de su ventana; si se llega antes, se espera (máx. 4 h, `MAX_WAIT_MIN`).
3. **Turno:** cada ruta sale y vuelve al almacén dentro del turno.
4. **Pedidos no servibles:** se descartan con un motivo en lugar de hacer el problema irresoluble.
   - Antes de optimizar: peso/volumen mayor que el de cualquier vehículo (`Supera la capacidad de todos los vehículos`), o ventana fuera del turno (`Ventana horaria fuera del turno de reparto`).
   - Durante la optimización: cada pedido tiene una penalización muy alta si no se sirve (*disjunction*), así que solo se descarta cuando no hay forma de encajarlo (`Sin capacidad o tiempo disponible en la flota`).

---

## 3. Función objetivo

```text
minimizar   Σ distancia de todas las rutas
          + 2 × distancia de la ruta más larga        (solo si "equilibrar carga" está activo)
          + 10.000 km × nº de pedidos sin servir
```

El término de equilibrio (RFC-002) reparte el trabajo entre conductores a costa de algunos km. En los datos de demo (40 pedidos, 4 vehículos):

| Modo | Km totales | Vehículos | Paradas por vehículo |
| --- | --- | --- | --- |
| Mínimos km | 88,0 | 3 | 4 / 11 / 25 |
| Equilibrado (por defecto) | 102,3 | 4 | 4 / 10 / 12 / 14 |

---

## 4. Método de resolución

Se usa **Google OR-Tools** (`pywrapcp` Routing Solver):

1. **Filtrado previo:** se apartan los pedidos imposibles con su motivo (§2.4).
2. **Modelo:** nodo 0 = almacén; nodo *i* = pedido *i*. Se registran la matriz de distancias (coste de arco), las dimensiones de peso, volumen y tiempo, y una *disjunction* por pedido.
3. **Solución inicial:** `PATH_CHEAPEST_ARC` (desde cada nodo, ir al más cercano no visitado).
4. **Mejora:** búsqueda local con la metaheurística **Guided Local Search**, con límite de tiempo (3 s por defecto).
5. **Horarios:** tras optimizar, cada ruta se ajusta para terminar lo antes posible y, con ese final, salir lo más tarde posible (sin esperas innecesarias en la primera parada).
6. **Extracción:** se recorren las rutas para obtener secuencia, ETA, km y carga; los pedidos no visitados pasan a `unassigned`.

Se descartó una implementación propia del algoritmo por el riesgo **R01** de la matriz de riesgos (complejidad del VRP).

```text
pedidos ──► filtro de imposibles ──► modelo OR-Tools ──► solución inicial ──► Guided Local Search (3 s)
                    │                                                              │
                    └──► unassigned (motivo)                       rutas + ETA + km ◄┘
```

---

## 5. Indicador de ahorro

Para el objetivo **O2** del Project Charter (≥ 15 % menos km que la planificación manual), se compara con una **referencia sin optimizar**: los mismos pedidos en orden de alta, llenando cada vehículo hasta su capacidad. Es lo que haría un despachador sin herramienta.

El test `test_optimization_beats_sequential_baseline_by_15_percent` comprueba este objetivo con datos sintéticos. La referencia se calcula sobre los **mismos pedidos servidos**, para que la comparación sea justa cuando alguno queda sin asignar.

---

## 6. Reasignación dinámica ante averías (RF8)

El mismo optimizador se reutiliza cuando despacho marca una avería (`POST /api/routes/{id}/breakdown`):

1. Se bloquea la maniobra si la ruta averiada tiene una parada **en curso** (el conductor ya hizo check-in): primero debe registrarse su resultado.
2. **Pedidos a mover:** solo las paradas **pendientes** de la ruta averiada. Las entregadas o fallidas se quedan en su ruta con su evidencia.
3. **Rutas receptoras:** rutas del mismo plan, asignadas, con conductor, sin avería y **sin paradas iniciadas**.
4. Se reoptimiza la **carga completa** de las receptoras más los pedidos a mover, con las mismas restricciones.
5. **Todo o nada:** si algún pedido queda sin asignar, la API responde **HTTP 409** y no cambia nada. Si todo cabe, se actualizan secuencias y ETA en una transacción, se registra un evento de auditoría y se avisa a conductores y clientes (RF10).

---

## 7. Parámetros configurables

Se ajustan por variables de entorno (`backend/app/config.py`):

| Parámetro | Por defecto | Efecto |
| --- | --- | --- |
| `SHIFT_START` / `SHIFT_END` | 08:00 / 20:00 | Turno de reparto |
| `AVG_SPEED_KMH` | 30 | Velocidad media para los tiempos de viaje |
| `ROAD_FACTOR` | 1,3 | Corrige la línea recta a distancia por calle |
| `OPTIMIZER_TIME_LIMIT_S` | 3 | Tiempo máximo de búsqueda; más tiempo puede mejorar algo la solución |
| `BALANCE_COEFFICIENT` | 2 | Peso de la ruta más larga cuando se equilibra la carga |
| `DEPOT_LAT` / `DEPOT_LNG` | Almacén demo | Punto de salida y llegada |

---

## 8. Rendimiento medido

Simulador reproducible (`python -m app.simulate --orders N --seed 20261128`), 4 vehículos, equipo local (Windows, Python 3.12):

| Pedidos | Asignados | Km secuencial | Km optimizado | Diferencia | Tiempo |
| --- | --- | --- | --- | --- | --- |
| 40 | 40 / 40 | 881,94 | 302,66 | 65,7 % | 3,03 s |
| 100 | 97 / 100 | 2.463,78 | 442,40 | 81,0 % | 3,08 s |

- **RF3 (< 30 s para 100 pedidos): cumplido** con amplio margen. El tiempo lo marca el límite de búsqueda de 3 s, no el tamaño del problema.
- Con 100 pedidos y solo 4 vehículos, 3 quedan sin asignar por capacidad o turno: el optimizador lo informa con su motivo en vez de fallar.
- Son datos sintéticos: la diferencia mide la calidad del algoritmo frente al orden de alta, **no** ahorro real de combustible.

---

## 9. Pruebas automatizadas

| Prueba | Qué protege |
| --- | --- |
| `test_all_orders_served_when_capacity_is_enough` | Si hay capacidad, se sirven todos los pedidos |
| `test_vehicle_capacity_is_respected` | Ninguna ruta supera kg ni m³ |
| `test_time_windows_are_respected` | Cada ETA cae dentro de su ventana |
| `test_order_heavier_than_any_vehicle_is_unassigned` | Motivo claro para pedidos imposibles |
| `test_window_outside_shift_is_unassigned` | Ventanas fuera del turno se apartan |
| `test_no_vehicles_leaves_everything_unassigned` | Caso límite sin flota |
| `test_optimization_beats_sequential_baseline_by_15_percent` | Objetivo O2 del Charter |
| `test_balancing_shortens_the_longest_route` | Efecto de RFC-002 |
| `test_route_distance_and_load_are_reported` | Km y carga coherentes |
| `test_synthetic_case_is_reproducible_for_the_same_seed` | Reproducibilidad del simulador (RF19) |
| `test_breakdown_*` (`test_sprint3_api.py`) | Reasignación todo o nada y conservación del historial |

---

## 10. Limitaciones y evolución

| Limitación actual | Mejora prevista | Estado |
| --- | --- | --- |
| Distancias en línea recta × 1,3 | Matriz de distancias y tiempos reales de Mapbox | Código listo; requiere credenciales (RF17) |
| Velocidad media constante | Tiempos por franja horaria (tráfico) | Fuera del MVP |
| Un solo almacén | Multi-depósito | Fuera del MVP |
| Solo las rutas no iniciadas reciben pedidos tras una avería | Insertar pedidos en rutas en curso respetando lo ya recorrido | Fuera del MVP |
| Límite fijo de 3 s | Ajustar el límite según el número de pedidos | Fuera del MVP |

---

## 11. Cómo modificar el algoritmo con seguridad

1. Cambia el modelo solo en `optimize_routes()`; las rutas de la API lo llaman con los parámetros de `config.py`.
2. Ejecuta `python -m pytest tests/test_optimizer.py tests/test_simulate.py tests/test_sprint3_api.py`.
3. Compara con el simulador (`--orders 40` y `--orders 100`, misma semilla) antes y después del cambio, y anota los resultados en §8.
4. Si el cambio altera el alcance o los tiempos comprometidos, abre una RFC (ver `08_Control_Cambios.md`).
