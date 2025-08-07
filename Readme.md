Markdown

# ⚡ Парсер мгновенных показаний НЕКТА

Надежный и эффективный сервис для автоматического сбора, обработки и сохранения мгновенных показаний с устройств из API облачной платформы **[НЕКТА](https://nekta.tech/)**.

![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![Docker](https://img.shields.io/badge/docker-ready-blue.svg)
![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)

---

## 🚀 Ключевые возможности

Этот сервис был разработан с упором на надежность и простоту развертывания.

- **Два режима авторизации**: Поддержка как прямого доступа к аккаунту, так и работы через дилерский аккаунт с переходом в субкомпанию.
- **Отказоустойчивость**: Автоматическая первоначальная загрузка исторических данных при первом запуске и периодический "добор" пропущенных значений для обеспечения полноты данных.
- **Эффективная работа с БД**: Использование пакетных операций (`psycopg2.extras.execute_values`) для минимизации количества запросов и высокой производительности при обработке тысяч записей.
- **Очистка данных**: Автоматическая очистка "грязных" данных (нечисловые значения в числовых полях, например `"-"`), получаемых от API.
- **"Изи деплой"**: Полностью готов к сборке и запуску в Docker-контейнере одной командой.
- **Подробное логирование**: Красивые, читаемые логи в консоли (`rich`) и структурированные JSON-логи в файле для удобного анализа и интеграции с системами сбора логов.
- **Автоматическая документация**: Полная документация по коду генерируется с помощью `MkDocs` на основе докстрингов.

---

## 🛠️ Быстрый старт (Docker)

Это рекомендуемый способ запуска в продакшене.

1.  **Клонируйте репозиторий:**
    ```bash
    git clone [https://github.com/vshefer-ids/nekta-instant-readings-parser.git](https://github.com/vshefer-ids/nekta-instant-readings-parser.git)
    cd nekta-instant-readings-parser
    ```

2.  **Создайте и настройте `.env`:**
    Скопируйте шаблон и заполните его вашими данными (учетные данные, ID прибора, параметры БД и т.д.).
    ```bash
    cp .env.example .env
    # Откройте .env в текстовом редакторе и внесите изменения
    ```

3.  **Запустите с помощью Docker Compose:**
    Эта команда соберет образ и запустит контейнер в фоновом режиме.
    ```bash
    docker-compose up --build -d
    ```

4.  **Просмотр логов:**
    Чтобы увидеть, что происходит внутри контейнера в реальном времени:
    ```bash
    docker-compose logs -f
    ```

5.  **Остановка:**
    ```bash
    docker-compose down
    ```

---

## ⚙️ Конфигурация (`.env`)

Все параметры задаются в файле `.env`. Основные из них:

- `NEKTA_LOGIN`, `NEKTA_PASSWORD`: Учетные данные для API.
- `NEKTA_USE_SUBCOMPANY_AUTH`: `True` или `False`, включает режим работы через субкомпанию.
- `SUBCOMPANY_ID`: ID субкомпании (используется, если флаг выше `True`).
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`: Параметры подключения к PostgreSQL.
- `DEVICE_ID`: ID целевого устройства в системе НЕКТА.
- `INITIAL_FETCH_DAYS`: Глубина (в днях) первоначальной загрузки данных, если база пуста.
- `CATCH_UP_INTERVAL_HOURS`: Как часто (в часах) выполнять "добор" пропущенных данных за последние несколько дней.

---

## 📚 Документация

Проект содержит автоматически генерируемую HTML-документацию. Для локального просмотра:

1.  **Установите зависимости для разработки:**
    ```bash
    pip install -r requirements-dev.txt
    ```
2.  **Запустите сервер документации:**
    ```bash
    mkdocs serve
    ```
3.  **Откройте в браузере:** `http://12общей информации о сайте ---
site_name: Nekta Parser
site_description: Документация к сервису сбора данных с API Некта
site_author: Viktor Shefer

# --- Тема оформления ---
theme:
  name: material
  language: ru
  palette:
    # Настройка переключателя светлой и темной темы
    - scheme: default
      toggle:
        icon: material/brightness-7
        name: Переключиться на темную тему
    - scheme: slate
      toggle:
        icon: material/brightness-4
        name: Переключиться на светлую тему
  features:
    - navigation.tabs
    - navigation.sections
    - toc.integrate
    - content.tabs.link
    - content.code.copy

# --- Расширения для Markdown ---
markdown_extensions:
  - pymdownx.highlight:
      anchor_linenums: true
  - pymdownx.superfences
  - admonition

# --- Плагины ---
plugins:
  - search
  - mkdocstrings:
      handlers:
        python:
          options:
            show_source: true

# --- Структура навигации сайта ---
nav:
  - 'Обзор': 'index.md'
  - 'Справка по коду':
    - 'Главный модуль': 'reference/main.md'
    - 'Конфигурация': 'reference/config.md'
    - 'Логирование': 'reference/logger.md'
    - 'Клиент API': 'reference/auth_client.md'
    - 'Извлечение данных': 'reference/metrics_extractor.md'
    - 'Запись в БД': 'reference/db_writer.md'
    - 'Обработка данных': 'reference/data_processor.md'
📄 Лицензия
Проект распространяется под лицензией Apache 2.0. Полный текст лицензии можно найти в файле LICENSE.