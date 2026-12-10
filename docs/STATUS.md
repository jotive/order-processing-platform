# Estado — order-processing-platform

Proyecto de portafolio (backend Python: FastAPI, SQLAlchemy async, Postgres, Redis). Formato: `Core/docs/status-protocol.md`.

## Retomar

- **Bloqueo en cambios de estado** (2026-12-09): `update_status` lee la orden con `SELECT … FOR UPDATE`, así una cancelación y una confirmación simultáneas ya no pasan las dos la validación de `_TRANSITIONS` (`15fc2f5`, 2 tests unitarios). Falta la prueba de integración con dos sesiones concurrentes contra Postgres (Docker no estaba arriba). descartado: compare-and-set con `UPDATE … WHERE status = :current` (el bloqueo de fila es el cambio más chico y mantiene la carga de `items`).

## T-001 · Cambios de estado seguros ante peticiones concurrentes
- status: in-progress
- owner: claude
- verified: 2026-12-09
- evidence: commit 15fc2f5 (fix: lock the order row while checking a status transition); tests/unit/test_status_update_locking.py 2/2
- verify: `git -C F:/products/jotive/order-processing-platform log --oneline -1 -- app/services/order_repository.py`
- pendiente: correr `tests/integration/test_status_concurrency.py` (escrito 2026-12-09, sin correr: Docker Desktop no arrancó en JOSSEPC tras 2 intentos, el proceso se cierra solo). Pasos: abrir Docker Desktop a mano, `docker compose up -d db`, crear la base `opp_test` (`docker compose exec db createdb -U opp opp_test`) y `.venv/Scripts/python.exe -m pytest tests/integration -q`.
- machine: personal
