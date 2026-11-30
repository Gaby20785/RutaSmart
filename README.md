# RutaSmart — proyecto P05 · gestión de proyectos TI

Repositorio público del proyecto de logística **RutaSmart**. Contiene tres entregas separadas, construidas como incrementos independientes sobre el mismo MVP.

## Contenido

| Carpeta / archivo | Contenido |
|---|---|
| [`sprint 1/`](sprint%201/) | Código base y presentación de la primera entrega |
| [`sprint 2/`](sprint%202/) | Código actualizado, review/retrospectiva, presentación y guion de demo |
| [`sprint 3/`](sprint%203/) | Entrega final: Sprint 3 + cierre del MVP (RFC-004), aplicación, simulador, presentación v2 y guion |

## Código

Para ejecutar la versión más reciente, abre [`sprint 3/RutaSmart/README.md`](sprint%203/RutaSmart/README.md). Incluye instalación, usuarios de demostración, configuración, pruebas, simulador y un recorrido de demo.

El Sprint 2 añade asignación de rutas, interfaz móvil del conductor, check-in y evidencia de entrega. El Sprint 3 agrega seguimiento en vivo, reasignación por avería, KPIs, simulación reproducible y configuración de CI/CD. El mismo Sprint 3 agrega además aviso al cliente con enlace de seguimiento, latencia medida, privacidad en logs, modo guantes y la documentación del algoritmo. Mapbox/Twilio siguen en modo demo sin credenciales y la configuración de despliegue no equivale a staging publicado.

## Estado y métricas

- Sprint 1: base técnica, flota, pedidos y optimizador de rutas.
- Sprint 2: se conserva como entrega independiente; su README documenta el corte de **61 pruebas backend**, **8 frontend** y **81 % cobertura** de aquella copia.
- Sprint 3: **31/34 SP**. Cierre del MVP: **16/20 requerimientos completos** (118/126 SP); 82 pruebas backend aprobadas + 1 skip PostgreSQL, 11 frontend, **81,61 % cobertura backend**, lint y build correctos.
- Simulador: 40 pedidos → 65,7 % menos km (3,03 s); 100 pedidos → 81,0 % menos km en 3,08 s (RF3 < 30 s cumplido). Datos sintéticos: no representa ahorro real de combustible.
- Latencia RF11: 50 conductores simulados, p95 = 1,15 s (meta ≤ 5 s), medido en local.
- CI versionado en la raíz (`.github/workflows`). El despliegue queda configurado; falta un servidor de staging con HTTPS.
- Gestión (horas simuladas, 6 h por persona a la semana): al cierre SPI 0,95 · CPI 1,02 · EAC $5.436.120 bajo el BAC de $5.550.000. Detalle en `sprint 3/RutaSmart/docs/07_Presupuesto_EVM.md`.

Las capturas de `sprint 2/recursos/` son del incremento anterior. `sprint 3/recursos/sprint3-*.png` son capturas reales de la versión final con datos de demo sintéticos.
