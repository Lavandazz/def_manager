from datetime import date

from pytrovich import (
    Case,
    Gender,
    NamePart,
    PetrovichDeclinationMaker,
    PetrovichGenderDetector,
)

from shared.config.db.models import Bank, Debtor, Sro, User


class DocumentHelper:
    """
    Класс для изменения текстового представления в документах.
    Создает экземпляр для работы с падежами, выявления рода имен
    """

    def __init__(self):
        self.maker = PetrovichDeclinationMaker()
        self.detector = PetrovichGenderDetector()

    def _get_gender(self, name: str) -> Gender:
        """
        Определение пола человека по имени для склонения слов
        :param: name - имя выделеное из фио
        :return: Gender.FEMALE | Gender.MALE
        """
        gender = self.detector.detect(firstname=name)
        return gender

    def _get_gent_name(self, gender: Gender, full_name: list) -> str:
        """Слонение в родительный ФИО"""
        last_name = self.maker.make(
            NamePart.LASTNAME, gender, Case.GENITIVE, full_name[0]
        )
        firstname = self.maker.make(
            NamePart.FIRSTNAME, gender, Case.GENITIVE, full_name[1]
        )
        middlename = self.maker.make(
            NamePart.MIDDLENAME, gender, Case.GENITIVE, full_name[2]
        )
        return f"{last_name} {firstname} {middlename}"

    def get_decline_name(self, full_name) -> tuple[str, str, str]:
        """
        Склонение полного ФИО
        Например, Иванова Ивана Ивановича
        """
        gen: Gender = self._get_gender(
            full_name.split()[1]
        )  # определение пола человека
        genitive_name: str = self._get_gent_name(
            gender=gen, full_name=full_name.split()
        )  # склонение в родительный
        if gen == Gender.MALE:
            return genitive_name, "уроженец", "признан несостоятельным"
        else:
            return genitive_name, "уроженка", "признана несостоятельной"

    @staticmethod
    def get_short_name(full_name) -> str:
        """Возрват строки вида Иванов И.И."""
        name = full_name.split()
        short_name = f"{name[0]} {name[1][0].capitalize()}.{name[2][0].capitalize()}."
        return short_name

    @staticmethod
    def get_initials(full_name) -> str:
        """Возврат строки ФИО для шаблонов запросов по имуществу должника"""
        name = full_name.split()
        return f"{name[0][0]}{name[1][0].capitalize()}{name[2][0].capitalize()}"

    def get_short_decline_name(self, full_name) -> str:
        """
        Возвращает Фамилию с инициалами в родительном падеже.
        Необходимо для формы запроса в банк
        """
        decl_name = self.get_decline_name(full_name=full_name)[0]
        return DocumentHelper.get_short_name(decl_name)

    @staticmethod
    def snils_str(snils: int) -> str:
        str_snils = str(snils)
        return f"{str_snils[:3]}-{str_snils[3:6]}-{str_snils[6:9]} {str_snils[9:]}"

    @staticmethod
    def get_mail_address(obj: User | Bank | Sro) -> str:
        """
        Формирование строки с почтовым адресом для пользователя, банка или СРО.
        """
        if isinstance(obj, Sro):
            return obj.ur_address_sro  # type: ignore СРО возвращается атрибутом класса, полученная строка из ЕФРСБ

        address = f"""{obj.mail_address.mail_index},{
            f"{obj.mail_address.region.region_name},"
            if obj.mail_address.region.region_name
            else ""
        } г.{obj.mail_address.region.city}, {obj.mail_address.address.street}, д. {
            obj.mail_address.address.house
        } 
        {obj.mail_address.address.building if obj.mail_address.address.building else ""}
        """
        return address

    @staticmethod
    def get_debtor_address_str(debtor: Debtor, birth: bool) -> str:
        """
        Создаение строки адреса регистрации и адреса рождения для должника.
        Используется на странице отображения информации о должнике
        """
        if birth:
            region = debtor.birth_region
            if region is None:
                return ""  # или "не указано"
            prefix = f"{region.region_name}, " if region.region_name else ""
            return f"{prefix}г. {region.city}"

        res = debtor.residential_address
        if res is None:
            return ""  # или "не указано"

        region = res.region
        addr = res.address

        prefix = f"{region.region_name}, " if region.region_name else ""
        building = f" {addr.building}" if addr.building else ""
        flat = f" кв.{res.flat}" if res.flat else ""

        return (
            f"{prefix}г. {region.city}, {addr.street}, д. {addr.house}{building}{flat}"
        )

    @staticmethod
    def _debtor_to_form(d) -> dict:
        """попощь в выоде в форму документа"""
        return {
            "debtor_type": d.debtor_type.value if d.debtor_type else "",
            "name": d.name or "",
            "inn": str(d.inn) if d.inn else "",
            "snils": str(d.snils) if d.snils else "",
            "birthday": d.birthday.isoformat() if d.birthday else "",
            "birth_region": str(d.birth_region) if d.birth_region else "",
            "residential_address": str(d.residential_address)
            if d.residential_address
            else "",
        }

    @staticmethod
    def return_date(date_str: str) -> date:
        """
        Преобразует строку в объект datetime.date
        :param date_str: строка с датой в формате "дд.мм.гггг"
        :return: объект datetime.date
        """
        day, month, year = map(int, date_str.split("."))
        return date(year, month, day)


document_helper = DocumentHelper()
