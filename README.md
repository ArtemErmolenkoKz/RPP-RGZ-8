# Открытие счетов юридическим лицам

[![CI/CD](https://github.com/ArtemErmolenkoKz/RPP-RGZ-8/actions/workflows/pipeline.yml/badge.svg)](https://github.com/ArtemErmolenkoKz/RPP-RGZ-8/actions/workflows/pipeline.yml)

РГЗ по РПП, вариант 8. Учебный сервис ведёт заявки и историю решений.
Для запуска нужны Docker Compose и Python 3.12. При первом запуске создайте локальный файл пароля.

```bash
test -f .env || python3 -c "import secrets; print('POSTGRES_PASSWORD=' + secrets.token_urlsafe(32))" > .env
docker compose up -d --build
python3 scripts/smoke.py
docker compose ps -a
```

Интерактивная документация — http://localhost:8000/docs. Сервис доступен на 8000.
Тесты добавляют учебные заявки. На запущенном стенде выполните:

```bash
docker compose exec app python -m scripts.create_schema
docker compose run --rm --no-deps -v "$PWD/tests:/service/tests:ro" app python -m pytest -p no:cacheprovider -v
docker compose down
```

Данные хранятся в именованном томе. Для повторного запуска используйте прежний пароль.
В GitHub Actions задайте POSTGRES_PASSWORD в Secrets → Actions.

## Пример работы с API

Базовый путь — `/api/v1/account-applications`. Заголовки для записи — `X-Role` и
`X-Actor` (имя исполнителя латиницей). В Swagger используйте UUID созданной заявки.
Пример тела POST для клиента (роль `client`):

```json
{"company":"ООО Пример","inn":"1234567890","director":"Иванов","address":"Новосибирск","currency":"RUB","documents_complete":true}
```

Далее отправляйте POST на `/{id}/actions/{action}` относительно базового пути.

| Действие | X-Role | Тело |
|---|---|---|
| start | manager | `{}` |
| screen | compliance | `{"passed":true}` |
| verify | back_office | `{"passed":true}` |
| decide | system | `{}` |
| open | back_office | `{"account_number":"40702810000000000001"}` |

Результаты проверок можно отправить в любом порядке. У каждой заявки свой номер
счёта. История доступна через GET `/{id}/history`, список действий — GET
`/{id}/actions` с заголовком X-Role. Для неполного пакета менеджер вызывает
`return` с комментарием. Клиент вызывает `resubmit` с `documents_complete=true`
или отменяет заявку. По истечении трёх дней на доработку роль system вызывает
`expire` вручную. Аутентификация, реальная проверка документов и банковские
операции в учебную модель не входят.
Дополнить описание проекта

[Процесс BPMN](docs/process.png) · [Диаграмма состояний](docs/states.png) · [Таблица переходов](docs/transitions.md)
