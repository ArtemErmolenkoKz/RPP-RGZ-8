# Модель заявки на открытие счёта

Клиент — внешний участник. Менеджер, комплаенс, бэк-офис и система действуют в пуле банка.
Модель to-be открывается в BPMN Modeler (process.bpmn). Диаграмма состояний строится
командой `dot -Tpng states.dot -o states.png`. Обе диаграммы доступны в PNG.

| Код | Название | Что происходит |
|---|---|---|
| submitted | Подана | Менеджер проверяет комплект документов новой или повторно поданной заявки. |
| revision | Доработка | Банк ожидает дополнение от клиента в течение трёх дней. |
| checking | Параллельные проверки | Комплаенс и бэк-офис независимо фиксируют заключения. |
| reviewed | Заключения получены | Оба результата записаны, система может принять решение. |
| ready | Одобрена | Бэк-офис может присвоить номер счёта. |
| opened | Счёт открыт | Бэк-офис зарегистрировал уникальный номер счёта. |
| rejected | Отказ | Банк отклонил заявку по одному или двум отрицательным заключениям. |
| expired | Срок истёк | Система закрыла заявку по событию таймера. |
| cancelled | Отменена | Клиент отозвал заявку до начала параллельных проверок. |

## Таблица переходов

| Текущее состояние | Действие | Роль | Условие | Новое состояние |
|---|---|---|---|---|
| — | create | client | Входные поля корректны | submitted |
| submitted | return | manager | documents_complete = false, указана причина | revision |
| submitted | start | manager | documents_complete = true | checking |
| submitted | cancel | client | Клиент отзывает заявку | cancelled |
| revision | resubmit | client | Передано documents_complete = true | submitted |
| revision | cancel | client | Клиент отзывает заявку | cancelled |
| revision | expire | system | Событие таймера 3 дня, вызывается вручную | expired |
| checking | screen | compliance | compliance_ok пусто, передан passed, details_ok пусто | checking |
| checking | screen | compliance | compliance_ok пусто, передан passed, details_ok заполнено | reviewed |
| checking | verify | back_office | details_ok пусто, передан passed, compliance_ok пусто | checking |
| checking | verify | back_office | details_ok пусто, передан passed, compliance_ok заполнено | reviewed |
| reviewed | decide | system | compliance_ok и details_ok истинны | ready |
| reviewed | decide | system | Хотя бы одно заключение отрицательное | rejected |
| ready | open | back_office | Указан свободный 20-значный номер счёта | opened |

У четырёх конечных состояний исходящих переходов нет. Список доступных действий
показывает действия роли в текущем состоянии до проверки условий. Для screen и
verify итог false является заполненным заключением. Повторная запись запрещена.
