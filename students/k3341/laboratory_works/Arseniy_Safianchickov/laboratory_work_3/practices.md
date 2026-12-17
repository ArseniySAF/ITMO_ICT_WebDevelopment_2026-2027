# Практики 3.1 и 3.2

Практика 3.1 выполняется в [проекте практики 2.1](../laboratory_work_2/practices.md) на SQLite. Практика 3.2 использует PostgreSQL и базу `lab3_practice`.

## Запуск

Выполни команды из корня репозитория. Если нужны все данные практик 2.1–2.3, загрузи `owners_demo` в пустую базу сразу после миграций, до первого запуска `practice31`.

```bash
bash ./setup-lab-tools.sh
LAB_PY=.lab-tools/venv/bin/python
WEB=students/k3341/practical_works/Arseniy_Safianchickov/simple_django_web_project
"$LAB_PY" "$WEB/manage.py" migrate
"$LAB_PY" "$WEB/manage.py" practice31
"$LAB_PY" "$WEB/manage.py" test project_first_app

# Практика 3.2. Создай базу только при первом запуске.
docker compose exec -T postgres createdb -U hotel lab3_practice

PRACTICE=students/k3341/practical_works/Arseniy_Safianchickov/simple_drf_project
LAB_PY=.lab-tools/venv/bin/python
export PGPASSWORD="$(cat .lab-tools/postgres.password)"

"$LAB_PY" "$PRACTICE/manage.py" migrate
"$LAB_PY" "$PRACTICE/manage.py" loaddata warriors_demo
"$LAB_PY" "$PRACTICE/manage.py" test practice
"$LAB_PY" "$PRACTICE/manage.py" runserver 127.0.0.1:8001
```

Команда `practice31` заполняет свои данные и выводит JSON. Повторный запуск сохраняет те же записи. `warriors_demo` загружает исходные данные для практики 3.2, поэтому повторная загрузка возвращает этим записям исходные значения.

## Практика 3.1. Запросы Django ORM

В `project_first_app/models.py` описаны автовладелец, автомобиль, удостоверение и период владения. Связь между владельцами и автомобилями проходит через `Ownership`. Периоды на каждом автомобиле можно посмотреть через обратную связь `ownerships`. Команда создала 6 владельцев, 5 автомобилей, 6 удостоверений и 10 записей о владении. У каждого владельца от одной до двух машин.

| Задание | Что используется | Результат |
| --- | --- | --- |
| Автомобили Toyota | `filter(brand="Toyota")` | Corolla и Camry |
| Владельцы по имени Олег | `filter(first_name="Олег")` | Соколов и Петров |
| Удостоверение случайного владельца | `order_by("?")` возвращает ID владельца. По `owner_id` выбирается его удостоверение. | Номер и дата выдачи зависят от выбранного владельца. |
| Владельцы красных машин | `filter(cars__color="красный").distinct()` | Соколов, Петров, Волкова и Смирнова |
| Владение началось в 2010 году | `filter(ownerships__starts_on__year=2010).distinct()` | Соколов, Петров и Кузнецов |
| Дата выдачи самого раннего удостоверения | `Min("issued_on")` | 04.02.2008 |
| Последняя дата владения Corolla | `Max(Coalesce("ends_on", Value(today)))` по записям Corolla | 31.12.2024 |
| Количество машин у каждого владельца | `annotate(car_count=Count("cars", distinct=True))` | Соколов 2, Петров 1, Волкова 2, Орлова 2, Кузнецов 1, Смирнова 2 |
| Количество машин по маркам | `values("brand").annotate(car_count=Count("pk"))` | Toyota 2, Ford 1, Kia 1, Lada 1 |
| Владельцы по дате выдачи удостоверения | `annotate(issued_on=Min("licenses__issued_on")).order_by("issued_on", "pk")` | Орлова, Соколов, Петров, Кузнецов, Смирнова, Волкова |

Команда находится в `simple_drf_project/orm_queries/management/commands/practice31.py`. Прежний вызов через `simple_drf_project/manage.py practice31` также использует настройки проекта 2.1. Существующие таблицы PostgreSQL при этом не меняются. При подсчёте машин один повторный период владения той же машиной учитывается один раз.

## Практика 3.2. Представления и сериализаторы DRF

У воина есть имя, уровень, категория и профессия. Список умений связан через `SkillOfWarrior`, где хранится уровень освоения каждого умения. Вложенная профессия выбирается через `select_related`, уровни и умения подгружаются через `prefetch_related`.

| Метод и путь | Что делает |
| --- | --- |
| `GET /api/skills/` | Возвращает список умений. |
| `POST /api/skills/` | Создаёт умение по полю `title`. |
| `GET /api/warriors/professions/` | Возвращает воинов с вложенными профессиями. |
| `GET /api/warriors/skills/` | Возвращает воинов с вложенными умениями и их уровнями. |
| `GET /api/warriors/1/` | Возвращает воина, его профессию и умения одним HTTP-запросом. |
| `PATCH /api/warriors/1/` | Меняет переданные поля. `skills` при передаче заменяет список умений. |
| `PUT /api/warriors/1/` | Принимает все обязательные поля воина. |
| `DELETE /api/warriors/1/` | Удаляет воина и его связи с умениями. |

Список и создание умений реализованы в `APIView`. Для воинов используются типовые представления DRF. Например, у Алексея профессия «Разработчик», уровни Python и SQL равны 5 и 3.

```bash
curl http://127.0.0.1:8001/api/warriors/1/
curl -X POST http://127.0.0.1:8001/api/skills/ \
  -H 'Content-Type: application/json' -d '{"title":"Git"}'
curl -X PATCH http://127.0.0.1:8001/api/warriors/1/ \
  -H 'Content-Type: application/json' -d '{"level":9}'
```

[Задание практики 3.1](https://rendex85.github.io/ITMO_ICT_WebDevelopment_Docs/lab3/practice1/) · [Задание практики 3.2](https://rendex85.github.io/ITMO_ICT_WebDevelopment_Docs/lab3/practice2/)
