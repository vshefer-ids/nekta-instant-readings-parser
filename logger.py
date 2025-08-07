"""
logger.py

Модуль для настройки и предоставления логгера для всего приложения.

Основная функция `setup_logging` конфигурирует два обработчика:
1. RichHandler: для красивого, читаемого вывода в консоль.
2. RotatingFileHandler: для записи структурированных JSON-логов в файл с ротацией.
"""

import logging
import logging.handlers
import os
import sys
import json
from datetime import datetime
from rich.logging import RichHandler

# Аннотация типа для объекта настроек для улучшения читаемости.
# Это не приведет к циклической зависимости, т.к. это только для type hinting.
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from config import Settings

# --- Кастомный JSON-форматтер ---
class JsonFormatter(logging.Formatter):
    """
    Форматирует лог-запись в единую JSON-строку.
    Добавляет ключевые поля для удобной фильтрации в системах сбора логов.
    """
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "source": {
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno,
            },
            "process_id": record.process,
            "thread_id": record.thread,
        }
        # Добавляем информацию об исключении, если оно есть
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        # Добавляем кастомные данные, переданные через extra={...}
        if hasattr(record, "extra") and isinstance(record.extra, dict):
            log_entry["extra"] = record.extra
            
        return json.dumps(log_entry, ensure_ascii=False)

# --- Основная функция настройки ---
def setup_logging(config: 'Settings') -> None:
    """
    Настраивает корневой логгер приложения.

    :param config: Объект с настройками (из config.py).
    """
    log_level = getattr(logging, config.LOG_LEVEL, logging.INFO)
    
    # Получаем главный логгер нашего приложения
    app_logger = logging.getLogger("nekta_parser")
    
    # Важно: очищаем существующие обработчики, чтобы избежать дублирования логов
    if app_logger.hasHandlers():
        app_logger.handlers.clear()

    app_logger.setLevel(log_level)
    app_logger.propagate = False # Не передавать сообщения логгеру верхнего уровня

    # 1. Обработчик для красивого вывода в консоль (Rich)
    rich_handler = RichHandler(
        level=log_level,
        markup=True,
        rich_tracebacks=True,
        tracebacks_show_locals=True, # Показывает локальные переменные в трейсбеках
        show_path=False
    )
    # Форматтер для Rich не нужен, он использует свои красивые стили.
    app_logger.addHandler(rich_handler)

    # 2. Обработчик для записи в JSON-файл с ротацией
    if config.LOG_FILE_PATH:
        try:
            # Создаем директорию для логов, если её нет
            log_dir = os.path.dirname(config.LOG_FILE_PATH)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)
            
            file_handler = logging.handlers.RotatingFileHandler(
                filename=config.LOG_FILE_PATH,
                maxBytes=config.LOG_MAX_BYTES,
                backupCount=config.LOG_BACKUP_COUNT,
                encoding="utf-8"
            )
            file_handler.setLevel(log_level)
            file_handler.setFormatter(JsonFormatter())
            app_logger.addHandler(file_handler)
            
        except Exception as e:
            # На этом этапе логгер еще не полностью настроен,
            # поэтому выводим критическую ошибку прямо в stderr.
            print(f"КРИТИЧЕСКАЯ ОШИБКА: Не удалось настроить файловый логгер в '{config.LOG_FILE_PATH}': {e}", file=sys.stderr)

# --- Экземпляр логгера ---
# Другие модули будут импортировать этот объект, чтобы писать логи.
# Он будет "пустым", пока не вызовется `setup_logging()`.
logger = logging.getLogger("nekta_parser")