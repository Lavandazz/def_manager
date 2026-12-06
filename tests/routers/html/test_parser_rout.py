from unittest.mock import MagicMock, patch


class TestStartEfrsbParsing:
    def test_unauthorized_returns_none(self, html_client_anon):
        response = html_client_anon.get("/parsing/efrsb_1")

        # без пользователя хендлер ничего не возвращает → 200 без тела
        assert response.status_code == 200
        assert response.text == "null" or response.content in (b"", b"null")

    def test_start_success(self, html_client):
        mock_task = MagicMock()
        mock_task.id = "task-efrsb-1"
        mock_result = MagicMock()
        mock_result.state = "PENDING"

        with (
            patch(
                "web_app.routers.html.parser_rout.start_efrsb_parsing"
            ) as mock_celery,
            patch(
                "web_app.routers.html.parser_rout.AsyncResult",
                return_value=mock_result,
            ),
        ):
            mock_celery.delay.return_value = mock_task
            response = html_client.get("/parsing/efrsb_1")

        assert response.status_code == 201
        assert "Запуск парсинга" in response.text
        mock_celery.delay.assert_called_once_with(user_id=1, person_name="testuser")

    def test_start_forbidden(self, html_client):
        from shared.utils.exceptions import AccessForbidden

        mock_task = MagicMock()
        mock_task.id = "task-efrsb-fail"
        mock_result = MagicMock()
        mock_result.state = "FAILURE"
        mock_result.result = AccessForbidden("нет доступа")

        with (
            patch(
                "web_app.routers.html.parser_rout.start_efrsb_parsing"
            ) as mock_celery,
            patch(
                "web_app.routers.html.parser_rout.AsyncResult",
                return_value=mock_result,
            ),
        ):
            mock_celery.delay.return_value = mock_task
            response = html_client.get("/parsing/efrsb_1")

        assert response.status_code == 403
        assert "Доступ запрещён" in response.text


class TestStartParser:
    def test_unauthorized_returns_none(self, html_client_anon):
        response = html_client_anon.get("/parsing/A40-12345/2024")

        assert response.status_code == 200
        assert response.text == "null" or response.content in (b"", b"null")

    def test_start_parser_success(self, html_client):
        with patch("web_app.routers.html.parser_rout.parsing_task") as mock_task:
            mock_task.delay.return_value = "task-id"
            response = html_client.get("/parsing/A40-12345/2024")

        assert response.status_code == 201
        assert "Запуск парсинга" in response.text
        mock_task.delay.assert_called_once_with(case_number="A40-12345/2024")
