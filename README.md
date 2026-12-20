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
