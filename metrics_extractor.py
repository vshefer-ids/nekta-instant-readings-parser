"""
metrics_extractor.py

Модуль для извлечения и подготовки метрик с устройств НЕКТА.
Умеет запрашивать как свежие данные, так и данные за исторический период.
"""
import hashlib
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any

import requests
from config import settings
from auth_client import post_json
from logger import logger

# --- Внутренние "функции-помощники" ---

def _build_payload(start_date: datetime, stop_date: datetime) -> Dict[str, Any]:
    """
    Формирует тело запроса для API /device/messages для ЗАДАННОГО периода.

    :param start_date: Начальная дата и время для выборки.
    :param stop_date: Конечная дата и время для выборки.
    :return: Словарь с параметрами для POST-запроса.
    """
    payload = {
        "paginate": False,
        "tab": "instant_readings",
        "device_id": settings.DEVICE_ID,
        "startDate": int(start_date.timestamp()),
        "stopDate": int(stop_date.timestamp()),
        "msgType": 6,  # Мгновенные показания
        "msgGroup": 0, # Без группировки
        "is_energy": False,
        # Получаем "сырые" значения, чтобы применять КТ на нашей стороне.
        "with_transformation_ratio": False,
        "with_loss_factor": False
    }
    logger.debug("Сформирован payload для запроса метрик", extra={"payload": payload})
    return payload


def _normalize_metric(message: Dict[str, Any]) -> Dict[str, Any] | None:
    """
    Приводит одно сообщение от API к нормализованному виду и ОЧИЩАЕТ ДАННЫЕ.

    - Заменяет нечисловые значения в числовых полях на None.
    - Добавляет 'device_id'.
    - Преобразует timestamp в 'reading_time' (datetime-объект).
    - Генерирует 'metrics_hash' для проверки уникальности.
    - Отбраковывает записи без временной метки.
    """
    # Список всех полей, которые ДОЛЖНЫ быть числами.
    numeric_fields = {
        "cos0", "cos1", "cos2", "cos3", "freq", "coriu1", "coriu2",
        "coriu3", "coruu1", "coruu2", "coruu3", "coruu4", "power0",
        "power1", "power2", "power3", "current1", "current2", "current3",
        "voltage1", "voltage2", "voltage3", "power_full0", "power_full1",
        "power_full2", "power_full3", "power_reactive0", "power_reactive1",
        "power_reactive2", "power_reactive3"
    }

    # Создаем очищенную копию сообщения
    cleaned_message = {}
    for key, value in message.items():
        if key in numeric_fields:
            # Если поле должно быть числовым, но в нем текст (например, "-"),
            # заменяем его на None.
            if not isinstance(value, (int, float)):
                cleaned_message[key] = None
                logger.debug(f"Поле '{key}' очищено от нечислового значения '{value}'.")
            else:
                cleaned_message[key] = value
        else:
            cleaned_message[key] = value
            
    # Преобразуем timestamp в datetime. Это критически важное поле.
    timestamp = cleaned_message.get("datetime")
    if not isinstance(timestamp, (int, float)):
        logger.warning("Пропуск сообщения: отсутствует 'datetime'.", extra={"message": cleaned_message})
        return None
    
    reading_time = datetime.fromtimestamp(timestamp, tz=settings.TIMEZONE)

    normalized = {
        **cleaned_message,
        "device_id": settings.DEVICE_ID,
        "reading_time": reading_time
    }

    hasher = hashlib.sha256()
    hash_input = json.dumps(normalized, sort_keys=True, default=str).encode("utf-8")
    hasher.update(hash_input)
    normalized["metrics_hash"] = hasher.hexdigest()
    
    return normalized


def _fetch_data_for_period(token: str, start_date: datetime, stop_date: datetime) -> List[Dict[str, Any]]:
    """
    Общая внутренняя функция для получения и нормализации данных за любой период.
    """
    api_url = f"{settings.NEKTA_API_URL}/device/messages"
    payload = _build_payload(start_date, stop_date)

    try:
        response = post_json(api_url, payload, token)
        messages = response.json().get("data", {}).get("messages", {}).get("data", [])
        
        if not messages:
            return [] # Это штатная ситуация, если данных нет
        
        iso_start = start_date.isoformat()
        iso_stop = stop_date.isoformat()
        logger.info(f"За период с {iso_start} по {iso_stop} получено {len(messages)} сообщений от API.")
        
        # Нормализуем каждое сообщение, отбраковывая некорректные
        prepared_metrics = [m for m in (_normalize_metric(msg) for msg in messages) if m]
        return prepared_metrics

    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP ошибка при запросе метрик: {e.response.status_code}", extra={"response_body": e.response.text})
        return []
    except Exception as e:
        logger.exception(f"Неожиданная ошибка при извлечении метрик: {e}")
        return []


# --- Новые публичные функции, вызываемые из main.py ---

def fetch_recent_metrics(token: str) -> List[Dict[str, Any]]:
    """
    Запрашивает свежие данные (за последние 15 минут) для штатного опроса.
    """
    now = datetime.now(tz=settings.TIMEZONE)
    start_date = now - timedelta(minutes=15)
    logger.info("Выполняется штатный запрос свежих данных...")
    return _fetch_data_for_period(token, start_date, now)


def fetch_historical_metrics(token: str, days_ago: int) -> List[Dict[str, Any]]:
    """
    Запрашивает данные за последние N дней для "добора" пропущенных или
    первоначальной загрузки.

    :param token: Токен авторизации.
    :param days_ago: Глубина запроса в днях.
    :return: Список подготовленных метрик.
    """
    now = datetime.now(tz=settings.TIMEZONE)
    start_date = now - timedelta(days=days_ago)
    logger.info(f"Выполняется 'добор' данных за последние {days_ago} дней...")
    return _fetch_data_for_period(token, start_date, now)
