# --- ЭТАП 1: Сборка зависимостей ("Builder") ---
# Используем полный образ Python для установки зависимостей,
# так как он содержит все необходимые инструменты для компиляции.
FROM python:3.11-slim as builder

# Устанавливаем рабочую директорию
WORKDIR /usr/src/app

# Устанавливаем системные зависимости, необходимые для psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

# Создаем виртуальное окружение внутри образа
RUN python -m venv /opt/venv

# Активируем venv для последующих команд
ENV PATH="/opt/venv/bin:$PATH"

# Копируем только файл с зависимостями
COPY requirements.txt .

# Устанавливаем зависимости в venv
# --no-cache-dir уменьшает размер слоя
RUN pip install --no-cache-dir -r requirements.txt


# --- ЭТАП 2: Финальный образ ("Final") ---
# Используем тот же базовый образ, но он будет "чистым", без build-essential
FROM python:3.11-slim

# >>>>> ГЛАВНОЕ ИЗМЕНЕНИЕ <<<<<
# Устанавливаем ТОЛЬКО необходимую для работы psycopg2 системную библиотеку
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*

# Устанавливаем рабочую директорию
WORKDIR /usr/src/app

# Копируем ТОЛЬКО виртуальное окружение с уже установленными
# зависимостями из образа "builder".
COPY --from=builder /opt/venv /opt/venv

# Копируем исходный код нашего приложения
COPY . .

# Активируем venv для запуска приложения
ENV PATH="/opt/venv/bin:$PATH"

# Указываем команду для запуска сервиса
CMD ["python", "main.py"]