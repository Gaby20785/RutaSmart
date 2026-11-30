# Operación local, staging y producción

## Entornos

| Entorno | Configuración | Exposición prevista | Base de datos |
|---|---|---|---|
| Desarrollo | SQLite y defaults locales; `docker compose up` opcional. | Frontend `127.0.0.1:8080`, API `127.0.0.1:8000`, Postgres `127.0.0.1:5432`. | SQLite en desarrollo o Postgres en Compose. |
| Staging | `.env.staging` creado desde `.env.staging.example`; secretos y proyecto Compose exclusivos. | Puertos de loopback; proxy inverso TLS requerido delante del frontend. | DB `rutasmart_staging`; volumen separado por nombre de proyecto. |
| Producción | `.env.production` creado desde ejemplo distinto; secrets únicos y rotados. | Puertos de loopback; TLS, control de acceso y respaldo administrados en host. | DB `rutasmart_production`; volumen independiente. |

Los ejemplos contienen texto marcador deliberado y **no sirven para poner el servicio a producción**. No guardes credenciales reales en Git ni envíes secretos por chat.

## Preparar un entorno en servidor

1. Aprovisiona Docker Engine/Compose, un proxy HTTPS con certificado vigente y un volumen persistente con política de respaldo/retención.
2. Clona el repositorio en la ruta acordada. Crea `.env.staging` (o `.env.production`) a partir del ejemplo y sustituye `SECRET_KEY`, credenciales PostgreSQL y dominios. Utiliza claves distintas por entorno.
3. Configura el proxy para terminar HTTPS y reenviar solicitudes y WebSocket al puerto frontend de loopback. `nginx.conf` conserva `Upgrade`/`Connection` y el timeout; `client_max_body_size` permite evidencias del prototipo.
4. Desde `sprint 3/RutaSmart`, ejecuta `bash ops/deploy.sh staging` o `./ops/deploy.ps1 -Environment staging`. Revisa `docker compose ps` y `/api/health` a través del proxy TLS.
5. Para automatizar desde Actions, define GitHub Environments protegidos `staging` / `production`. Agrega como variables `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_PATH` y `DEPLOY_PORT`; como secretos, `DEPLOY_SSH_PRIVATE_KEY` y `DEPLOY_KNOWN_HOSTS`. Revisa y dispara **RutaSmart · Deploy manual a entorno** con el entorno correcto.

## Rollback y operación segura

- Anota el SHA del deploy y conserva la imagen/contenedor anterior antes de publicar una versión.
- No hagas `git reset` remoto automático: restaura el SHA anterior mediante un run manual revisado y valida datos después del rollback.
- La aplicación crea tablas nuevas y añade `vehicles.is_broken` mediante migración aditiva al inicio. No sustituye Alembic ni permite rollbacks destructivos de esquema.
- Los documentos y fotos continúan codificados en Base64 como límite del prototipo. Usa únicamente registros sintéticos hasta definir almacenamiento de objetos, cifrado/retención y accesos.
- WebSocket mantiene conexiones en la memoria del proceso. Mantén una sola réplica API; varias requieren un broker compartido y verificación de afinidad.
- El workflow puede configurarse sin host y entonces solo declara que no desplegó. CI configura un servicio PostgreSQL en GitHub Actions, pero debe ejecutarse realmente antes de decir que el job está verde.

## Estado de esta entrega

- `docker compose --env-file .env.staging.example config --quiet`: **OK**.
- `docker compose up`: no ejecutado; el daemon local no estaba activo.
- GitHub Actions: archivos de CI/CD en raíz, **no ejecutados remotamente**.
- Staging/producción: no provisionados ni publicados; no se entregó host ni credenciales.
- HTTPS real, WebSocket móvil y rollback: pendientes de comprobar en el servidor.
