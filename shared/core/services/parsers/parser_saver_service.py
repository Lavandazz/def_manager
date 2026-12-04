from datetime import datetime

from shared.config.db.models import Address, CourtSession, Debtor, ParsDocument, Region
from shared.config.schemas.debtor_schema import DebtorParsedCreate
from shared.core.services.address_service import AddressService, ResidentialAddressService
from shared.core.services.case_service import CaseService
from shared.core.services.court_service import CourtService
from shared.core.services.court_session_service import CourtSessionService
from shared.core.services.debtor_service import BaseDebtorService, DebtorService
from shared.core.services.pars_document_service import ParsDocumentService
from shared.core.services.region_service import RegionService


class ParserDataSaver:
    """Фасад для сохранения данных о судов, документов"""
    def __init__(
        self,
        case_service: CaseService,
        court_service: CourtService,
        region_service: RegionService,
        address_service: AddressService,
        residential_address: ResidentialAddressService,
        court_session_service: CourtSessionService,
        pars_document_service: ParsDocumentService,
        debtor_service: BaseDebtorService
    ):
        self.case_service = case_service
        self.court_service = court_service
        self.region_service = region_service
        self.address_service = address_service
        self.residential_service = residential_address
        self.court_session_service = court_session_service
        self.pars_document_service = pars_document_service
        self.debtor_service = debtor_service


    async def _get_id_case(self, case_number):
        return await self.case_service.get_case_by_number(case_number)

    async def save_court_data(self, court_name, case_number, date_court, time_court, hall_court):
        court = await self.court_service.get_or_create_court(court_name) # получаем или сохраняем наименование суда
        case = await self._get_id_case(case_number)
        if not court:
            print("court не передан для сохранения")
            return None
        if not case:
            print(f"Ошибка: дело {case_number} не найдено")
            return None
    
        court_data: CourtSession = CourtSession(
            id_case=case.id, 
            date_court=date_court, 
            hall_court=hall_court, 
            time_court=time_court, 
            court_id=court.id
            )
        print("ParserDataSaver: сохранил court_data")
        await self.court_session_service.add_court(court_session=court_data)

    async def save_documents(self, case_number, date, declarer, document_name):
        # print(f"Режим сохранения документа для {case_number}, дата: {date}, суд: {declarer}, документ: {document_name}")
        case = await self._get_id_case(case_number=case_number)
        # print(f"ParserDataSaver: case.id: {case.id if case else None}")
        document_data = ParsDocument(
            id_case=case.id,
            date=date,
            declarer=declarer,
            document=document_name
        )
        doc_save = await self.pars_document_service.add_document(case_id=case.id, document=document_data)
        if doc_save:
            print("ParserDataSaver: сохранил документ", doc_save.id)
            return doc_save
        else:
            print("ParserDataSaver: doc_save вернул false")
            return False
        
    async def save_case_date(self, case_number: str, date_case: str):
        """
        Преобразует строку case_date в объект datetime и вызывает метод update_case_date сервиса CaseService для обновления даты дела в базе данных.
        :param case_number: Номер дела, для которого нужно обновить дату.
        :param case_date: Строка с датой в формате "дд.мм
        """
        parsed_date = datetime.strptime(date_case, "%d.%m.%Y").date()
        await self.case_service.update_case_date(case_number=case_number, date_case=parsed_date)

    async def save_case_link(self, case_number: str, link: str):
        """Изменение ссылки на дело в базе данных"""
        await self.case_service.update_case_link(case_number=case_number, link=link)


    async def save_debtor_address_data(self, debtor_data: dict):
        """Сохранение данных о должнике из парсера"""
        try:
            region: Region = await self.region_service.get_or_create_region(
                city=debtor_data["city"],
                region_name=debtor_data["region_name"],
            )
            address: Address = await self.address_service.create_address(
                street=debtor_data["street"], 
                house=debtor_data["house"], 
                building=debtor_data["building"]
                ) 

            # связываем регион с адресом
            ra = await self.residential_service.create_address(
                region_id=region.id,
                address_id=address.id,
                flat=debtor_data["flat"],
            )
            return ra
        
        except Exception as e:
            # не роняем парсинг всего дела из-за одного кривого адреса
            print(
                "Не удалось сохранить адрес %r: %s", debtor_data["address"], e
            )

    async def save_debtor_parsed_data(self, debtor_data: DebtorParsedCreate, case_number: str):
        """Сохранение данных о должнике, полученных из парсера"""
        case = await self._get_id_case(case_number=case_number)
        return await self.debtor_service.update_from_parsing(
            data=debtor_data,
            debtor_id=case.debtor_id,
        )