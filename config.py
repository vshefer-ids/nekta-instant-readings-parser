"""
config.py

Модуль для управления конфигурацией проекта.

Загружает переменные из .env файла и предоставляет доступ к ним
через единый объект `settings`. Выполняет проверку типов и
устанавливает значения по умолчанию для необязательных параметров.
"""

import os
import sys
from dotenv import load_dotenv
from zoneinfo import ZoneInfo

# Загружаем переменные из .env файла в окружение.
# Это нужно сделать до первого обращения к os.getenv().
load_dotenv()

class Settings:
    """
    Класс для хранения и валидации всех конфигурационных параметров.

    Атрибуты читаются из переменных окружения при создании объекта.
    В случае ошибки валидации (например, неверный тип данных или
    отсутствие обязательного параметра) будет вызвано исключение.
    """
    def __init__(self):
        # --- Авторизация и API НЕКТА ---
        self.NEKTA_AUTH_URL: str = self._get_env("NEKTA_AUTH_URL")
        self.NEKTA_API_URL: str = self._get_env("NEKTA_API_URL")
        self.NEKTA_LOGIN: str = self._get_env("NEKTA_LOGIN")
        self.NEKTA_PASSWORD: str = self._get_env("NEKTA_PASSWORD")

        # --- Логика авторизации субабонента ---
        # Сначала читаем флаг-переключатель.
        self.NEKTA_USE_SUBCOMPANY_AUTH: bool = self._get_env_bool("NEKTA_USE_SUBCOMPANY_AUTH", default=False)
        
        # ID субкомпании читаем только если флаг установлен в True.
        self.SUBCOMPANY_ID: int | None = None
        if self.NEKTA_USE_SUBCOMPANY_AUTH:
            self.SUBCOMPANY_ID = self._get_env_int("SUBCOMPANY_ID")
            if not self.SUBCOMPANY_ID:
                raise ValueError("NEKTA_USE_SUBCOMPANY_AUTH=True, но SUBCOMPANY_ID не указан или некорректен.")

        # --- Конфигурация PostgreSQL ---
        self.DB_HOST: str = self._get_env("DB_HOST", default="localhost")
        self.DB_PORT: int = self._get_env_int("DB_PORT", default=5432)
        self.DB_NAME: str = self._get_env("DB_NAME")
        self.DB_USER: str = self._get_env("DB_USER")
        self.DB_PASSWORD: str = self._get_env("DB_PASSWORD")

        # --- Названия таблиц ---
        self.TABLE_NAME: str = self._get_env("TABLE_NAME")
        self.PROCESSED_TABLE_NAME: str = self._get_env("PROCESSED_TABLE_NAME")

        # --- Параметры устройства и опроса ---
        self.DEVICE_ID: int = self._get_env_int("DEVICE_ID")
        self.POLL_INTERVAL_SECONDS: int = self._get_env_int("POLL_INTERVAL_SECONDS", default=300)

        # --- Параметры "добора" данных (НОВЫЕ) ---
        self.INITIAL_FETCH_DAYS: int = self._get_env_int("INITIAL_FETCH_DAYS", default=7)
        self.CATCH_UP_INTERVAL_HOURS: int = self._get_env_int("CATCH_UP_INTERVAL_HOURS", default=24)

        # --- Коэффициенты трансформации ---
        self.TRANSFORM_RATIO_CURRENT: float = self._get_env_float("TRANSFORM_RATIO_CURRENT", default=1.0)
        self.TRANSFORM_RATIO_VOLTAGE: float = self._get_env_float("TRANSFORM_RATIO_VOLTAGE", default=1.0)
        self.TRANSFORMER_NOMINAL_KVA: float = self._get_env_float("TRANSFORMER_NOMINAL_KVA", default=630.0)

        # --- Настройки логирования ---
        self.LOG_LEVEL: str = self._get_env("LOG_LEVEL", default="INFO").upper()
        self.LOG_FILE_PATH: str = self._get_env("LOG_FILE_PATH", default="logs/pipeline.log")
        self.LOG_MAX_BYTES: int = self._get_env_int("LOG_MAX_BYTES", default=10 * 1024 * 1024) # 10MB
        self.LOG_BACKUP_COUNT: int = self._get_env_int("LOG_BACKUP_COUNT", default=5)
        
        # --- Временная зона ---
        self.LOCAL_TIMEZONE: str = self._get_env("LOCAL_TIMEZONE", default="Europe/Moscow")
        self.TIMEZONE: ZoneInfo = ZoneInfo(self.LOCAL_TIMEZONE)

    def _get_env(self, key: str, default: str | None = None) -> str:
        """Вспомогательный метод для получения обязательной строковой переменной."""
        value = os.getenv(key, default)
        if value is None:
            raise ValueError(f"Отсутствует обязательная переменная окружения: {key}")
        return value

    def _get_env_int(self, key: str, default: int | None = None) -> int:
        """Вспомогательный метод для получения числовой (integer) переменной."""
        value_str = os.getenv(key)
        if value_str:
            try:
                return int(value_str)
            except (ValueError, TypeError):
                raise ValueError(f"Переменная {key} должна быть целым числом, получено: '{value_str}'")
        if default is not None:
            return default
        raise ValueError(f"Отсутствует обязательная числовая переменная окружения: {key}")

    def _get_env_float(self, key: str, default: float | None = None) -> float:
        """Вспомогательный метод для получения числовой (float) переменной."""
        value_str = os.getenv(key)
        if value_str:
            try:
                return float(value_str)
            except (ValueError, TypeError):
                raise ValueError(f"Переменная {key} должна быть числом, получено: '{value_str}'")
        if default is not None:
            return default
        raise ValueError(f"Отсутствует обязательная числовая переменная окружения: {key}")
        
    def _get_env_bool(self, key: str, default: bool = False) -> bool:
        """Вспомогательный метод для получения boolean переменной."""
        value_str = os.getenv(key)
        if value_str is None:
            return default
        return value_str.lower() in ("true", "1", "yes")

# --- Создаем единственный экземпляр настроек для всего приложения ---
try:
    settings = Settings()
except ValueError as e:
    # Если логгер еще не настроен, это сообщение попадет в stderr.
    print(f"КРИТИЧЕСКАЯ ОШИБКА: Ошибка конфигурации. Проверьте ваш .env файл. Детали: {e}", file=sys.stderr)
    settings = None