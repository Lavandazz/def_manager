from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.responses import Response

from web_app.web_conf import templates


async def user_not_found_handler(
    request: Request, exc: Exception
) -> JSONResponse | RedirectResponse:
    status_code = getattr(exc, "status_code", 401)

    # Для API-запросов возвращаем JSON
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status_code,
            content={"detail": str(exc)},
        )
    # HTML-страницы: редиректим на главную
    print("user_not_found_handler: отправил на главную, нет пользователя")
    return RedirectResponse(url="/", status_code=303)


async def handle_404(request: Request, exc: Exception) -> Response:
    status_code = getattr(exc, "status_code", 500)

    if status_code == 404:
        # API-клиентам — JSON, чтобы не ломать их
        if request.url.path.startswith("/api"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})

        # Браузерам — HTML-страница с честным кодом 404
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            context={"title": "Страница не найдена — Arbitr-on"},
            status_code=404,
        )

    # остальные HTTP-исключения — стандартно
    detail = getattr(exc, "detail", str(exc))
    return JSONResponse(
        status_code=status_code,
        content={"detail": detail},
        headers=getattr(exc, "headers", None),
    )


