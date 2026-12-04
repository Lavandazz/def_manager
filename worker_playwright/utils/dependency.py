from shared.core.repository.address_repository import AddressRepository, ResidentialAddressRepository
from shared.core.repository.case_repository import CaseAlchemyRepository
from shared.core.repository.court_repository import CourtRepository
from shared.core.repository.court_session_repositoty import CourtSessionAlchemyRepository
from shared.core.repository.debtor_repository import DebtorAlchemyRepository
from shared.core.repository.pars_documents_repository import ParsDocumentAlchemyRepository
from shared.core.repository.region_repository import RegionRepository

from shared.core.services.address_service import AddressService, ResidentialAddressService
from shared.core.services.case_service import CaseService
from shared.core.services.debtor_service import BaseDebtorService
from shared.core.services.parsers.parser_saver_service import ParserDataSaver
from shared.core.services.court_service import CourtService
from shared.core.services.court_session_service import CourtSessionService
from shared.core.services.pars_document_service import ParsDocumentService
from shared.core.services.region_service import RegionService


def create_parser_data_saver(session):
    """
    Фабрика для создания подключения к бд.
    """
    case_repo = CaseAlchemyRepository(session)
    court_repo = CourtRepository(session)
    court_session_repo = CourtSessionAlchemyRepository(session)
    pars_doc_repo = ParsDocumentAlchemyRepository(session)

    region_repo = RegionRepository(session)
    address_repo = AddressRepository(session)
    residential_repo = ResidentialAddressRepository(session)
    debtor_repo = DebtorAlchemyRepository(session)

    case_service = CaseService(case_repo)
    court_service = CourtService(court_repo)
    court_session_service = CourtSessionService(court_session_repo)
    pars_doc_service = ParsDocumentService(pars_doc_repo)

    region_service = RegionService(region_repo)
    address_service = AddressService(address_repo)
    residential_address = ResidentialAddressService(residential_repo)

    debtor_service = BaseDebtorService(repository=debtor_repo, 
                                   region_service=region_service,
                                   address_service=address_service,
                                   residential_service=residential_address,
                                   )

    return ParserDataSaver(
        case_service=case_service,
        court_service=court_service,
        court_session_service=court_session_service,
        pars_document_service=pars_doc_service,
        region_service=region_service,
        address_service=address_service,
        residential_address=residential_address,
        debtor_service=debtor_service
    )
