from datetime import datetime, timezone
from uuid import UUID

import grpc
import pytest
from sqlalchemy import update

from app.grpc.generated import cases_pb2 as pb
from app.models import Case


def create_case(api, subject):
    return api.stub.CreateCase(
        pb.CreateCaseRequest(offer_text="Oferta de prueba", declared_seller="Vendedor"),
        metadata=api.metadata(subject), timeout=5,
    )


def list_cases(api, subject, first, after=""):
    request = pb.ListCasesRequest(page=pb.PageRequest(first=first, after=after))
    return api.stub.ListCases(request, metadata=api.metadata(subject), timeout=5)


def test_list_cases_pages_are_private_and_stable(case_api, session):
    owner, other = case_api.ids[:2]
    created = [create_case(case_api, owner) for _ in range(5)]
    create_case(case_api, other)
    instant = datetime(2026, 1, 2, tzinfo=timezone.utc)
    session.execute(update(Case).values(created_at=instant))
    session.commit()

    first = list_cases(case_api, owner, 2)
    second = list_cases(case_api, owner, 2, first.page_info.end_cursor)
    third = list_cases(case_api, owner, 2, second.page_info.end_cursor)

    expected = sorted((case.id for case in created), reverse=True)
    assert [item.id for page in (first, second, third) for item in page.nodes] == expected
    assert [first.page_info.has_next_page, second.page_info.has_next_page,
            third.page_info.has_next_page] == [True, True, False]
    assert all(UUID(item.id) for page in (first, second, third) for item in page.nodes)


def test_list_cases_defaults_to_twenty_and_rejects_invalid_page(case_api):
    for _ in range(21):
        create_case(case_api, case_api.ids[0])
    result = case_api.stub.ListCases(
        pb.ListCasesRequest(), metadata=case_api.metadata(), timeout=5,
    )
    assert len(result.nodes) == 20
    assert result.page_info.has_next_page
    for first in (0, 101, -1):
        with pytest.raises(grpc.RpcError) as error:
            list_cases(case_api, case_api.ids[0], first)
        assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_list_cases_rejects_foreign_and_tampered_cursor(case_api):
    owner, other = case_api.ids[:2]
    create_case(case_api, owner)
    cursor = list_cases(case_api, owner, 1).page_info.end_cursor
    for subject, after in ((other, cursor), (owner, cursor + "!") ):
        with pytest.raises(grpc.RpcError) as error:
            list_cases(case_api, subject, 1, after)
        assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_admin_history_is_also_private(case_api):
    admin, owner = case_api.ids[2], case_api.ids[0]
    admin_case = create_case(case_api, admin)
    create_case(case_api, owner)
    result = list_cases(case_api, admin, 10)
    assert [item.id for item in result.nodes] == [admin_case.id]
