from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

from shared.utils.exceptions import AccessForbidden, DocumentsDirNotFound
from web_app.utils.dependensy import get_debtor_service, get_document_service


class TestAddCaseForm:
    def test_create_form_unauthorized(self, html_client_anon):
        response = html_client_anon.get("/user/cases/create")

        assert response.status_code == 200
        assert (
            "Главная страница" in response.text or "Арбитражные дела" in response.text
        )

    def test_create_form_success(self, html_client):
        response = html_client.get("/user/cases/create")

        assert response.status_code == 200
        assert "Добавление нового дела" in response.text
        assert 'name="number_case"' in response.text


class TestAddCase:
    def test_add_case_unauthorized(self, html_client_anon_services):
        response = html_client_anon_services.post(
            "/user/cases",
            data={
                "number_case": "A40-12345/2024",
                "debtor_type": "physical",
                "debtor_name": "Иванов Иван Иванович",
            },
        )

        # В контексте передаётся error (не message), в layout оно не выводится
        assert response.status_code == 401

    def test_add_case_invalid_number(
        self, html_client_full, mock_debtor_service, mock_case_service
    ):
        response = html_client_full.post(
            "/user/cases",
            data={
                "number_case": "invalid",
                "debtor_type": "physical",
                "debtor_name": "Иванов Иван Иванович",
            },
        )

        assert response.status_code == 400
        assert "Некорректный формат номера дела" in response.text
        mock_debtor_service.add_debtor.assert_not_awaited()
        mock_case_service.add_case.assert_not_awaited()

    def test_add_case_success(
        self,
        html_client_full,
        mock_debtor_service,
        mock_case_service,
        mock_debtor,
        html_case,
    ):
        mock_debtor_service.add_debtor.return_value = mock_debtor
        mock_case_service.add_case.return_value = html_case

        with patch("web_app.routers.html.case.parsing_task") as mock_task:
            mock_task.delay.return_value = "task-id"
            response = html_client_full.post(
                "/user/cases",
                data={
                    "number_case": "A40-12345/2024",
                    "debtor_type": "physical",
                    "debtor_name": "Иванов Иван Иванович",
                },
            )

        assert response.status_code == 201
        assert "Дело успешно добавлено" in response.text
        mock_debtor_service.add_debtor.assert_awaited_once()
        mock_case_service.add_case.assert_awaited_once()
        mock_task.delay.assert_called_once_with(case_number="A40-12345/2024")


class TestCaseDetail:
    def test_case_detail_unauthorized(self, html_client_anon_services):
        response = html_client_anon_services.get("/user/cases/1")

        assert response.status_code == 200
        assert "Необходимо авторизоваться" in response.text

    def test_case_detail_success(self, html_client_full, mock_case_service, html_case):
        html_case.courts = []
        mock_case_service.get_case.return_value = html_case
        mock_case_service.get_case_documents_paginated.return_value = ([], 0)

        response = html_client_full.get("/user/cases/1")

        assert response.status_code == 200
        assert html_case.number_case in response.text
        assert html_case.debtor.name in response.text
        mock_case_service.get_case.assert_awaited_once_with(case_id=1)
        mock_case_service.get_case_documents_paginated.assert_awaited_once_with(
            1, 1, 10
        )

    def test_case_detail_not_found(self, html_client_full, mock_case_service):
        mock_case_service.get_case.return_value = None

        response = html_client_full.get("/user/cases/999")

        assert response.status_code == 404
        assert "Дело не найдено" in response.text

    def test_case_detail_pagination(
        self, html_client_full, mock_case_service, html_case
    ):
        html_case.courts = []
        mock_case_service.get_case.return_value = html_case
        mock_case_service.get_case_documents_paginated.return_value = ([], 25)

        response = html_client_full.get("/user/cases/1?page=2&size=5")

        assert response.status_code == 200
        mock_case_service.get_case_documents_paginated.assert_awaited_once_with(1, 2, 5)


