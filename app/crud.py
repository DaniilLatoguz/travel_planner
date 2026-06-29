from sqlalchemy.orm import Session

from app import artic, models, schemas

MAX_PLACES_PER_PROJECT = 10


# ---------- Domain exceptions ----------

class PlaceNotFoundInAPIError(Exception):
    """
    Raised when an external_id does not match any artwork in the Art Institute API.
    """


class DuplicatePlaceError(Exception):
    """
    Raised when a place with the same external_id already exists in the project.
    """


class PlaceLimitError(Exception):
    """
    Raised when adding a place would exceed the maximum number of places per project.
    """


class ProjectHasVisitedPlacesError(Exception):
    """
    Raised when trying to delete a project that has at least one visited place.
    """


# ---------- Helpers ----------

def _sync_project_status(project: models.Project) -> None:
    """
    Mark the project as completed when all its places are visited, otherwise active.
    """
    if project.places and all(place.visited for place in project.places):
        project.status = models.ProjectStatus.completed
    else:
        project.status = models.ProjectStatus.active


# ---------- Projects ----------

def get_project(db: Session, project_id: int) -> models.Project | None:
    """Return a single project by id, or None if it does not exist."""
    return db.query(models.Project).filter(models.Project.id == project_id).first()


def list_projects(db: Session) -> list[models.Project]:
    """Return all projects."""
    return db.query(models.Project).all()


async def create_project(db: Session, payload: schemas.ProjectCreate) -> models.Project:
    """
    Create a project, optionally with an initial set of places.

    Every place is validated against the Art Institute API before the project
    is persisted, so an invalid place never results in a half-created project.
    """
    seen_external_ids: set[str] = set()
    validated_places: list[tuple[str, str | None]] = []

    for place in payload.places:
        if place.external_id in seen_external_ids:
            raise DuplicatePlaceError(place.external_id)
        seen_external_ids.add(place.external_id)

        artwork = await artic.get_artwork(place.external_id)  # may raise ArticAPIError
        if artwork is None:
            raise PlaceNotFoundInAPIError(place.external_id)
        validated_places.append((place.external_id, artwork.get("title")))

    project = models.Project(
        name=payload.name,
        description=payload.description,
        start_date=payload.start_date,
    )
    for external_id, title in validated_places:
        project.places.append(models.Place(external_id=external_id, title=title))

    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def update_project(
    db: Session, project: models.Project, payload: schemas.ProjectUpdate
) -> models.Project:
    """Update the provided fields of a project (partial update)."""
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project: models.Project) -> None:
    """
    Delete a project and all of its places.

    A project cannot be deleted if any of its places is already marked as visited.
    """
    if any(place.visited for place in project.places):
        raise ProjectHasVisitedPlacesError(project.id)
    db.delete(project)
    db.commit()


# ---------- Places ----------

def get_place(db: Session, project_id: int, place_id: int) -> models.Place | None:
    """Return a single place that belongs to the given project, or None."""
    return (
        db.query(models.Place)
        .filter(models.Place.id == place_id, models.Place.project_id == project_id)
        .first()
    )


def list_places(db: Session, project_id: int) -> list[models.Place]:
    """Return all places that belong to the given project."""
    return db.query(models.Place).filter(models.Place.project_id == project_id).all()


async def add_place_to_project(
    db: Session, project: models.Project, payload: schemas.PlaceCreate
) -> models.Place:
    """
    Add a single place to an existing project.

    Cheap checks (place limit, duplicates) run before the external API call so
    we do not hit the API for a request that is already invalid.
    """
    if len(project.places) >= MAX_PLACES_PER_PROJECT:
        raise PlaceLimitError(project.id)

    if any(place.external_id == payload.external_id for place in project.places):
        raise DuplicatePlaceError(payload.external_id)

    artwork = await artic.get_artwork(payload.external_id)  # may raise ArticAPIError
    if artwork is None:
        raise PlaceNotFoundInAPIError(payload.external_id)

    place = models.Place(external_id=payload.external_id, title=artwork.get("title"))
    project.places.append(place)
    _sync_project_status(project)

    db.commit()
    db.refresh(place)
    return place


def update_place(
    db: Session, place: models.Place, payload: schemas.PlaceUpdate
) -> models.Place:
    """
    Update a place's notes and/or visited flag.

    Whenever the visited flag changes, the parent project's status is
    recomputed: completed when every place is visited, active otherwise.
    """
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(place, field, value)

    _sync_project_status(place.project)

    db.commit()
    db.refresh(place)
    return place
