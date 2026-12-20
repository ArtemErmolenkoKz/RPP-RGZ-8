from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as WebError

from app.db import Application, History, Session
from app.schemas import (
    Action,
    ApplicationView,
    Error,
    Event,
    Health,
    NewApplication,
    Page,
)
from app.states import STATES

app = FastAPI(title="Открытие счетов юридическим лицам")
BASE = "/api/v1/account-applications"


def error(status, code, detail):
    return JSONResponse(Error(error=code, detail=detail).model_dump(), status_code=status)


@app.exception_handler(WebError)
async def http_error(request, exc):
    codes = {403: "forbidden", 404: "not_found", 409: "invalid_state", 422: "condition"}
    return error(exc.status_code, codes.get(exc.status_code, "http_error"), exc.detail)


@app.exception_handler(RequestValidationError)
async def invalid_data(request, exc):
    problem = exc.errors()[0]
    field = ".".join(str(part) for part in problem["loc"])
    return error(422, "validation", f"{field}: {problem['msg']}")


@app.exception_handler(IntegrityError)
async def duplicate(request, exc):
    return error(422, "conflict", "Номер заявки или счёта уже занят")


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return error(503, "database", "База данных недоступна")


@app.get("/health")
def health() -> Health:
    with Session() as db:
        db.execute(text("SELECT 1"))
    return Health(status="ok", db="ok")


def find(db, item_id, lock=False):
    item = db.get(Application, item_id, with_for_update=lock)
    if item is None:
        raise HTTPException(404, "Заявка не найдена")
    return item


def record(db, item, action, previous, role, actor, comment):
    db.add(History(
        application_id=item.id, action=action, from_status=previous,
        to_status=item.status, actor_role=role, actor=actor, comment=comment,
    ))


@app.post(BASE, status_code=201)
def create(data: NewApplication, x_role: str = Header(), x_actor: str = Header(pattern=r"\S")) -> ApplicationView:
    if x_role != "client":
        raise HTTPException(403, "Заявку создаёт клиент")
    with Session.begin() as db:
        number = "ACC-" + uuid4().hex[:12].upper()
        item = Application(number=number, **data.model_dump())
        db.add(item)
        db.flush()
        record(db, item, "create", None, x_role, x_actor, "")
        return ApplicationView.model_validate(item)


@app.get(BASE)
def applications(
    status: Annotated[list[str] | None, Query()] = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    inn: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page:
    filters = []
    if status:
        filters.append(Application.status.in_(status))
    if created_from:
        filters.append(Application.created_at >= created_from)
    if created_to:
        filters.append(Application.created_at <= created_to)
    if inn:
        filters.append(Application.inn == inn)
    with Session() as db:
        total = db.scalar(select(func.count()).select_from(Application).where(*filters))
        query = select(Application).where(*filters).order_by(Application.created_at.desc(), Application.id)
        items = db.scalars(query.limit(limit).offset(offset)).all()
        return Page(items=items, total=total)


@app.get(BASE + "/{item_id}")
def get_one(item_id: UUID) -> ApplicationView:
    with Session() as db:
        return ApplicationView.model_validate(find(db, item_id))


@app.get(BASE + "/{item_id}/actions")
def actions(item_id: UUID, x_role: str = Header()) -> list[str]:
    with Session() as db:
        item = find(db, item_id)
        state = STATES[item.status]()
        return [name for name, role in state.actions.items() if role == x_role]


@app.post(BASE + "/{item_id}/actions/{action}")
def execute(item_id: UUID, action: str, data: Action, x_role: str = Header(),
            x_actor: str = Header(pattern=r"\S")) -> ApplicationView:
    with Session.begin() as db:
        # Два заключения могут прийти одновременно. Второй запрос увидит результат первого.
        item = find(db, item_id, lock=True)
        previous = item.status
        state = STATES[previous]()
        item.status = state.apply(item, action, x_role, data)
        item.updated_at = datetime.now(UTC)
        record(db, item, action, previous, x_role, x_actor, data.comment)
        return ApplicationView.model_validate(item)


@app.get(BASE + "/{item_id}/history")
def history(item_id: UUID) -> list[Event]:
    with Session() as db:
        find(db, item_id)
        query = select(History).where(History.application_id == item_id).order_by(History.id)
        return [Event.model_validate(row) for row in db.scalars(query)]
