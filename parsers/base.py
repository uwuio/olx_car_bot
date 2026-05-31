"""
parsers/base.py — абстрактний інтерфейс парсера.

Будь-який майбутній парсер (Playwright, API) реалізує BaseParser
і може бути підключений без зміни решти коду.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CarAd:
    """Нормалізоване оголошення про авто."""
    ad_id:    str
    title:    str
    price:    str
    params:   str           # "2015 • 2.0 дизель • автомат • 150 тис км"
    url:      str
    location: str
    time_str: str           # "14:32" або "Сьогодні, 14:32"
    photo:    Optional[str] = None
    is_today: bool = True   # False → оголошення не сьогоднішнє


class BaseParser(ABC):
    """Абстрактний парсер OLX оголошень."""

    @abstractmethod
    async def setup(self) -> None:
        """Ініціалізація (запуск браузера, сесії тощо)."""
        ...

    @abstractmethod
    async def teardown(self) -> None:
        """Звільнення ресурсів."""
        ...

    @abstractmethod
    async def fetch_ads(self, url: str) -> list[CarAd]:
        """
        Повертає список нових CarAd з вказаного URL.
        Фільтрація дублів — НЕ відповідальність парсера.
        Це робить seen_service.
        """
        ...

    @abstractmethod
    def is_alive(self) -> bool:
        """Перевіряє чи парсер ще в робочому стані."""
        ...

    @abstractmethod
    async def restart(self) -> None:
        """Перезапуск після збою."""
        ...
