# Практики 4.2 и 4.3. Vue.js и CORS

## Практика 4.2. Список воинов

В [практике 4.2](https://rendex85.github.io/ITMO_ICT_WebDevelopment_Docs/lab4/practice2/) я использовал Vue 3, Vue Router, Vuetify и Axios. Сервер работает с моделью Warrior и сериализатором из [практики 3.2](../laboratory_work_3/practices.md). Для упражнения я выделил отдельные настройки Django, маршруты и базу SQLite. Записи из формы не попадают в PostgreSQL.

### Запуск

В первом терминале из корня репозитория запусти сервер практики. На Mac с Apple Silicon зависимости можно установить через скрипт проекта без запуска Docker.

```bash
bash ./setup-lab-tools.sh --skip-postgres
PR=students/k3341/practical_works/Arseniy_Safianchickov/simple_drf_project
.lab-tools/venv/bin/python "$PR/manage.py" migrate --settings=practice.settings4
.lab-tools/venv/bin/python "$PR/manage.py" runserver 127.0.0.1:8001 --settings=practice.settings4
```

Во втором терминале из корня репозитория запусти клиент. Для сборки подойдёт Node.js 24 LTS с npm.

```bash
cd students/k3341/laboratory_works/Arseniy_Safianchickov/laboratory_work_4
npm ci
npm run build
npm run dev
```

Открой [первый компонент](http://127.0.0.1:5173/hi) и перейди по ссылке к [списку воинов](http://127.0.0.1:5173/warriors). Введи имя, выбери расу и нажми «Создать». Новая запись появится в начале списка. На узком экране поля и кнопка располагаются друг под другом.

![Форма создания воина и три записи в списке](warriors.png)

### Как обновляется список

| Действие | Запрос | Результат |
| --- | --- | --- |
| Открытие страницы или кнопка «Обновить» | `GET /warriors/list/` | Сервер возвращает `200`. Компонент Warriors передаёт первые 20 записей из `results` в WarriorList через свойство `warriors`. |
| Отправка формы | `POST /warrior/create1` | WarriorForm отправляет имя до 120 символов и код расы. После ответа `201` компонент очищает имя и отправляет событие `created`. Родитель повторно запрашивает список. |

Коды рас — `s` для студента, `d` для разработчика и `t` для тимлида. Пока запрос выполняется, повторная отправка заблокирована. При ошибке создания введённое имя сохраняется. При сбое обновления предыдущие записи остаются на экране.

## Практика 4.3. Доступ к API гостиницы

Для [практики 4.3](https://rendex85.github.io/ITMO_ICT_WebDevelopment_Docs/lab4/practice3/) запусти [сервер ЛР3](../laboratory_work_3/README.md) на порту 8000. Сервер воинов на порту 8001 работает отдельно.

В `laboratory_work_3/config/settings.py` я подключил `django-cors-headers`. Обработчик CorsMiddleware стоит первым в списке. Для путей `/api/` и `/auth/` разрешены два источника клиента — `http://127.0.0.1:5173` и `http://localhost:5173`.

Проверить предварительный запрос можно из терминала.

```bash
curl -i -X OPTIONS http://127.0.0.1:8000/api/guests/ \
  -H 'Origin: http://127.0.0.1:5173' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: authorization,content-type'
```

При проверке в Chrome сервер ответил на OPTIONS со статусом `200` и вернул в заголовке `Access-Control-Allow-Origin` адрес клиента. Для постороннего источника заголовок отсутствует. Это проверяет тест `test_cors_preflight` в `hotel/tests.py`.

Из браузера я отправил запросы на регистрацию, вход, получение профиля, чтение списка гостей и выход. Для обычной учётной записи сервер вернул соответственно `201`, `200`, `200`, `403` и `204`. Права на работу с данными гостиницы по-прежнему проверяет Django REST Framework.
