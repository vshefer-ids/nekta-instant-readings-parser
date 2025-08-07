"""
data_processor.py

Модуль для финальной обработки и обогащения данных.

Считывает новые данные из "сырой" таблицы, применяет к ним
коэффициенты трансформации, рассчитывает производные метрики (например,
загрузку трансформатора) и помещает результат в "чистую" таблицу
для дальнейшего использования и анализа.
"""

import psycopg2
from psycopg2 import sql
from psycopg2.extras import DictCursor, execute_values
from config import settings
from logger import logger

def process_raw_data() -> None:
    """
    Выполняет ETL-процесс: извлечение, преобразование и загрузку данных
    из сырой таблицы в обработанную.
    """
    conn = None
    try:
        conn = psycopg2.connect(
            host=settings.DB_HOST, port=settings.DB_PORT,
            dbname=settings.DB_NAME, user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        # DictCursor позволяет обращаться к полям по имени, а не по индексу.
        with conn.cursor(cursor_factory=DictCursor) as cur:

            # --- ШАГ 1: Эффективно найти новые данные для обработки ---
            # Выбираем хеши из сырой таблицы, которых еще нет в чистовой.
            # Это намного эффективнее, чем проверять каждую строку в цикле.
            find_new_hashes_query = sql.SQL("""
                SELECT t1.metrics_hash FROM {raw_table} t1
                LEFT JOIN {processed_table} t2 ON t1.metrics_hash = t2.metrics_hash
                WHERE t2.metrics_hash IS NULL
            """).format(
                raw_table=sql.Identifier(settings.TABLE_NAME),
                processed_table=sql.Identifier(settings.PROCESSED_TABLE_NAME)
            )
            cur.execute(find_new_hashes_query)
            
            new_hashes = [row['metrics_hash'] for row in cur.fetchall()]
            if not new_hashes:
                logger.info("Новых данных для обработки нет.")
                return
            
            logger.info(f"Найдено {len(new_hashes)} новых записей для обработки.")

            # --- ШАГ 2: Извлечь полные данные по найденным хешам ---
            fetch_data_query = sql.SQL("SELECT * FROM {table} WHERE metrics_hash IN %s").format(
                table=sql.Identifier(settings.TABLE_NAME)
            )
            # Используем tuple() для корректной передачи списка в запрос
            cur.execute(fetch_data_query, (tuple(new_hashes),))
            rows_to_process = cur.fetchall()

            # --- ШАГ 3: Преобразовать данные (трансформация) ---
            processed_batch = []
            for raw_row in rows_to_process:
                # Создаем копию словаря, чтобы не изменять исходные данные.
                p = dict(raw_row)

                # Применяем коэффициенты трансформации.
                cr = settings.TRANSFORM_RATIO_CURRENT
                vr = settings.TRANSFORM_RATIO_VOLTAGE
                pr = cr * vr  # Коэффициент для мощности.

                # Трансформируем токи, напряжения, мощности, ОБРАБАТЫВАЯ None.
                # Конструкция (p.get(key) or 0) безопасно вернет 0, если значение None.
                for i in ["1", "2", "3"]:
                    if f'current{i}' in p: p[f'current{i}'] = round((p.get(f'current{i}') or 0) * cr, 3)
                    if f'voltage{i}' in p: p[f'voltage{i}'] = round((p.get(f'voltage{i}') or 0) * vr, 3)
                
                for i in ["0", "1", "2", "3"]:
                    if f'power{i}' in p: p[f'power{i}'] = round((p.get(f'power{i}') or 0) * pr, 3)
                    if f'power_reactive{i}' in p: p[f'power_reactive{i}'] = round((p.get(f'power_reactive{i}') or 0) * pr, 3)
                    if f'power_full{i}' in p: p[f'power_full{i}'] = round((p.get(f'power_full{i}') or 0) * pr, 3)

                # Рассчитываем загрузку трансформатора.
                kva = settings.TRANSFORMER_NOMINAL_KVA
                p['transformer_load'] = round(((p.get('power_full0') or 0) / kva) * 100, 3) if kva > 0 else 0
                
                processed_batch.append(p)

            # --- ШАГ 4: Загрузить обработанные данные в чистовую таблицу ---
            if not processed_batch:
                return

            # Динамически получаем имена колонок, которые есть в чистовой таблице.
            # Это защитит от ошибок, если в сырой таблице есть лишние поля.
            cur.execute(f"SELECT column_name FROM information_schema.columns WHERE table_name = '{settings.PROCESSED_TABLE_NAME}'")
            target_columns = {row['column_name'] for row in cur.fetchall()}
            
            # Фильтруем ключи в наших данных, оставляя только те, что есть в целевой таблице.
            columns_to_insert = [col for col in processed_batch[0].keys() if col in target_columns]
            
            values = [tuple(row.get(col) for col in columns_to_insert) for row in processed_batch]

            insert_query = sql.SQL("INSERT INTO {table} ({fields}) VALUES %s").format(
                table=sql.Identifier(settings.PROCESSED_TABLE_NAME),
                fields=sql.SQL(', ').join(map(sql.Identifier, columns_to_insert))
            )

            execute_values(cur, insert_query, values)
            conn.commit()
            logger.info(f"✅ Успешно обработано и вставлено {cur.rowcount} записей.")

    except psycopg2.Error as e:
        if conn: conn.rollback()
        logger.exception(f"❌ Ошибка базы данных при обработке данных: {e.pgcode} {e.pgerror}")
    except Exception as e:
        if conn: conn.rollback()
        logger.exception(f"❌ Неожиданная ошибка при обработке данных: {e}")
    finally:
        if conn: conn.close()
