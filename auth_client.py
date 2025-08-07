"""
auth_client.py

Модуль для взаимодействия с API Некта.

Отвечает за получение токена авторизации, вход в субкомпанию и выполнение
авторизованных HTTP-запросов. Функции спроектированы так, чтобы не
прерывать выполнение программы при ошибках, а возвращать статус успеха.
"""
import requests
from config import settings
from logger import logger

# --- Основные функции авторизации ---

def get_token() -> str | None:
    """
    Получает токен доступа от API Некта.

    В случае любой ошибки (сеть, неверные креды, изменение формата ответа)
    логирует проблему и возвращает None.

    :return: Строка с токеном в случае успеха, иначе None.
    """
    url = f"{settings.NEKTA_AUTH_URL}/auth/login"
    payload = {"email": settings.NEKTA_LOGIN, "password": settings.NEKTA_PASSWORD}
    
    logger.info("🔐 Запрос токена авторизации...")
    try:
        response = requests.post(url, json=payload, timeout=10)
        # Проверяем на HTTP-ошибки (4xx, 5xx)
        response.raise_for_status()
        
        # Безопасно извлекаем токен из ответа
        # .get() не вызовет ошибку, если ключа нет, а вернет None
        token = response.json().get("data", {}).get("access_token")

        if not token:
            logger.error("Токен не найден в ответе API.", extra={"response_body": response.text})
            return None

        logger.info("✅ Токен успешно получен.")
        return token

    except requests.exceptions.RequestException as e:
        logger.exception(f"❌ Сетевая ошибка при получении токена: {e}")
        return None
    except Exception as e:
        # Ловим все остальные возможные ошибки (например, JSONDecodeError)
        logger.exception(f"❌ Неожиданная ошибка при получении токена: {e}")
        return None


def enter_subcompany(token: str, subcompany_id: int) -> bool:
    """
    Выполняет вход в аккаунт указанной субкомпании.

    :param token: Токен доступа, полученный через get_token().
    :param subcompany_id: ID целевой субкомпании.
    :return: True в случае успеха, иначе False.
    """
    url = f"{settings.NEKTA_AUTH_URL}/company/subcompany/enter"
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"company_id": subcompany_id}

    logger.info(f"Переход в субкомпанию ID {subcompany_id}...")
    try:
        response = requests.put(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        
        logger.info("✅ Успешный переход в субкомпанию.")
        return True

    except requests.exceptions.RequestException as e:
        logger.exception(f"❌ Ошибка при переходе в субкомпанию: {e}")
        return False
    except Exception as e:
        logger.exception(f"❌ Неожиданная ошибка при переходе в субкомпанию: {e}")
        return False

# --- Вспомогательные функции для запросов ---

def post_json(url: str, payload: dict, token: str) -> requests.Response:
    """
    Выполняет авторизованный POST-запрос и возвращает объект ответа.

    Эта функция является низкоуровневой и ПРЕРЫВАЕТ выполнение при ошибке,
    чтобы модуль, который её вызвал (например, metrics_extractor), мог
    обработать исключение.

    :raises: requests.exceptions.RequestException в случае ошибки.
    :return: Объект requests.Response.
    """
    headers = {"Authorization": f"Bearer {token}"}
    logger.debug(f"--> POST-запрос на {url}", extra={"payload": payload})
    
    # Здесь мы намеренно оставляем возможный вызов исключения,
    # т.к. обработка ошибок запросов данных - задача вызывающего кода.
    response = requests.post(url, json=payload, headers=headers, timeout=15)
    response.raise_for_status()
    
    logger.debug(f"<-- Ответ {response.status_code} от {url}")
    return response


def get_json(url: str, params: dict, token: str) -> requests.Response:
    """
    Выполняет авторизованный GET-запрос и возвращает объект ответа.
    
    Аналогично post_json, прерывает выполнение при ошибке.
    """
    headers = {"Authorization": f"Bearer {token}"}
    logger.debug(f"--> GET-запрос на {url}", extra={"params": params})
    
    response = requests.get(url, params=params, headers=headers, timeout=15)
    response.raise_for_status()
    
    logger.debug(f"<-- Ответ {response.status_code} от {url}")
    return response