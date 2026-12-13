import re
from datetime import date, datetime, timedelta


class TextHepler:
    """Класс для работы с данными в парсинге"""

    @staticmethod
    def split_text(text) -> list:
        return text.replace("  ", "").split(",")

    @staticmethod
    def take_inn(text: list) -> int:
        return int([i for i in text if "ИНН" in i][0].split(":")[-1].strip())

    @staticmethod
    def take_name(text: list) -> str:
        return text[0]

    @staticmethod
    def take_court_name(text: str) -> str:
        """Поиск названия суда из строки парсинга"""
        find_text = ["АС", "Верховный", "арбитражный", "Первая"]
        full_text = text.split()
        court_index = [full_text.index(i) for i in find_text if i in full_text][
            0
        ]  # получаем индкес наименования суда
        court_name = full_text[court_index : court_index + 3]

        return " ".join(court_name)

    @staticmethod
    def take_court_date(text: str) -> tuple[date, str, str] | None:
        """
        Получение даты заседания из текста.
        :return: date, str, str
        """
        print("ТЕКСТ ДЛЯ ВЫЯСНЕНИЯ ДАТЫ", text)
        list_text = text.split()
        find_index = list_text.index("Дата")
        find_text = list_text[find_index:]
        text_date, time_court, hall_court = (
            find_text[5].replace(",", ""),
            find_text[6].replace(",", ""),
            find_text[-1],
        )
        date_of_court = datetime.strptime(text_date, "%d.%m.%Y").date()
        print(f"дата суда: {date_of_court}, время: {time_court}, место: {hall_court}")

        if check_date(date_of_court):
            print("дата подходит для сохранения", date_of_court)
            return (date_of_court, time_court, hall_court)

        return None

    @staticmethod
    def check_date_earlier(check_date: date) -> bool:
        """Проверка даты - 1 месяц"""
        current_month = datetime.now().date()
        date_earlier = current_month - timedelta(days=30)
        if (
            check_date.month in (date_earlier.month, current_month.month)
            and check_date.year == current_month.year
        ):
            return True
        return False

    @staticmethod
    def check_name_document(check_name: str) -> bool | None:
        """
        Поиск слов в названии документа, если есть слово "удовлетворить" - необходимо проставить статус
        """
        texts = ("удовлетворить",)
        for i in check_name.split(" "):
            if i.lower() in texts:
                print("Необходимо проставить статус. Есть слово Удовлетворить ")
                return True

    @staticmethod
    def make_dict(parsed_text: str) -> dict:
        """
        Метод возвращает полученный из парсинга словарь
        {'fio': 'Иванов Иван Иванович',
        'address': '111111, Россия, г. Москва, г. Москва, ул. Илимская, д. 1, кв. 111',
        'inn': '111111111111',
        'birth_date': '11.11.1966 0:00:00',
        'birth_place': None}
        """
        lines = [ln.strip() for ln in parsed_text.splitlines() if ln.strip()]
        data = {
            "fio": None,
            "address": None,
            "inn": None,
            "birth_date": None,
            "birth_place": None,
        }

        for line in lines:
            if line.lower().startswith("инн:"):
                data["inn"] = line.split(":", 1)[1].strip()
            elif line.lower().startswith("дата рождения:"):
                data["birth_date"] = line.split(":", 1)[1].strip()
            elif line.lower().startswith("место рождения:"):
                data["birth_place"] = line.split(":", 1)[1].strip()
            elif line.lower().startswith("россия") or "Г." in line.upper():
                if data["address"] is None:
                    data["address"] = line
            else:
                if data["fio"] is None:
                    data["fio"] = line.capitalize()
                    print("FIO", data["fio"])
        return data

    @staticmethod
    def parse_address(raw: str) -> dict:
        """
        Метод преобразовывает строку с адресом в словарь.
        '127576, Россия, г. Москва, г. Москва, ул. Илимская, д. 2, кв. 247'
        → {'region_name': 'г. Москва', 'city': 'г. Москва', 'street': 'Илимская',
        'house': '2', 'building': None, 'flat': 247}
        """
        result: dict[str, str | int | None] = {
            "postal": None,
            "region_name": None,
            "city": None,
            "street": None,
            "house": None,
            "building": None,
            "flat": None,
        }
        cities: list[str] = []

        for part in (p.strip() for p in raw.split(",")):
            if not part:
                continue

            low = part.lower()
            if re.fullmatch(r"\d{6}", part):
                result["postal"] = part
            elif low.startswith(("россия", "рф")):
                continue
            elif re.match(r"^(г\.?\s|город\s)", low):
                cities.append(
                    re.sub(
                        r"^(г\.?\s*|город\s*)", "", part, flags=re.IGNORECASE
                    ).strip()
                )
            elif re.match(r"^(ул\.?\s|улица\s)", low):
                result["street"] = re.sub(
                    r"^(ул\.?\s*|улица\s*)", "", part, flags=re.IGNORECASE
                ).strip()
            elif re.match(r"^(д\.?\s|дом\s)", low):
                result["house"] = re.sub(
                    r"^(д\.?\s*|дом\s*)", "", part, flags=re.IGNORECASE
                ).strip()
            elif re.match(r"^(корп|строен)", low):
                result["building"] = re.sub(
                    r"^(корп|строен)\.?\s*", "", part, flags=re.IGNORECASE
                ).strip()
            elif re.match(r"^(кв\.?\s|квартира\s)", low):
                m = re.search(r"\d+", part)
                result["flat"] = int(m.group()) if m else None

        if cities:
            result["city"] = cities[-1]  # последний «г. X» — это город
            if len(cities) > 1:
                result["region_name"] = cities[0]  # первый — регион
        if not result["city"]:
            raise ValueError(f"Не удалось выделить город из адреса: {raw!r}")
        return result

    @staticmethod
    def build_debtor_payload(parsed_text: str) -> dict:
        """
        Объединяет make_dict + parse_address → dict, готовый для
        DebtorParsedCreate.model_validate(...).
        """
        raw = TextHepler.make_dict(parsed_text)

        payload: dict = {
            "name": raw.get("fio"),
            "inn": raw.get("inn"),
            "birthday": raw.get("birth_date"),
            "birth_place": raw.get("birth_place"),
            "address": None,
        }

        if raw.get("address"):
            try:
                payload["address"] = TextHepler.parse_address(raw["address"])
            except ValueError as e:
                print("Не удалось распарсить адрес %r: %s", raw["address"], e)
                payload["address"] = None

        return payload

    @staticmethod
    def get_person_data(person_name) -> tuple[str, str, str]:
        """
        :return: tuple[str, str, str] - Фамилия, Имя, Отчество
        """
        name_parts = person_name.split(" ")
        return name_parts[0], name_parts[1], name_parts[2]


def check_date(date_of_court: date) -> bool:
    """Проверка даты + 2 месяца"""
    date_now = date.today()
    one_month = date_now + timedelta(days=30)
    two_month = one_month + timedelta(days=30)

    if (
        (date_of_court.month == date_now.month and date_of_court.year == date_now.year)
        or (
            date_of_court.month == one_month.month
            and date_of_court.year == one_month.year
        )
        or (
            date_of_court.month == two_month.month
            and date_of_court.year == two_month.year
        )
    ):
        return True
    else:
        return False
