from fastapi import Request

from shared.utils.exceptions import UserNotFoundError
from web_app.routers.html.exceptions import user_not_found_handler


async def test_user_not_found_handler_redirects_for_html():
    request = Request(
        {"type": "http", "method": "GET", "path": "/user/profile", "headers": []}
    )
    exc = UserNotFoundError(1)

    response = await user_not_found_handler(request, exc)

    assert response.status_code == 303
    assert response.headers["location"] == "/"


async def test_user_not_found_handler_json_for_api():
    request = Request(
        {"type": "http", "method": "GET", "path": "/api/user/1", "headers": []}
    )
    exc = UserNotFoundError(1)

    response = await user_not_found_handler(request, exc)

    assert response.status_code == 401
