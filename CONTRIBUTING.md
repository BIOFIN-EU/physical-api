# Contributing to physical-api

Please read the [BIOFIN-EU contributing guide](https://github.com/BIOFIN-EU/.github/blob/main/CONTRIBUTING.md) first. This file adds the rules that are specific to this service.

## Running the tests

The tests write to a database. Never run them against a database that holds real data; create a throwaway database, run the tests against it and drop it afterwards. With the services running in Docker (see deploy-biofin-services):

```bash
docker exec physical-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -qc "CREATE DATABASE physical_pytest_tmp"'
docker exec -w /usr/src/application -e POSTGRES_DB=physical_pytest_tmp physical-api python -m pytest -q tests
docker exec physical-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -qc "DROP DATABASE physical_pytest_tmp"'
```

Tests that store files in MinIO must delete what they store.

## Pathways

The pathways are defined in `app/workflow_configs/workflows.json`. Projects in progress depend on these definitions, so:

- do not change the order of steps, add or remove steps, or change which role completes a step without opening an issue first;
- `tests/test_workflow_config.py` must pass after any change to the configuration;
- in the financing pathways (Private Lending and Public/Private Financing), only the Borrower completes steps; do not add ways of recording a step on someone else's behalf.

## Access to data

- Files are stored in MinIO, which is not reachable from outside. Files are only served through the API, after checking the user's access to the project (`require_case_permission`).
- Every endpoint that returns project data must check the user's access to that project.

## Database migrations and deployment

Database changes are made with Alembic (`alembic/versions`). If your change includes a migration, say so in the pull request. To deploy it: stop the service, back up the database, run the migration, then start the new version. After any backend change, restart both `physical-api` and `physical-worker`, as the worker runs the same code.
