from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "", response_model=schemas.ProjectRead, status_code=status.HTTP_201_CREATED
)
async def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    """
    Create a project, optionally with an initial list of places.
    """
    return await crud.create_project(db, payload)


@router.get("", response_model=list[schemas.ProjectRead])
def list_projects(db: Session = Depends(get_db)):
    """List all projects."""
    return crud.list_projects(db)


@router.get("/{project_id}", response_model=schemas.ProjectRead)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Get a single project by id."""
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.patch("/{project_id}", response_model=schemas.ProjectRead)
def update_project(
    project_id: int, payload: schemas.ProjectUpdate, db: Session = Depends(get_db)
):
    """Update a project's name, description or start date."""
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found")
    return crud.update_project(db, project, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    """Delete a project (not allowed if any of its places is visited)."""
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found")
    crud.delete_project(db, project)
