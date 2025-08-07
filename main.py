"""
main.py

Основной исполняемый файл для запуска сервиса сбора данных.

Этот модуль инициализирует конфигурацию и логирование, после чего
запускает бесконечный цикл, выполняющий следующие задачи:
- При первом запуске: загружает исторические данные за заданный период.
- Регулярно: запрашивает свежие данные.
- Периодически: "добирает" данные за последние несколько дней для
  заполнения возможных пропусков.
"""

import sys
import time
from datetime import datetime, timedelta

from config import settings
from logger import setup_logging, logger
from auth_client import get_token, enter_subcompany
from metrics_extractor import fetch_recent_metrics, fetch_historical_metrics
from db_writer import insert_metrics, has_any_data
from data_processor import process_raw_data

def run_data_pipeline(metrics: list) -> None:
    """
    Выполняет полный конвейер обработки для полученного списка метрик:
    сохранение в сырую таблицу и последующая обработка.

    :param metrics: Список словарей с метриками.
    """
    if not metrics:
        logger.info("Новых метрик для обработки нет.")
        return

    logger.info(f"Получено {len(metrics)} записей. Запуск конвейера...")
    # 💾 ШАГ 3: Запись в сырую таблицу
    insert_metrics(metrics)
    # ⚙️ ШАГ 4: Обработка данных
    process_raw_data()


def main() -> None:
    """
    Главная функция, запускающая основной рабочий цикл приложения.
    """
    # 1. Проверка и инициализация
    if not settings:
        print("КРИТИЧЕСКАЯ ОШИБКА: Ошибка конфигурации, запуск невозможен.", file=sys.stderr)
        sys.exit(1)

    setup_logging(settings)

    # 2. Первоначальная загрузка данных (если необходимо)
    logger.info("Проверка необходимости первоначальной загрузки данных...")
    try:
        if not has_any_data(settings.PROCESSED_TABLE_NAME):
            logger.warning(f"Таблица '{settings.PROCESSED_TABLE_NAME}' пуста. Запускаем первоначальную загрузку за {settings.INITIAL_FETCH_DAYS} дней.")
            token = get_token()
            if token and (not settings.NEKTA_USE_SUBCOMPANY_AUTH or enter_subcompany(token, settings.SUBCOMPANY_ID)):
                historical_metrics = fetch_historical_metrics(token, settings.INITIAL_FETCH_DAYS)
                run_data_pipeline(historical_metrics)
                logger.info("✅ Первоначальная загрузка данных завершена.")
        else:
            logger.info("В базе уже есть данные, первоначальная загрузка не требуется.")
    except Exception as e:
        logger.exception(f"❌ Ошибка во время первоначальной загрузки: {e}")

    # 3. Основной цикл
    logger.info("="*50)
    logger.info(f"🚀 СЕРВИС ЗАПУЩЕН В ШТАТНОМ РЕЖИМЕ | Устройство ID: {settings.DEVICE_ID}")
    logger.info(f"Интервал опроса: {settings.POLL_INTERVAL_SECONDS} сек. | Интервал 'добора': {settings.CATCH_UP_INTERVAL_HOURS} ч.")
    logger.info("="*50)

    last_catch_up_time = datetime.now()

    while True:
        try:
            # 🔐 Авторизация (выполняется в каждой итерации для актуальности токена)
            token = get_token()
            if not token:
                raise ValueError("Не удалось получить токен авторизации.")

            if settings.NEKTA_USE_SUBCOMPANY_AUTH:
                if not enter_subcompany(token, settings.SUBCOMPANY_ID):
                    raise ValueError(f"Не удалось войти в субкомпанию ID {settings.SUBCOMPANY_ID}.")

            # 1. ОБЫЧНЫЙ ОПРОС (каждые N секунд)
            recent_metrics = fetch_recent_metrics(token)
            run_data_pipeline(recent_metrics)

            # 2. ПРОВЕРКА "ДОБОРА" (раз в N часов)
            hours_since_catch_up = (datetime.now() - last_catch_up_time).total_seconds() / 3600
            if hours_since_catch_up >= settings.CATCH_UP_INTERVAL_HOURS:
                logger.info("="*40)
                logger.info("⏳ Пришло время для 'добора' пропущенных данных!")
                # "Добираем" за последние 2 дня, чтобы гарантированно закрыть пропуски
                catch_up_metrics = fetch_historical_metrics(token, days_ago=2)
                run_data_pipeline(catch_up_metrics)
                last_catch_up_time = datetime.now()
                logger.info("✅ 'Добор' данных завершен.")
                logger.info("="*40)

        except Exception as e:
            logger.exception(f"❌ Произошла ошибка в цикле опроса: {e}")

        finally:
            logger.info(f"Пауза {settings.POLL_INTERVAL_SECONDS} сек...\n")
            time.sleep(settings.POLL_INTERVAL_SECONDS)

if __name__ == "__main__":
    main()