"""
Сервис для создания запросов в банки
"""

from datetime import date, datetime, timedelta
from itertools import groupby

from shared.config.db.models import Account, Case, Debtor, User
from shared.utils.document_text_helper import document_helper


class ContextBuilder:
    """
    Создание контекста для страницы отображения данных о должнике и запросов в госорганы. и банки
    Требует, чтобы:
      - case.debtor и case.debtor.accounts загружены через selectinload
      - user.sro и user.mail_address (+.region, .address) загружены
    Иначе возможны ленивые загрузки / MissingGreenlet.
    """

    def __init__(self, case: Case, user: User):
        self.case = case
        self.user = user
        self.debtor: Debtor = case.debtor  # type: ignore

    def base_context(self) -> dict:
        return self._make_context()

    def _birth_address(self, debtor) -> str:
        return document_helper.get_debtor_address_str(debtor=debtor, birth=True)

    def _residential_address(self, debtor) -> str:
        return document_helper.get_debtor_address_str(debtor=debtor, birth=False)

    def _make_context(self) -> dict:
        """Создание контекста для страницы отображения данных о должнике"""
        reg_address = self._residential_address(self.debtor) if self.debtor else None
        birth_address = self._birth_address(self.debtor) if self.debtor else None
        today = date.today()
        request_date = today
        date_for = today + timedelta(days=20)

        return {
            "title": f"Данные для генерации — {self.case.number_case}",
            "case": self.case,
            "hello_manager_name": self.user.username,
            "debtor": self.debtor,
            "reg_address": reg_address,
            "birth_address": birth_address,
            "request_date": request_date,
            "date_for": date_for,
            "bank_name": None,
        }

    def _base_debtor_context(self, region_court: str = "Московской области") -> dict:
        """Общие поля для bank и requests шаблонов."""
        case_date: date = self.case.date_case  # type: ignore
        request_date = date(case_date.year - 3, 1, 1)
        date_for = datetime.now().date() + timedelta(days=20)
        decline = document_helper.get_decline_name(self.debtor.name)

        short_name = document_helper.get_short_name(self.debtor.name)
        debtor_birth_address = document_helper.get_debtor_address_str(
            self.debtor, birth=True
        )
        debtor_address = document_helper.get_debtor_address_str(
            self.debtor, birth=False
        )

        return {
            "user": self.user,
            "debtor_full_name": self.debtor.name,
            "debtor_name": short_name,  # Иванов И.И.
            "decline_debtor_name": decline[0],  # Иванова Ивана Ивановича
            "native": decline[1],  # "уроженец/ка"
            "insolvent": decline[2],  # "несостоятельной/ным"
            "case_date": case_date.strftime("%d.%m.%Y"),
            "case_number": self.case.number_case,
            "debtor_birthday": self.debtor.birthday.strftime("%d.%m.%Y")
            if self.debtor.birthday
            else "",
            "debtor_birth_address": debtor_birth_address
            if debtor_birth_address
            else "",
            "debtor_snils": document_helper.snils_str(self.debtor.snils)
            if self.debtor.snils
            else "",
            "debtor_inn": str(self.debtor.inn) if self.debtor.inn else "",
            "debtor_address": debtor_address if debtor_address else "",
            "request_date": f"01.01.{request_date.year}",
            "date_for": date_for.strftime("%d.%m.%Y"),
            "region_court": region_court,
            "hello_manager_name": self.user.username,
            "manager_address": document_helper.get_mail_address(obj=self.user),
            "manager_sro": self.user.sro.name,
            "sro_address": document_helper.get_mail_address(obj=self.user.sro),
            "mail_sro": "",
            "manager_inn": self.user.inn,
            "manager_snils": self.user.snils,
        }

    def build_requests_context(self, region_court: str = "Московской области") -> dict:
        """Коонтекст для запросов в госорганы"""
        ctx = self._base_debtor_context(region_court)
        ctx.update(
            {
                "fio": document_helper.get_initials(self.debtor.name),
                "year": datetime.now().year,
                "creation_date": datetime.now().strftime("%d.%m.%Y"),
            }
        )
        return ctx

    def build_bank_contexts(self) -> list[dict]:
        """
        Один context на каждый банк должника.
        Счета группируем по bank_id.
        """
        base = self._base_debtor_context()
        short_name = base["debtor_name"]
        # сортировка для groupby
        accounts: list[Account] = sorted(
            self.debtor.accounts or [], key=lambda a: a.bank_id
        )
        result = []
        for bank_id, group in groupby(accounts, key=lambda a: a.bank_id):
            accs = list(group)
            bank = accs[0].bank
            ctx = {
                **base,
                "short_debtor_name": document_helper.get_short_decline_name(
                    base["debtor_full_name"]
                ),
                "debtor_bank": bank.name,
                "bank_address": document_helper.get_mail_address(bank),
                "debtor_accounts": ", ".join(a.number for a in accs),
                "_short_name": short_name,  # служебное — для имени файла
                "_bank_name": bank.name,
            }
            print("данные банка", ctx.get("debtor_accounts"))
            result.append(ctx)
        return result
