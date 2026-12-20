from typing import ClassVar

from fastapi import HTTPException

from app.db import Application
from app.schemas import Action


def require(condition, message):
    if not condition:
        raise HTTPException(422, message)


class State:
    actions: ClassVar[dict[str, str]] = {}

    def apply(self, item: Application, action: str, role: str, data: Action):
        if action not in self.actions:
            raise HTTPException(409, "Действие недоступно в текущем состоянии")
        if self.actions[action] != role:
            raise HTTPException(403, "Недостаточно прав для действия")
        if action == "cancel":
            return "cancelled"
        return self.transition(item, action, data)


class Submitted(State):
    actions: ClassVar[dict[str, str]] = {"return": "manager", "start": "manager", "cancel": "client"}

    def transition(self, item, action, data):
        if action == "return":
            require(not item.documents_complete, "Пакет уже полный")
            require(data.comment, "Укажите причину возврата")
            return "revision"
        require(item.documents_complete, "Не хватает документов")
        return "checking"


class Revision(State):
    actions: ClassVar[dict[str, str]] = {"resubmit": "client", "expire": "system", "cancel": "client"}

    def transition(self, item, action, data):
        if action == "expire":
            return "expired"
        require(data.documents_complete is True, "Приложите недостающие документы")
        item.documents_complete = True
        return "submitted"


class Checking(State):
    actions: ClassVar[dict[str, str]] = {"screen": "compliance", "verify": "back_office"}

    def transition(self, item, action, data):
        require(data.passed is not None, "Нужен результат проверки")
        if action == "screen":
            if item.compliance_ok is not None:
                raise HTTPException(409, "Заключение комплаенса уже получено")
            item.compliance_ok = data.passed
        else:
            if item.details_ok is not None:
                raise HTTPException(409, "Реквизиты уже проверены")
            item.details_ok = data.passed

        # Отрицательное заключение тоже завершает свою ветвь.
        if item.compliance_ok is None or item.details_ok is None:
            return "checking"
        return "reviewed"


class Reviewed(State):
    actions: ClassVar[dict[str, str]] = {"decide": "system"}

    def transition(self, item, action, data):
        if item.compliance_ok and item.details_ok:
            return "ready"
        return "rejected"


class Ready(State):
    actions: ClassVar[dict[str, str]] = {"open": "back_office"}

    def transition(self, item, action, data):
        require(data.account_number, "Укажите номер счёта")
        item.account_number = data.account_number
        return "opened"


class Opened(State):
    pass


class Rejected(State):
    pass


class Expired(State):
    pass


class Cancelled(State):
    pass


STATES = {
    "submitted": Submitted, "revision": Revision, "checking": Checking,
    "reviewed": Reviewed, "ready": Ready, "opened": Opened,
    "rejected": Rejected, "expired": Expired, "cancelled": Cancelled,
}
