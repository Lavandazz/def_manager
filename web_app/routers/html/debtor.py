from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
)

from shared.config.db.models import DebtorType, User
from shared.config.logger_config import fastapi_logger
from shared.core.services.address_service import ResidentialAddressService
from shared.core.services.bank_service import BankService
from shared.core.services.case_service import CaseService
from shared.core.services.debtor_service import DebtorService
from shared.core.services.region_service import RegionService
from shared.utils.document_text_helper import document_helper
from web_app.utils.bank_helper import (
    _parse_accounts_from_form,
    to_date_or_none,
    to_int_or_none,
)
from web_app.utils.caches_data import get_cases_from_cache
from web_app.utils.dependensy import (
    get_bank_service,
    get_case_service,
    get_debtor_service,
    get_optional_user,
    get_region_service,
    get_residential_address_service,
)
from web_app.web_conf import templates

router = APIRouter()


@router.get("/choice_debtor", tags=["html_debtor"], response_class=HTMLResponse)
async def get_choice_debtor(
    request: Request,
    user: User = Depends(get_optional_user),
    case_service: CaseService = Depends(get_case_service),
):
    """
    Отображение страницы для введения данных для физ должника
    """
    if not user:
        return templates.TemplateResponse(
            request,
            "index.html",
            context={
                "title": "Главная страница",
                "message": "Необходимо авторизоваться",
            },
        )

    cached_data = await get_cases_from_cache(user_id=user.id)  # получаем cases из кэша
    cases_physical = await case_service.get_user_cases_by_type(
        user_id=user.id, debtor_type="PHYSICAL"
    )
    context = {
        "request": request,
        "user": user,
        "title": "Выберите должника для редактирования данных",
        "cases_physical": cases_physical,
    }

    if cached_data:
        context["cases"] = cached_data

    return templates.TemplateResponse(
        request, "debtor/choice_edit_debtor.html", context
    )


@router.get("/{debtor_id}/edit", response_class=HTMLResponse, name="debtor_edit")
async def debtor_edit(
    request: Request,
    debtor_id: int,
    user: User = Depends(get_optional_user),
    debtor_service: DebtorService = Depends(get_debtor_service),
    region_service: RegionService = Depends(get_region_service),
    residential_service: ResidentialAddressService = Depends(
        get_residential_address_service
    ),
    bank_service: BankService = Depends(get_bank_service),
):
    """Отправление формы для редактирования должника"""
    if not user:
        return templates.TemplateResponse(
            request,
            "index.html",
            context={
                "title": "Главная страница",
                "message": "Необходимо авторизоваться",
            },
        )
    cached_cases = await get_cases_from_cache(user.id)
    cached_debtor = None
    if cached_cases:
        for c in cached_cases:
            if c.get("debtor_id") == debtor_id:
                cached_debtor = c
                break

    banks = await bank_service.list_banks()
    debtor_data = await debtor_service.get_debtor(user.id, debtor_id)

    if debtor_data is None:
        raise HTTPException(404, "Должник не найден")

    regions = await region_service.list_regions()
    residential_addresses = await residential_service.list_addresses()

    context = {
        "request": request,
        "user": user,
        "title": "Редактирование должника",
        "debtor_data": debtor_data,
        "accounts": debtor_data.accounts,
        "regions": regions,
        "residential_addresses": residential_addresses,
        "cached_debtor": cached_debtor,
        "banks": banks,
        "form": document_helper._debtor_to_form(debtor_data.debtor),
    }
    return templates.TemplateResponse(request, "debtor/debtor_edit.html", context)


