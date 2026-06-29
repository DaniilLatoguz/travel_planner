from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/projects/{project_id}/places", tags=["places"])


@router.post("", response_model=schemas.PlaceRead,
             status_code=status.HTTP_201_CREATED)
async def add_place(project_id: int,
              payload: schemas.PlaceCreate,
              db: Session = Depends(get_db)):
    """
    Add a place to an existing project (validated against the Art Institute API).
    """
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found")
    return await crud.add_place_to_project(db, project, payload)


@router.get("", response_model=list[schemas.PlaceRead])
def list_places(project_id: int, db: Session = Depends(get_db)):
    """List all places of a project."""
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found")
    return crud.list_places(db, project_id)


@router.get("/{place_id}", response_model=schemas.PlaceRead)
def get_place(project_id: int, place_id: int, db: Session = Depends(get_db)):
    """Get a single place within a project."""
    place = crud.get_place(db, project_id, place_id)
    if place is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Place not found")
    return place


@router.patch("/{place_id}", response_model=schemas.PlaceRead)
def update_place(
    project_id: int,
        place_id: int, payload: schemas.PlaceUpdate,
        db: Session = Depends(get_db)
):
    """Update a place's notes and/or mark it as visited."""
    place = crud.get_place(db, project_id, place_id)
    if place is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Place not found")
    return crud.update_place(db, place, payload)