class TestDeleteCase:
    def test_delete_unauthorized(self, html_client_anon_services):
        response = html_client_anon_services.post("/user/cases/1/delete")

        assert response.status_code == 401
        assert "Необходимо авторизоваться" in response.text

    def test_delete_success(self, html_client_full, mock_case_service):
        mock_case_service.delete_case.return_value = True

        response = html_client_full.post("/user/cases/1/delete")

        assert response.status_code == 200
        assert "Дело удалено" in response.text
        mock_case_service.delete_case.assert_awaited_once_with(user_id=1, case_id=1)

    def test_delete_not_found(self, html_client_full, mock_case_service):
        mock_case_service.delete_case.return_value = False

        response = html_client_full.post("/user/cases/1/delete")

        assert response.status_code == 409
        assert "уже удалено или не найдено" in response.text

    def test_delete_forbidden(self, html_client_full, mock_case_service):
        mock_case_service.delete_case.side_effect = AccessForbidden()

        response = html_client_full.post("/user/cases/1/delete")

        assert response.status_code == 403
        assert "Ошибка доступа" in response.text


class TestGenerateDocumentsGet:
    def test_generate_unauthorized(self, html_client_anon_services):
        response = html_client_anon_services.get("/user/cases/generate_documents/1")

        assert response.status_code == 200
        assert "войдите или зарегистрируйтесь" in response.text.lower() or (
            "Для отображения календаря" in response.text
        )

    def test_generate_case_not_found(self, html_client_full, mock_case_service):
        mock_case_service.get_case_for_documents.return_value = None

        response = html_client_full.get("/user/cases/generate_documents/1")

        assert response.status_code == 404
        assert "Дело не найдено" in response.text

    def test_generate_wrong_owner(self, html_client_full, mock_case_service, html_case):
        html_case.id_user = 999
        mock_case_service.get_case_for_documents.return_value = html_case

        response = html_client_full.get("/user/cases/generate_documents/1")

        assert response.status_code == 404
        assert "Дело не найдено" in response.text

    def test_generate_form_success(
        self, html_client_full, mock_case_service, html_case
    ):
        mock_case_service.get_case_for_documents.return_value = html_case

        response = html_client_full.get("/user/cases/generate_documents/1")

        assert response.status_code == 200
        assert "Данные для генерации документа" in response.text
        assert html_case.number_case in response.text


