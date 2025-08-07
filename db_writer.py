"""
db_writer.py

Модуль для высокоэффективной пакетной записи метрик в PostgreSQL.

Содержит функции для пакетной вставки данных и проверки наличия
записей в таблицах.
"""

from typing import List, Dict, Any
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values # Модуль для пакетных операций
from config import settings
from logger import logger


def insert_metrics(metrics: List[Dict[str, Any]]) -> None:
    """
    Эффективно вставляет список метрик в сырую таблицу БД.

    Алгоритм работы:
    1. Извлекает хеши из всех полученных метрик.
    2. Выполняет ОДИН SELECT-запрос, чтобы найти все уже существующие хеши.
    3. В памяти отфильтровывает метрики, которые уже есть в БД.
    4. Выполняет ОДИН INSERT-запрос для пакетной вставки всех новых метрик.

    :param metrics: Список словарей с метриками от metrics_extractor.
    """
    if not metrics:
        logger.info("Список метрик для записи пуст. Вставка не требуется.")
        return

    hashes = [m.get("metrics_hash") for m in metrics]
    if not all(hashes):
        logger.error("Одна или несколько метрик поступили без хеша. Вставка отменена.")
        return

    conn = None
    try:
        conn = psycopg2.connect(
            host=settings.DB_HOST, port=settings.DB_PORT,
            dbname=settings.DB_NAME, user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        with conn.cursor() as cur:
            # --- ШАГ 1: Найти дубликаты одним запросом ---
            select_query = sql.SQL("SELECT metrics_hash FROM {table} WHERE metrics_hash IN %s").format(
                table=sql.Identifier(settings.TABLE_NAME)
            )
            execute_values(cur, select_query, (hashes,))
            existing_hashes = {row[0] for row in cur.fetchall()}
            
            # --- ШАГ 2: Отфильтровать новые метрики в памяти ---
            metrics_to_insert = [m for m in metrics if m["metrics_hash"] not in existing_hashes]

            if not metrics_to_insert:
                logger.info(f"Найдено {len(existing_hashes)} существующих записей. Новых данных для вставки нет.")
                return
            
            logger.info(f"Найдено {len(existing_hashes)} дубликатов. Подготовлено к вставке {len(metrics_to_insert)} новых записей.")

            # --- ШАГ 3: Вставить все новые метрики одной командой ---
            columns = metrics_to_insert[0].keys()
            values = [tuple(metric.get(col) for col in columns) for metric in metrics_to_insert]
            
            insert_query = sql.SQL("INSERT INTO {table} ({fields}) VALUES %s").format(
                table=sql.Identifier(settings.TABLE_NAME),
                fields=sql.SQL(', ').join(map(sql.Identifier, columns))
            )

            execute_values(cur, insert_query, values)
            conn.commit()
            logger.info(f"✅ Успешно вставлено {cur.rowcount} новых записей в таблицу '{settings.TABLE_NAME}'.")

    except psycopg2.Error as e:
        if conn: conn.rollback()
        logger.exception(f"❌ Ошибка базы данных при вставке данных: {e.pgcode} {e.pgerror}")
    except Exception as e:
        if conn: conn.rollback()
        logger.exception(f"❌ Неожиданная ошибка при записи в базу данных: {e}")
    finally:
        if conn: conn.close()


def has_any_data(table_name: str) -> bool:
    """
    Проверяет, есть ли в указанной таблице хотя бы одна запись.

    Используется для определения необходимости первоначальной загрузки данных.

    :param table_name: Имя таблицы для проверки.
    :return: True, если в таблице есть данные, иначе False.
    """
    conn = None
    try:
        conn = psycopg2.connect(
            host=settings.DB_HOST, port=settings.DB_PORT,
            dbname=settings.DB_NAME, user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        with conn.cursor() as cur:
            query = sql.SQL("SELECT 1 FROM {table} LIMIT 1").format(table=sql.Identifier(table_name))
            cur.execute(query)
            return cur.fetchone() is not None
    except psycopg2.Error as e:
        # Если таблицы не существует (UndefinedTable), это не ошибка, а штатная ситуация.
        if e.pgcode == '42P01':
             logger.warning(f"Проверка таблицы '{table_name}': таблица не найдена. Считаем, что данных нет.")
             return False
        logger.exception(f"Ошибка БД при проверке таблицы '{table_name}': {e.pgcode} {e.pgerror}")
        return False # В случае любой другой ошибки считаем, что данных нет
    except Exception as e:
        logger.exception(f"Неожиданная ошибка при проверке таблицы '{table_name}': {e}")
        return False
    finally:
        if conn: conn.close()