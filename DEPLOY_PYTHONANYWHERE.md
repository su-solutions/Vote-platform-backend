# Dobush backend на бесплатном PythonAnywhere

Ветка: `deploy-for-pythonaywhere` (именно такое написание). Профиль Django:
`config.settings_pythonanywhere`. Проверено локально на Python 3.12.

Аккаунт: `voteplatform21`. Backend: `https://voteplatform21.pythonanywhere.com`.
Frontend: `https://dobush.kg` и `https://www.dobush.kg`. Значения ниже уже заполнены под этот аккаунт.

## Что будет работать

API, Django admin, вход администратора и студентов по email/паролю, управление
университетами/студентами/выборами/кандидатами, голосование, результаты,
контент сайта, загрузка файлов и небольшой импорт CSV/XLSX.

SQLite хранится в `db.sqlite3`, медиа — в `media/`. Redis, PostgreSQL, S3,
Docker, Gunicorn и отдельный Celery worker не нужны. Celery выполняет задачи
внутри запроса; большие импорты могут превысить лимиты времени и CPU.
Кэш хранится в отдельной таблице SQLite, поэтому консольные команды и web
процесс видят общую инвалидацию токенов и кэша. `DEBUG=False`, HTTPS,
secure cookies и явный список CORS включены. SMS не отправляются;
демо-код `123456` отключён. Используйте вход по email/паролю.

Это профиль для демонстрации и небольших проверок. Он не обеспечивает
PostgreSQL advisory locks и гарантии конкурентного голосования основного
production-профиля. Для массовых реальных выборов используйте основной
деплой с PostgreSQL и Redis. `/health/ready` проверяет SQLite и кэш;
проверки инфраструктуры PostgreSQL/Redis/HA в этом профиле не запускаются.