class TestGenerateDocumentsPost:
    def test_generate_post_unauthorized(self, html_client_anon_services):
        response = html_client_anon_services.post(
            "/user/cases/generate_documents/1",
            data={"template": "requests", "region_court": "Московской области"},
        )

        assert response.status_code == 401
        assert "Необходимо авторизоваться" in response.text

    def test_generate_post_missing_template(self, html_client_full):
        response = html_client_full.post(
            "/user/cases/generate_documents/1",
            data={"region_court": "Московской области"},
        )

        assert response.status_code == 422

    def test_generate_post_not_found(self, html_client_full, mock_case_service):
        mock_case_service.get_case_for_documents.return_value = None

        response = html_client_full.post(
            "/user/cases/generate_documents/1",
            data={"template": "requests", "region_court": "Московской области"},
        )

        assert response.status_code == 404
        assert "Дело не найдено" in response.text

    def _mock_context_builder(self):
        builder = MagicMock()
        builder.build_requests_context.return_value = {
            "debtor_full_name": "Иванов Иван Иванович"
        }
        builder.build_bank_contexts.return_value = [{"bank": "test"}]
        return builder

    def test_generate_post_requests(
        self,
        html_client_full,
        mock_case_service,
        mock_document_service,
        mock_user_service,
        mock_user,
        html_case,
    ):
        html_case.debtor.accounts = []
        mock_case_service.get_case_for_documents.return_value = html_case
        mock_user_service.get_user_profile.return_value = mock_user
        mock_document_service.generate_request_doc.return_value = []

        with patch(
            "web_app.routers.html.case.ContextBuilder",
            return_value=self._mock_context_builder(),
        ):
            response = html_client_full.post(
                "/user/cases/generate_documents/1",
                data={"template": "requests", "region_court": "Московской области"},
            )

        assert response.status_code == 200
        assert "Документы успешно сгенерированы" in response.text
        mock_document_service.generate_request_doc.assert_awaited_once()
        mock_document_service.generate_banks_docs.assert_not_awaited()

    def test_generate_post_bank(
        self,
        html_client_full,
        mock_case_service,
        mock_document_service,
        mock_user_service,
        mock_user,
        html_case,
    ):
        html_case.debtor.accounts = []
        mock_case_service.get_case_for_documents.return_value = html_case
        mock_user_service.get_user_profile.return_value = mock_user
        mock_document_service.generate_banks_docs.return_value = []

        with patch(
            "web_app.routers.html.case.ContextBuilder",
            return_value=self._mock_context_builder(),
        ):
            response = html_client_full.post(
                "/user/cases/generate_documents/1",
                data={"template": "bank"},
            )

        assert response.status_code == 200
        mock_document_service.generate_banks_docs.assert_awaited_once()
        mock_document_service.generate_request_doc.assert_not_awaited()

    def test_generate_post_both(
        self,
        html_client_full,
        mock_case_service,
        mock_document_service,
        mock_user_service,
        mock_user,
        html_case,
    ):
        html_case.debtor.accounts = []
        mock_case_service.get_case_for_documents.return_value = html_case
        mock_user_service.get_user_profile.return_value = mock_user
        mock_document_service.generate_request_doc.return_value = []
        mock_document_service.generate_banks_docs.return_value = []

        with patch(
            "web_app.routers.html.case.ContextBuilder",
            return_value=self._mock_context_builder(),
        ):
            response = html_client_full.post(
                "/user/cases/generate_documents/1",
                data={"template": "both"},
            )

        assert response.status_code == 200
        mock_document_service.generate_request_doc.assert_awaited_once()
        mock_document_service.generate_banks_docs.assert_awaited_once()

    def test_generate_post_error(
        self,
        html_client_full,
        mock_case_service,
        mock_document_service,
        mock_user_service,
        mock_user,
        html_case,
    ):
        html_case.debtor.accounts = []
        mock_case_service.get_case_for_documents.return_value = html_case
        mock_user_service.get_user_profile.return_value = mock_user
        mock_document_service.generate_request_doc.side_effect = RuntimeError("fail")

        with patch(
            "web_app.routers.html.case.ContextBuilder",
            return_value=self._mock_context_builder(),
        ):
            response = html_client_full.post(
                "/user/cases/generate_documents/1",
                data={"template": "requests"},
            )

        assert response.status_code == 500
        assert "Ошибка генерации" in response.text


class TestDownloadDocument:
    def test_download_unauthorized(self, html_client_anon_services):
        response = html_client_anon_services.get("/user/cases/download/10")

        assert response.status_code == 401
        assert "Необходимо авторизоваться" in response.text

    def test_download_debtor_not_found(self, html_client_full, mock_debtor_service):
        mock_debtor_service.get_short_debtor.return_value = None

        response = html_client_full.get("/user/cases/download/10")

        assert response.status_code == 404
        assert "Должник не найден" in response.text

    def test_download_docs_dir_missing(self, html_client_full):
        d_service = html_client_full.app.dependency_overrides[get_debtor_service]()
        doc_service = html_client_full.app.dependency_overrides[get_document_service]()
        d_obj = SimpleNamespace(id=10, name="Иванов Иван Иванович")
        d_service.get_short_debtor.return_value = d_obj
        doc_service.get_documents_path.side_effect = DocumentsDirNotFound(
            Path("/tmp/missing")
        )

        response = html_client_full.get("/user/cases/download/10")

        assert response.status_code == 404
        assert "Сначала сгенерируйте документы" in response.text

    def test_download_success(self, html_client_full):
        d_service = html_client_full.app.dependency_overrides[get_debtor_service]()
        doc_service = html_client_full.app.dependency_overrides[get_document_service]()
        d_obj = SimpleNamespace(id=10, name="Иванов Иван Иванович")
        d_service.get_short_debtor.return_value = d_obj
        doc_service.get_documents_path.return_value = "/tmp/docs"
        doc_service.zip_folder = MagicMock(return_value=BytesIO(b"PK zip content"))

        response = html_client_full.get("/user/cases/download/10")

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/zip")
        assert response.content == b"PK zip content"
        d_service.get_short_debtor.assert_awaited_once_with(user_id=1, debtor_id=10)
        doc_service.get_documents_path.assert_awaited_once()
        doc_service.zip_folder.assert_called_once_with("/tmp/docs")
