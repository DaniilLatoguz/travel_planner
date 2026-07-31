![CI](https://github.com/DaniilLatoguz/travel_planner/actions/workflows/ci.yml/badge.svg)
# Travel Planner API

A small CRUD service that helps travellers plan trips and collect places they want
to visit. A **project** is a collection of **places**; places are imported from the
[Art Institute of Chicago API](https://api.artic.edu/docs/) and validated before they
are stored. Travellers can add notes to a place, mark it as visited, and once every
place in a project is visited, the project is automatically marked as **completed**.

## Tech stack

- **Python** + **FastAPI**
- **SQLAlchemy** ORM with **SQLite**, schema managed by **Alembic** migrations
- **Pydantic** + **pydantic-settings** for validation and configuration
- **httpx** (async) for the third-party API integration, with in-memory caching
- **Pytest** for the test suite
- **Docker** / **docker-compose** for containerized runs

## Features

- Full CRUD for travel projects
- Create a project together with its places in a single request
- Add / list / get / update places within a project
- Mark a place as visited and update its notes
- Validation against the Art Institute API before a place is stored
- Asynchronous calls to the external API, with in-memory caching of responses
- Business rules:
  - Maximum 10 places per project
  - The same place cannot be added to a project twice
  - A project cannot be deleted while any of its places is marked as visited
  - A project is completed automatically once all of its places are visited

## Project structure

```
travel_planner/
|-- alembic/
|   |-- versions/           # migration scripts
|   `-- env.py              # Alembic configuration
|-- app/
|   |-- routers/
|   |   |-- projects.py     # /projects endpoints
|   |   `-- places.py       # /projects/{id}/places endpoints
|   |-- artic.py            # Art Institute API client
|   |-- config.py           # settings loaded from environment
|   |-- crud.py             # database operations and business rules
|   |-- database.py         # engine, session, get_db dependency
|   |-- main.py             # app setup and exception handlers
|   |-- models.py           # SQLAlchemy models
|   `-- schemas.py          # Pydantic schemas
|-- tests/
|   `-- test_api.py
|-- .env.example
|-- alembic.ini
|-- Dockerfile
|-- docker-compose.yml
`-- requirements.txt
```

## Running locally

```bash
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head                 # create the database schema
uvicorn app.main:app --reload
```

The API is then available at `http://127.0.0.1:8000`.

## Running with Docker

```bash
docker compose up --build
```

The API is available at `http://127.0.0.1:8000`.

## API documentation

FastAPI generates interactive OpenAPI documentation automatically:

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI schema (JSON):** `http://127.0.0.1:8000/openapi.json`

## Endpoints

| Method | Path                                      | Description                          |
|--------|-------------------------------------------|--------------------------------------|
| GET    | `/projects`                               | List all projects                    |
| POST   | `/projects`                               | Create a project (with optional places) |
| GET    | `/projects/{project_id}`                  | Get a single project                 |
| PATCH  | `/projects/{project_id}`                  | Update a project                     |
| DELETE | `/projects/{project_id}`                  | Delete a project                     |
| GET    | `/projects/{project_id}/places`           | List places of a project             |
| POST   | `/projects/{project_id}/places`           | Add a place to a project             |
| GET    | `/projects/{project_id}/places/{place_id}`| Get a single place                   |
| PATCH  | `/projects/{project_id}/places/{place_id}`| Update notes / mark as visited       |

## Example requests

Create a project with two places (external IDs are Art Institute artwork IDs):

```bash
curl -X POST http://127.0.0.1:8000/projects \
  -H "Content-Type: application/json" \
  -d '{
        "name": "Chicago Art Trip",
        "description": "Museums to visit",
        "start_date": "2026-08-01",
        "places": [{"external_id": "28560"}, {"external_id": "27992"}]
      }'
```

Add a place to an existing project:

```bash
curl -X POST http://127.0.0.1:8000/projects/1/places \
  -H "Content-Type: application/json" \
  -d '{"external_id": "20684"}'
```

Mark a place as visited:

```bash
curl -X PATCH http://127.0.0.1:8000/projects/1/places/1 \
  -H "Content-Type: application/json" \
  -d '{"visited": true}'
```

## Running the tests

```bash
pytest
```

The tests use a separate in-memory database and a mocked Art Institute client, so they
run quickly and do not require network access.

## Database migrations

The database schema is managed with **Alembic**. After installing the
dependencies, create the schema with:

```bash
alembic upgrade head
```

To create a new migration after changing the models:

```bash
alembic revision --autogenerate -m "Describe your change"
alembic upgrade head
```

## Caching

Responses from the Art Institute API are cached in memory by `external_id`, so
repeated lookups for the same artwork do not trigger duplicate network calls.
The cache lives for the lifetime of the process; for a production, multi-process
deployment it could be replaced with a shared cache such as Redis.