Актуальные ограничения бесплатного тарифа: 512 MiB диска, один web worker,
100 CPU seconds, ограниченный исходящий интернет. Web app имеет срок действия
один месяц: продлевайте его кнопкой во вкладке Web до истечения срока.
Новые бесплатные аккаунты не получают MySQL и ежедневные scheduled tasks.
Источники: [Free accounts](https://help.pythonanywhere.com/pages/FreeAccountsFeatures),
[базы данных](https://help.pythonanywhere.com/pages/KindsOfDatabases/).

## 1. Получить код и установить зависимости

В PythonAnywhere откройте **Consoles → Bash**. Для аккаунта в EU используйте
домен, показанный во вкладке Web (он может заканчиваться на `.eu.pythonanywhere.com`).

```bash
git clone --single-branch --branch deploy-for-pythonaywhere https://github.com/su-solutions/Vote-platform-backend.git
cd ~/Vote-platform-backend
python3.12 -m venv ~/.virtualenvs/dobush
source ~/.virtualenvs/dobush/bin/activate
python -m pip install --no-cache-dir -r requirements-pythonanywhere.txt
cp .env.pythonanywhere.example .env
chmod 600 .env
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Ветка уже опубликована в GitHub. Для закрытого репозитория
используйте HTTPS с токеном через запрос пароля Git либо загрузите архив ветки
через Files и распакуйте в `~/Vote-platform-backend`. Не помещайте токен в URL.
В папке должен находиться `manage.py`.

## 2. Заполнить `.env`

В **Files** откройте `/home/voteplatform21/Vote-platform-backend/.env`.
Указан аккаунт `voteplatform21`; убедитесь, что домен совпадает с адресом во вкладке Web.
Сгенерированный ключ скопируйте в `DJANGO_SECRET_KEY`.

```dotenv
DJANGO_SETTINGS_MODULE=config.settings_pythonanywhere
DJANGO_SECRET_KEY=ВСТАВЬТЕ_СГЕНЕРИРОВАННЫЙ_КЛЮЧ
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=voteplatform21.pythonanywhere.com
DJANGO_CORS_ALLOWED_ORIGINS=https://dobush.kg,https://www.dobush.kg
DJANGO_CSRF_TRUSTED_ORIGINS=https://voteplatform21.pythonanywhere.com,https://dobush.kg,https://www.dobush.kg
LOG_LEVEL=WARNING
LOG_FORMAT=plain
DEMO_ADMIN_PASSWORD=ЗАДАЙТЕ_СВОЙ_СЛОЖНЫЙ_ПАРОЛЬ
DEMO_STUDENT_PASSWORD=ЗАДАЙТЕ_ДРУГОЙ_СЛОЖНЫЙ_ПАРОЛЬ
```

Разрешены оба origin frontend: `https://dobush.kg` и `https://www.dobush.kg`. Если он изменится, обновите оба списка origin. Origin содержит протокол
и при необходимости порт, без пути и завершающего `/`. `ALLOWED_HOSTS` содержит
только hostname. Пароли должны проходить стандартные валидаторы Django:
не используйте простые числовые пароли. Не публикуйте `.env`.

## 3. База, кэш, статика и тестовые данные

В той же Bash-консоли:

```bash
cd ~/Vote-platform-backend
source ~/.virtualenvs/dobush/bin/activate
export DJANGO_SETTINGS_MODULE=config.settings_pythonanywhere
python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py seed_pythonanywhere_demo
python manage.py check
```

В каждой новой консоли заново выполните `source`, `cd` и `export` выше.
Django читает настройки раньше загрузки `.env`, поэтому для management-команд
нужен этот `export` либо явный `--settings=config.settings_pythonanywhere`.
Не запускайте `seed_demo_data`: это старый набор с другими учётными данными.

Новый набор содержит 2 университета, 6 студентов, 4 выборов (2 активных и
2 завершённых), 6 кандидатов, 4 демонстрационных бюллетеня завершённых выборов,
новости, FAQ и страницы сайта. Начальные активные выборы открыты на 30 дней.
Их кандидаты вымышленные; картинки контента из существующего `seed_content`
загружаются браузером с внешнего сервиса.

| Для чего | Email | Пароль |
| --- | --- | --- |
| API администратора и Django admin | `admin@demo.invalid` | `DEMO_ADMIN_PASSWORD` |
| Студент КГТУ | `student1@demo-kstu.invalid` | `DEMO_STUDENT_PASSWORD` |
| Ещё студенты КГТУ | `student2@demo-kstu.invalid`, `student3@demo-kstu.invalid` | тот же пароль студентов |
| Студенты АУЦА | `student1@demo-auca.invalid`, `student2@demo-auca.invalid`, `student3@demo-auca.invalid` | тот же пароль студентов |

Повторный запуск не добавляет дубликаты, не сбрасывает пароли и голоса.
Смена значений `DEMO_*_PASSWORD` в `.env` не меняет уже созданные аккаунты.
Пароль администратора можно сменить через `python manage.py changepassword admin@demo.invalid`,
пароль студента — через Django shell (вводится скрыто, с валидацией):

```bash
python manage.py shell -c "from apps.students.models import Student; from django.contrib.auth.hashers import make_password; from django.contrib.auth.password_validation import validate_password; from getpass import getpass; s = Student.objects.get(email=input('Student email: ')); p = getpass('New password: '); validate_password(p); s.password = make_password(p); s.save(update_fields=['password'])"
```
Чтобы снова открыть истёкшие демо-выборы ещё на 30 дней:

```bash
python manage.py seed_pythonanywhere_demo --refresh-election
```

Голоса сохраняются: повторно проголосовать тем же студентом нельзя. Для нового
голосования создайте новые выборы через интерфейс администратора.
Контент `seed_content` при повторном запуске обновляется: не запускайте эту
команду поверх вручную отредактированного демо-контента, если хотите его сохранить.

## 4. Настроить Web app

**Web → Add a new web app → Free domain → Manual configuration → Python 3.12**.
Версия должна совпадать с виртуальным окружением.

- **Source code** и **Working directory**: `/home/voteplatform21/Vote-platform-backend`
- **Virtualenv**: `/home/voteplatform21/.virtualenvs/dobush`

Откройте **WSGI configuration file** по ссылке во вкладке Web. Полностью замените
его содержимое следующим кодом (логин уже заполнен). Готовый файл для копирования:
[`deploy/pythonanywhere/voteplatform21_wsgi.py`](deploy/pythonanywhere/voteplatform21_wsgi.py).

```python
import sys

project_home = '/home/voteplatform21/Vote-platform-backend'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from pythonanywhere_wsgi import application
```

Файл `pythonanywhere_wsgi.py` из репозитория сам выбирает профиль и загружает
`.env` через настройки. В Web → **Static files** добавьте:

| URL | Directory |
| --- | --- |
| `/static/` | `/home/voteplatform21/Vote-platform-backend/staticfiles` |
| `/media/` | `/home/voteplatform21/Vote-platform-backend/media` |

При необходимости создайте `media`: `mkdir -p ~/Vote-platform-backend/media`.
Включите **Force HTTPS**, если переключатель доступен, затем нажмите **Reload**.
Не запускайте `runserver`, Gunicorn или Celery worker в консоли.
Официальные инструкции: [Django deployment](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/),
[static mappings](https://help.pythonanywhere.com/pages/StaticFiles/).

## 5. Проверка и подключение frontend

Откройте по HTTPS:

- `/health/ready` — ожидается HTTP 200, `status: ready`, database/cache: `ok`.
- `/api/v1/universities/` — демо-университеты.
- `/api/v1/news/` и `/api/v1/pages/privacy/` — тестовый контент.
- `/admin-django/` — вход через `admin@demo.invalid` и пароль из `.env`.
- `/static/admin/css/base.css` — CSS админки.

Для frontend задайте и затем пересоберите/перезапустите его:

```dotenv
NEXT_PUBLIC_API_URL=https://voteplatform21.pythonanywhere.com/api/v1
```

Его точный адрес должен быть в `DJANGO_CORS_ALLOWED_ORIGINS` backend.
После изменения `.env` нажмите Reload в PythonAnywhere. Войдите студентом,
выберите активные выборы своего университета, проголосуйте. Повторный голос
должен отклоняться. В завершённых выборах доступны демо-результаты.
`/api/health/` проверяет только живость процесса; для базы используйте `/health/ready`.

## Обновление и резервная копия

Перед обновлением сделайте копию SQLite через backup API (корректно и при
открытом web-процессе), сохраните также `.env` и `media/` вне публичных каталогов:

```bash
cd ~/Vote-platform-backend
source ~/.virtualenvs/dobush/bin/activate
export DJANGO_SETTINGS_MODULE=config.settings_pythonanywhere
mkdir -p backups
python - <<'PY'
import sqlite3
from datetime import datetime
with sqlite3.connect('db.sqlite3') as source:
    with sqlite3.connect('backups/db-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.sqlite3') as target:
        source.backup(target)
PY
git pull --ff-only origin deploy-for-pythonaywhere
python -m pip install --no-cache-dir -r requirements-pythonanywhere.txt
python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py check
```

Нажмите **Reload**. Не удаляйте `db.sqlite3` при обновлениях. Скачивайте резервные
копии и удаляйте старые с сервера, чтобы укладываться в 512 MiB.
Полный тестовый прогон лучше выполнять локально, расходуя меньше CPU аккаунта:

```bash
python manage.py test tests.contract.test_pythonanywhere --noinput
```

`python manage.py check --deploy` дополнительно выдаёт рекомендации HSTS
для поддоменов и preload; профиль задаёт HSTS на 1 час без регистрации в preload.
Команда `production_check` предназначена для основного PostgreSQL/Redis-деплоя,
поэтому в бесплатном профиле она намеренно не является критерием готовности.

## Если возникла ошибка

- **500 / Something went wrong**: откройте **Web → Error log**. Проверьте путь
  Virtualenv, WSGI, секретный ключ, миграции и `createcachetable`. Не включайте DEBUG публично.
- **DisallowedHost / 400**: впишите точный домен из Web в `DJANGO_ALLOWED_HOSTS`, затем Reload.
- **CORS**: исправьте origin frontend в `.env`, затем Reload и пересоберите frontend с API URL.
- **Нет CSS/фотографий**: проверьте mappings, `collectstatic` и наличие файлов в `media/`.
- **Нет активных выборов**: выполните `seed_pythonanywhere_demo --refresh-election`.
- **Импорт долго выполняется**: уменьшите CSV/XLSX; в free-профиле он выполняется в web worker.
- **Сайт истёк**: продлите срок web app во вкладке Web и нажмите Reload.
