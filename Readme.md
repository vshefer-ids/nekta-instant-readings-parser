# ⚡ Парсер мгновенных показаний НЕКТА

Сервис для сбора, обработки и сохранения мгновенных показаний с устройств из API облачной платформы **[НЕКТА](https://nekta.tech/)**.

![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![Docker](https://img.shields.io/badge/docker-ready-blue.svg)
[![Docker Hub](https://img.shields.io/badge/Docker_Hub-viktorshefer-blue?logo=docker)](https://hub.docker.com/r/viktorshefer/nekta-instant-readings-parser)
![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)

---

## 🚀 Архитектура и возможности

Сервис построен как отказоустойчивый ETL-конвейер, готовый к развертыванию в production-среде.

- **Гибкая конфигурация**: Поддержка различных сценариев (прямой доступ, работа через дилера) и устройств через переменные окружения.
- **Полнота данных**: Реализована логика первоначальной загрузки исторических данных и периодического фонового запроса для заполнения пропусков.
- **Производительность**: Взаимодействие с базой данных оптимизировано с помощью пакетных операций для эффективной обработки больших объемов данных.
- **Подготовка данных**: Встроенная нормализация и очистка данных, получаемых от API, для обеспечения целостности в БД.
- **Контейнеризация**: Приложение полностью готово к развертыванию с помощью Docker и Docker Compose.
- **Наблюдаемость (Observability)**: Конфигурируемое логирование в консоль (human-readable) и в JSON-файл (machine-readable).

---

## 🛠️ Быстрый старт (из Docker Hub)

Это самый простой и рекомендуемый способ запуска. Вам не нужно клонировать репозиторий с кодом.

1.  **Создайте папку для вашего проекта:**
    ```bash
    mkdir nekta-parser-project
    cd nekta-parser-project
    ```

2.  **Создайте файл `docker-compose.yml`:**
    Создайте в этой папке файл `docker-compose.yml` и скопируйте в него этот текст:
    ```yaml
    version: '3.8'
    services:
      nekta-instant-readings-parser:
        image: viktorshefer/nekta-instant-readings-parser:latest
        container_name: nekta_parser # Можете задать любое имя
        env_file:
          - .env
        volumes:
          - ./logs:/usr/src/app/logs
        restart: unless-stopped
    ```

3.  **Создайте и настройте `.env`:**
    Рядом с `docker-compose.yml` создайте файл `.env` и заполните его вашими параметрами (креды, ID прибора, настройки БД и т.д.). Вы можете взять [шаблон из репозитория](https://github.com/vshefer-ids/nekta-instant-readings-parser/blob/main/.env.example).

4.  **Запустите сервис:**
    Эта команда скачает готовый образ из Docker Hub и запустит контейнер.
    ```bash
    docker-compose up -d
    ```

5.  **Просмотр логов:**
    ```bash
    docker-compose logs -f
    ```

---

## 👨‍💻 Запуск для разработки (из исходного кода)

Если вы хотите вносить изменения в код:

1.  **Клонируйте репозиторий:**
    ```bash
    git clone [https://github.com/vshefer-ids/nekta-instant-readings-parser.git](https://github.com/vshefer-ids/nekta-instant-readings-parser.git)
    cd nekta-instant-readings-parser
    ```
2.  **Создайте и настройте `.env`:**
    ```bash
    cp .env.example .env
    # ...внести изменения
    ```
3.  **Соберите и запустите сервис:**
    Флаг `--build` заставит Docker Compose собрать образ из локальных файлов, а не скачивать с Docker Hub.
    ```bash
    docker-compose up --build -d
    ```

---

## ⚙️ Конфигурация (`.env`)

Ключевые параметры для настройки сервиса:

- `NEKTA_LOGIN`, `NEKTA_PASSWORD`: Учетные данные для API.
- `NEKTA_USE_SUBCOMPANY_AUTH`: `True` или `False`, включает режим работы через субкомпанию.
- `SUBCOMPANY_ID`: ID субкомпании (используется, если флаг выше `True`).
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`: Параметры подключения к PostgreSQL.
- `DEVICE_ID`: ID целевого устройства в системе НЕКТА.
- `INITIAL_FETCH_DAYS`: Глубина (в днях) первоначальной загрузки данных.
- `CATCH_UP_INTERVAL_HOURS`: Частота (в часах) фонового "добора" данных.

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
3.  **Откройте в браузере:** `http://127.0.0.1:8000`

---

## 📂 Структура проекта

.
├── .dockerignore           # Исключения для сборки Docker-образа
├── .env.example            # Шаблон файла с переменными окружения
├── .gitignore              # Исключения для Git
├── Dockerfile              # Инструкция по сборке Docker-образа
├── docker-compose.yml      # Файл для запуска контейнера
├── requirements.txt        # "Боевые" зависимости Python
├── requirements-dev.txt    # Зависимости для разработки
├── mkdocs.yml              # Конфигурация сайта документации
├── main.py                 # 🧠 Точка входа и главный цикл
├── config.py               # ⚙️ Загрузка и валидация конфигурации
├── logger.py               # 📋 Настройка логирования
├── auth_client.py          # 🔐 Авторизация и запросы к API
├── metrics_extractor.py    # 📡 Извлечение и очистка данных
├── db_writer.py            # 💾 Пакетная запись в сырую таблицу
├── data_processor.py       # 🛠️ Обработка и запись в чистовую таблицу
└── docs/                   # 📚 Исходные файлы для документации


---

## 📄 Лицензия

Проект распространяется под лицензией Apache 2.0. Полный текст лицензии можно найти в файле `LICENSE`.