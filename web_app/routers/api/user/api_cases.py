from fastapi import APIRouter, Depends, HTTPException, status

from shared.config.db.models import Case, User
from shared.config.logger_config import profile_logger
from shared.config.schemas.user_schemas import CaseSchema
from shared.core.services.case_service import CaseService
from web_app.utils.dependensy import get_case_service, get_verify_user

router = APIRouter()


@router.get("/cases", tags=["api_case"])
async def get_user_cases(
    user: User = Depends(get_verify_user),
    case_service: CaseService = Depends(get_case_service),
):
    """
    Для отладки передаем id пользователя.
    В последствии заменить на email
    """
    cases = await case_service.get_user_cases(user_id=user.id)

    if cases:
        return {
            "cases": cases,
        }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Данных нет или нет зарегистрированных дел",
    )


@router.post("/add_case", tags=["api_case"])
async def add_case(
    case: CaseSchema,
    user: User = Depends(get_verify_user),
    case_service: CaseService = Depends(get_case_service),
):
    if user:
        new_case = Case(
            number_case=case.number_case, debtor_name=case.debtor, id_user=user.id
        )
        exist_case = await case_service.add_case(new_case)
        profile_logger.info("Добавлено новое дело: %s", exist_case)

        return {"message": "Дело успешно добавлено", "case": exist_case}
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
    )


@router.delete("/{case_id}", tags=["api_case"])
async def delete_case(
    case_id: int,
    user: User = Depends(get_verify_user),
    case_service: CaseService = Depends(get_case_service),
):
    # Проверим, что дело принадлежит пользователю
    # Для этого нужно получить дело и проверить user.id
    case = await case_service.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Дело не найдено")
    if case.id_user != user.id:
        raise HTTPException(status_code=403, detail="Нет прав на удаление этого дела")
    # Удаляем
    await case_service.delete_case(case_id)
    return {"message": f"Дело {case_id} успешно удалено"}
