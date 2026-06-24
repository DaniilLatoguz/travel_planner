from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app import (  # noqa: F401  (imported so tables register on Base.metadata)
    crud,
    models,
)
from app.artic import ArticAPIError
from app.database import Base, engine
from app.routers import places, projects

# Create database tables on startup.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Travel Planner API", version="1.0.0")

app.include_router(projects.router)
app.include_router(places.router)


# ---------- Exception handlers: map domain errors to HTTP responses ----------

@app.exception_handler(ArticAPIError)
async def artic_api_error_handler(request: Request, exc: ArticAPIError):
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"detail": "The Art Institute API is currently unavailable."},
    )


@app.exception_handler(crud.PlaceNotFoundInAPIError)
async def place_not_found_in_api_handler(
        request: Request,
        exc: crud.PlaceNotFoundInAPIError):
    return JSONResponse(
        status_code=422,  # Unprocessable Entity
        content={"detail": f"Artwork '{exc}' was not found in the Art Institute API."},
    )


@app.exception_handler(crud.DuplicatePlaceError)
async def duplicate_place_handler(
        request: Request,
        exc: crud.DuplicatePlaceError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": f"Place '{exc}' is already in this project."},
    )


@app.exception_handler(crud.PlaceLimitError)
async def place_limit_handler(request: Request, exc: crud.PlaceLimitError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "detail": f"A project cannot have more than {crud.MAX_PLACES_PER_PROJECT} places." # noqa: E501
        },
    )


@app.exception_handler(crud.ProjectHasVisitedPlacesError)
async def project_has_visited_places_handler(
        request: Request, exc: crud.ProjectHasVisitedPlacesError
):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "A project with visited places cannot be deleted."},
    )


@app.get("/", tags=["health"])
def health_check():
    """Simple health-check endpoint."""
    return {"status": "ok"}
