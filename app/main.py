from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import APP_VERSION
from app.db import Base, engine, get_session
from app.models import Task
from app.schemas import Health, TaskCreate, TaskRead


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Small demo: create tables on startup instead of running migrations.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Tasks API",
    version=APP_VERSION,
    description="A small task tracker used to demo Docker Compose, IaC, CI/CD and MCP.",
    lifespan=lifespan,
)

SessionDep = Annotated[Session, Depends(get_session)]


def _get_or_404(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task


@app.get("/health", response_model=Health, tags=["ops"])
def health(session: SessionDep) -> Health:
    try:
        session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "unavailable"
    overall = "ok" if db_status == "ok" else "degraded"
    return Health(status=overall, database=db_status, version=APP_VERSION)


@app.get("/tasks", response_model=list[TaskRead], tags=["tasks"])
def list_tasks(
    session: SessionDep,
    done: Annotated[bool | None, Query(description="Filter by completion state")] = None,
) -> list[Task]:
    stmt = select(Task).order_by(Task.id)
    if done is not None:
        stmt = stmt.where(Task.done == done)
    return list(session.scalars(stmt))


@app.post("/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: TaskCreate, session: SessionDep) -> Task:
    task = Task(title=payload.title, description=payload.description)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@app.get("/tasks/{task_id}", response_model=TaskRead, tags=["tasks"])
def get_task(task_id: int, session: SessionDep) -> Task:
    return _get_or_404(session, task_id)


@app.patch("/tasks/{task_id}/complete", response_model=TaskRead, tags=["tasks"])
def complete_task(task_id: int, session: SessionDep) -> Task:
    task = _get_or_404(session, task_id)
    task.done = True
    session.commit()
    session.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
def delete_task(task_id: int, session: SessionDep) -> None:
    task = _get_or_404(session, task_id)
    session.delete(task)
    session.commit()
