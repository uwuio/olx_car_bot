"""
utils/olx_url_builder.py — динамічна побудова OLX пошукових URL.

Приклад:
    url = build_olx_url(city_slug="lv", price_to=10000,
                        fuel="dizel", gearbox="avtomat")
"""

from config import OLX_BASE


def build_olx_url(
    city_slug: str = "lv",
    price_from: int = 0,
    price_to: int = 0,
    brand: str = "",
    fuel: str = "",
    gearbox: str = "",
    year_from: int = 0,
    year_to: int = 0,
) -> str:
    """
    Будує URL для OLX пошуку авто з заданими фільтрами.
    Всі параметри опціональні; 0 / '' = без обмеження.
    """

    # Базовий шлях: /uk/transport/legkovye-avtomobili/{city}/
    city_path = f"{OLX_BASE}/{city_slug}/" if city_slug else f"{OLX_BASE}/"

    # Параметри запиту
    params: list[str] = [
        "currency=USD",
        "search%5Border%5D=created_at%3Adesc",  # сортування: нові першими
    ]

    if price_from > 0:
        params.append(f"search%5Bfilter_float_price%3Afrom%5D={price_from}")

    if price_to > 0:
        params.append(f"search%5Bfilter_float_price%3Ato%5D={price_to}")

    if fuel:
        # OLX fuel values: benzyn | dizel | gibrid | elektro
        params.append(f"search%5Bfilter_enum_fuel_type%5D%5B0%5D={fuel}")

    if gearbox:
        # OLX gearbox: avtomat | mehanika
        params.append(
            f"search%5Bfilter_enum_gearbox%5D%5B0%5D={gearbox}"
        )

    if year_from > 0:
        params.append(
            f"search%5Bfilter_float_year%3Afrom%5D={year_from}"
        )

    if year_to > 0:
        params.append(
            f"search%5Bfilter_float_year%3Ato%5D={year_to}"
        )

    # Марка: OLX приймає як текстовий пошук у загальному рядку
    # (точний параметр марки складніший — залишаємо title search)
    query_str = "&".join(params)
    url = f"{city_path}?{query_str}"

    if brand:
        encoded_brand = brand.replace(" ", "+")
        url += f"&search%5Bfilter_enum_car_brand%5D%5B0%5D={encoded_brand}"

    return url
