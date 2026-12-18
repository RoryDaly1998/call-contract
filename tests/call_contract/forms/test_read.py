from typing import Never
from unittest.mock import call

import pytest

from call_contract.forms import RequestForm
from call_contract.forms.read import _unpack_union, get_forms
from tests.call_contract.forms.helpers import (
    Accepted,
    NotFound,
    Ok,
    Pending,
    RateLimited,
    TimeOut,
    build_request,
)


class TestGetForms:
    @pytest.fixture
    def unpack_union(self, mocker):
        return mocker.patch("call_contract.forms.read._unpack_union")

    @pytest.mark.parametrize(
        "request_class",
        [
            RequestForm[Ok, NotFound],
            build_request(RequestForm[Ok, NotFound]),
            build_request(build_request(RequestForm[Ok, NotFound])),
        ],
        ids=["parameterised_request_form", "subclass", "nested_subclass"],
    )
    def test_finds_forms_at_any_depth(self, unpack_union, request_class):
        get_forms(request_class)
        assert unpack_union.call_args_list == [call(Ok), call(NotFound)]

    @pytest.mark.parametrize(
        ("base", "success_slot", "error_slot"),
        [
            (RequestForm[Ok], Ok, Never),
            (RequestForm[Ok, Never], Ok, Never),
            (RequestForm[Ok, NotFound], Ok, NotFound),
            (RequestForm[Ok | Pending], Ok | Pending, Never),
            (RequestForm[Ok | Pending, NotFound], Ok | Pending, NotFound),
            (RequestForm[Ok, NotFound | TimeOut], Ok, NotFound | TimeOut),
            (
                RequestForm[Ok | Pending | Accepted, NotFound | TimeOut | RateLimited],
                Ok | Pending | Accepted,
                NotFound | TimeOut | RateLimited,
            ),
        ],
        ids=[
            "one_success_no_errors",
            "one_success_explicit_never",
            "one_of_each",
            "many_successes_no_errors",
            "many_successes_one_error",
            "one_success_many_errors",
            "many_of_both",
        ],
    )
    def test_passes_each_slot_to_unpack_union(self, unpack_union, base, success_slot, error_slot):
        get_forms(build_request(base))
        assert unpack_union.call_args_list == [call(success_slot), call(error_slot)]

    def test_returns_unpacked_slots_as_pair(self, mocker, unpack_union):
        unpack_union.side_effect = [mocker.sentinel.success, mocker.sentinel.error]
        assert get_forms(build_request(RequestForm[Ok, NotFound])) == (
            mocker.sentinel.success,
            mocker.sentinel.error,
        )

    @pytest.mark.parametrize(
        ("request_class", "name"),
        [
            (build_request(RequestForm), "Request"),
            (RequestForm, "RequestForm"),
        ],
        ids=["subclass_of_bare_request_form", "bare_request_form"],
    )
    def test_raises_type_error_naming_class(self, request_class, name):
        with pytest.raises(TypeError, match=rf"^{name} "):
            get_forms(request_class)


class TestUnpackUnion:
    def test_returns_empty_tuple_for_never(self):
        assert _unpack_union(Never) == ()

    @pytest.mark.parametrize("form", [Ok, NotFound], ids=["success_form", "error_form"])
    def test_wraps_single_form_in_tuple(self, form):
        assert _unpack_union(form) == (form,)

    @pytest.mark.parametrize(
        ("union", "expected"),
        [
            (Ok | Pending, (Ok, Pending)),
            (NotFound | TimeOut | RateLimited, (NotFound, TimeOut, RateLimited)),
            (Pending | Ok, (Pending, Ok)),
        ],
        ids=["two_forms", "three_forms", "reverse_order"],
    )
    def test_returns_union_members_in_written_order(self, union, expected):
        assert _unpack_union(union) == expected

    @pytest.mark.parametrize(
        ("union", "expected"),
        [
            (NotFound | Never, (NotFound,)),
            (Never | NotFound, (NotFound,)),
            (NotFound | Never | TimeOut, (NotFound, TimeOut)),
        ],
        ids=["never_last", "never_first", "never_between"],
    )
    def test_drops_never_from_union(self, union, expected):
        assert _unpack_union(union) == expected