@router.post("/{debtor_id}/edit", name="debtor_edit_post")
async def debtor_edit_post(
    request: Request,
    debtor_id: int,
    debtor_type: str = Form(...),
    name: str = Form(...),
    inn: str = Form(""),
    snils: str = Form(""),
    birthday: str = Form(""),
    birth_region_mode: str = Form("existing"),
    birth_region_id: str = Form(""),
    new_birth_region_name: str = Form(""),
    new_birth_region_city: str = Form(""),
    residential_address_mode: str = Form("existing"),
    residential_address_id: str = Form(""),
    new_ra_region_name: str = Form(""),
    new_ra_city: str = Form(""),
    new_ra_street: str = Form(""),
    new_ra_house: str = Form(""),
    new_ra_building: str = Form(""),
    new_ra_flat: str = Form(""),
    user: User = Depends(get_optional_user),
    debtor_service: DebtorService = Depends(get_debtor_service),
    bank_service: BankService = Depends(get_bank_service),
    region_service: RegionService = Depends(get_region_service),
    residential_service: ResidentialAddressService = Depends(
        get_residential_address_service
    ),
):
    if not user:
        return templates.TemplateResponse(
            request,
            "index.html",
            context={
                "title": "Главная страница",
                "message": "Необходимо авторизоваться",
            },
        )

    #  Достаём поля для банков через getlist ──
    form = await request.form()

    accounts, account_errors = _parse_accounts_from_form(form)
    accounts, account_errors = _parse_accounts_from_form(form)

    # 1. Собираем словарь — уже с нормальными типами
    data = {
        # скалярные поля
        "debtor_type": DebtorType(debtor_type),
        "name": name.strip(),
        "inn": to_int_or_none(inn),
        "snils": to_int_or_none(snils),
        "birthday": to_date_or_none(birthday),
        # регион рождения
        "birth_region_mode": birth_region_mode,
        "birth_region_id": to_int_or_none(birth_region_id),
        "new_birth_region_name": new_birth_region_name.strip() or None,
        "new_birth_region_city": new_birth_region_city.strip() or None,
        # адрес прописки
        "residential_address_mode": residential_address_mode,
        "residential_address_id": to_int_or_none(residential_address_id),
        "new_ra_region_name": new_ra_region_name.strip() or None,
        "new_ra_city": new_ra_city.strip() or None,
        "new_ra_street": new_ra_street.strip() or None,
        "new_ra_house": new_ra_house.strip() or None,
        "new_ra_building": new_ra_building.strip() or None,
        "new_ra_flat": new_ra_flat.strip() or None,
        "accounts": accounts,
    }

    if account_errors:
        # вернуть форму с ошибками (нужны те же зависимости, что в GET)
        debtor_data = await debtor_service.get_debtor(user.id, debtor_id)
        banks = await bank_service.list_banks()
        regions = await region_service.list_regions()
        residential_addresses = await residential_service.list_addresses()

        return templates.TemplateResponse(
            request,
            "debtor/debtor_edit.html",
            {
                "request": request,
                "user": user,
                "title": "Редактирование должника",
                "debtor_data": debtor_data,
                "accounts": debtor_data.accounts,
                "regions": regions,
                "residential_addresses": residential_addresses,
                "cached_debtor": None,  # или достать из кэша как в GET
                "banks": banks,
                "form": document_helper._debtor_to_form(debtor_data.debtor),
                "errors": account_errors,
            },
        )
        print("банки до ошибки :", banks)
    try:
        fastapi_logger.debug(f"передаю данные редактирования: {data}")
        await debtor_service.update_debtor(user.id, debtor_id, data)
        fastapi_logger.info(f"Должник {data.get("name")} - id: {debtor_id} успешно отредактирован пользователем {user.id}")

    except ValueError as exc:
        debtor_data = await debtor_service.get_debtor(user.id, debtor_id)
        banks = await bank_service.list_banks()
        regions = await region_service.list_regions()
        residential_addresses = await residential_service.list_addresses()

        return templates.TemplateResponse(
            request,
            "debtor/debtor_edit.html",
            {
                "request": request,
                "user": user,
                "title": "Редактирование должника",
                "debtor_data": debtor_data,
                "accounts": debtor_data.accounts,
                "regions": regions,
                "residential_addresses": residential_addresses,
                "cached_debtor": None,
                "banks": banks,
                "form": document_helper._debtor_to_form(debtor_data.debtor),
                "errors": [str(exc)],
            },
        )
    return RedirectResponse(
        url=request.url_for("debtor_edit", debtor_id=debtor_id),
        status_code=303,
    )
