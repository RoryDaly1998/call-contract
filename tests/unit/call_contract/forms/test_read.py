from contextlib import suppress
from typing import Annotated, Any, Literal, Never, NoReturn, TypeVar
from unittest.mock import call

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError

from call_contract.forms import RequestForm
from call_contract.forms.read import (
    _parse_arg,
    _remove_repeats,
    _resolve_missing_placeholders,
    _unpack_union,
    get_forms,
)
from tests.helpers import (
    GenericMixin,
    GitHubError,
    GitHubRequestForm,
    Issue,
    IssuesDisabled,
    IssuesRequestForm,
    NotFound,
    Ok,
    OkRequestForm,
    Opt,
    Pages,
    Paginated,
    Pair,
    Pending,
    PlainMixin,
    SearchResults,
    TimeOut,
    User,
    build_request,
)
from tests.unit.call_contract.forms.helpers import (
    D_LOOKALIKE,
    FIRST_DEFAULT,
    NEVER_DEFAULT,
    SECOND_DEFAULT,
    SELF_LOOP,
    T_LOOKALIKE,
    THREE_STEP_CHAIN_END,
    THREE_STEP_LOOP,
    TWO_STEP_CHAIN_END,
    TWO_STEP_LOOP,
    D,
    T,
    U,
)


@pytest.fixture
def parse_arg(mocker):
    return mocker.patch(
        "call_contract.forms.read._parse_arg", side_effect=lambda arg, *rest: (arg,)
    )


class TestGetForms:
    @pytest.fixture
    def remove_repeats(self, mocker):
        return mocker.patch(
            "call_contract.forms.read._remove_repeats", side_effect=lambda forms: forms
        )

    @pytest.mark.parametrize(
        "bases",
        [
            (PlainMixin, RequestForm[Ok, NotFound]),
            (RequestForm[Ok, NotFound], PlainMixin),
            (GenericMixin[int], RequestForm[Ok, NotFound]),
            (Paginated[int], RequestForm[Ok, NotFound]),
            (RequestForm[Ok, NotFound], Paginated[int]),
        ],
        ids=[
            "plain_mixin_first",
            "plain_mixin_last",
            "generic_mixin",
            "pydantic_mixin_first",
            "pydantic_mixin_last",
        ],
    )
    def test_skips_mixins(self, parse_arg, remove_repeats, bases):
        get_forms(build_request(*bases))
        assert parse_arg.call_args_list == [call(Ok, {}), call(NotFound, {})]

    def test_skips_bases_with_nothing_filled_in(self, parse_arg, remove_repeats):
        s, e = GitHubRequestForm.__pydantic_generic_metadata__["parameters"]
        get_forms(build_request(GitHubRequestForm))
        assert parse_arg.call_args_list == [call(s, {}), call(e | GitHubError, {})]

    def test_parses_each_slot_with_empty_map_first(self, parse_arg, remove_repeats):
        get_forms(build_request(RequestForm[Ok, NotFound]))
        assert parse_arg.call_args_list == [call(Ok, {}), call(NotFound, {})]

    def test_parses_never_for_left_out_error_slot(self, parse_arg, remove_repeats):
        get_forms(build_request(RequestForm[Ok]))
        assert parse_arg.call_args_list == [call(Ok, {}), call(Never, {})]

    def test_parses_parametrised_request_form_passed_directly(self, parse_arg, remove_repeats):
        get_forms(RequestForm[Ok, NotFound])
        assert parse_arg.call_args_list == [call(Ok, {}), call(NotFound, {})]

    def test_returns_each_slot_with_repeats_removed(self, parse_arg, remove_repeats):
        remove_repeats.side_effect = ["success", "error"]
        assert get_forms(build_request(RequestForm[Ok, NotFound])) == ("success", "error")

    def test_removes_repeats_from_each_slot(self, parse_arg, remove_repeats):
        get_forms(build_request(RequestForm[Ok, NotFound]))
        assert remove_repeats.call_args_list == [call((Ok,)), call((NotFound,))]

    def test_removes_repeats_only_at_request_form(self, parse_arg, remove_repeats):
        get_forms(build_request(IssuesRequestForm[Ok, NotFound]))
        assert remove_repeats.call_count == 2

    def test_maps_next_layer_parameters_to_parsed_slots(self, parse_arg, remove_repeats):
        s, e = GitHubRequestForm.__pydantic_generic_metadata__["parameters"]
        param_map = {s: (Ok,), e: (NotFound,)}
        get_forms(build_request(GitHubRequestForm[Ok, NotFound]))
        assert parse_arg.call_args_list[2:] == [
            call(s, param_map),
            call(e | GitHubError, param_map),
        ]

    def test_replaces_map_at_each_layer(self, parse_arg, remove_repeats):
        issues_s, issues_e = IssuesRequestForm.__pydantic_generic_metadata__["parameters"]
        github_s, github_e = GitHubRequestForm.__pydantic_generic_metadata__["parameters"]
        get_forms(build_request(IssuesRequestForm[Ok, NotFound]))
        assert parse_arg.call_args_list[-1] == call(
            github_e | GitHubError,
            {github_s: (issues_s,), github_e: (issues_e | IssuesDisabled,)},
        )

    def test_drops_lower_layer_parameters_with_the_same_names(self, parse_arg, remove_repeats):
        issues_s, _ = IssuesRequestForm.__pydantic_generic_metadata__["parameters"]
        get_forms(build_request(IssuesRequestForm[Ok, NotFound]))
        assert issues_s not in parse_arg.call_args_list[-1].args[1]

    def test_leaves_earlier_maps_unchanged(self, parse_arg, remove_repeats):
        get_forms(build_request(IssuesRequestForm[Ok, NotFound]))
        assert parse_arg.call_args_list[0] == call(Ok, {})

    def test_maps_base_with_one_parameter(self, parse_arg, remove_repeats):
        (e,) = OkRequestForm.__pydantic_generic_metadata__["parameters"]
        get_forms(build_request(OkRequestForm[NotFound]))
        assert parse_arg.call_args_list[-1] == call(e | GitHubError, {e: (NotFound,)})

    def test_raises_when_parameters_and_args_differ_in_length(
        self, mocker, parse_arg, remove_repeats
    ):
        request_class = build_request(GitHubRequestForm[Ok, NotFound])
        mocker.patch.dict(
            GitHubRequestForm.__pydantic_generic_metadata__,
            {"parameters": GitHubRequestForm.__pydantic_generic_metadata__["parameters"][:1]},
        )
        with pytest.raises(ValueError):
            get_forms(request_class)

    def test_propagates_parse_error(self, parse_arg, remove_repeats):
        parse_arg.side_effect = TypeError("left unfilled")
        with pytest.raises(TypeError, match="left unfilled"):
            get_forms(build_request(RequestForm[Ok, NotFound]))

    @pytest.mark.parametrize(
        ("request_class", "name"),
        [(build_request(RequestForm), "Request"), (RequestForm, "RequestForm")],
        ids=["bare_request_form_subclass", "request_form_itself"],
    )
    def test_raises_without_filled_request_form(
        self, parse_arg, remove_repeats, request_class, name
    ):
        with pytest.raises(TypeError, match=f"^{name} must subclass RequestForm"):
            get_forms(request_class)

    @pytest.mark.parametrize(
        "request_class",
        [build_request(RequestForm), RequestForm],
        ids=["bare_request_form_subclass", "request_form_itself"],
    )
    def test_parses_nothing_without_filled_request_form(
        self, parse_arg, remove_repeats, request_class
    ):
        with suppress(TypeError):
            get_forms(request_class)
        parse_arg.assert_not_called()


class TestParseArg:
    @pytest.fixture(autouse=True)
    def unpack_union(self, mocker):
        return mocker.patch(
            "call_contract.forms.read._unpack_union",
            side_effect=lambda arg: () if arg is Never else (arg,),
        )

    @pytest.fixture(autouse=True)
    def resolve(self, mocker):
        return mocker.patch(
            "call_contract.forms.read._resolve_missing_placeholders",
            side_effect=lambda entry, param_map, defaults_seen: entry,
        )

    @pytest.fixture
    def recursion(self, mocker):
        return mocker.patch("call_contract.forms.read._parse_arg", wraps=_parse_arg)

    def test_unpacks_arg(self, unpack_union):
        _parse_arg(Ok, {})
        unpack_union.assert_called_once_with(Ok)

    def test_returns_empty_when_arg_has_no_members(self, unpack_union):
        unpack_union.side_effect = None
        unpack_union.return_value = ()
        assert _parse_arg(Never, {}) == ()

    @pytest.mark.parametrize("forms", [(Ok,), (Ok, Pending)], ids=["one_form", "several_forms"])
    def test_adds_forms_mapped_to_type_parameter(self, forms):
        assert _parse_arg(T, {T: forms}) == forms

    def test_adds_nothing_for_type_parameter_mapped_to_no_forms(self):
        assert _parse_arg(T, {T: ()}) == ()

    def test_adds_mapped_forms_each_time_type_parameter_is_listed(self, unpack_union):
        unpack_union.side_effect = None
        unpack_union.return_value = (T, T)
        assert _parse_arg(object(), {T: (Ok,)}) == (Ok, Ok)

    def test_ignores_lookalike_type_parameter_in_map(self):
        with pytest.raises(TypeError, match="Type parameter T is left unfilled"):
            _parse_arg(T, {T_LOOKALIKE: (Ok,)})

    def test_prefers_mapped_forms_over_default(self):
        assert _parse_arg(D, {D: (Pending,)}) == (Pending,)

    def test_does_not_follow_default_of_mapped_type_parameter(self, recursion):
        _parse_arg(D, {D: (Pending,)})
        recursion.assert_not_called()

    def test_prefers_mapped_forms_over_loop_check(self):
        assert _parse_arg(D, {D: (Pending,)}, frozenset({D})) == (Pending,)

    def test_raises_when_default_already_being_followed(self):
        with pytest.raises(TypeError, match="type parameter D leads back to itself"):
            _parse_arg(D, {}, frozenset({D}))

    def test_ignores_lookalike_type_parameter_being_followed(self):
        assert _parse_arg(D, {}, frozenset({D_LOOKALIKE})) == (Ok,)

    @pytest.mark.parametrize(
        "type_parameter",
        [SELF_LOOP, TWO_STEP_LOOP, THREE_STEP_LOOP],
        ids=["self", "two_steps", "three_steps"],
    )
    def test_raises_on_default_loop(self, type_parameter):
        with pytest.raises(TypeError, match="leads back to itself"):
            _parse_arg(type_parameter, {})

    def test_follows_default_marking_type_parameter_as_followed(self, recursion):
        _parse_arg(D, {})
        recursion.assert_called_once_with(Ok, {}, frozenset({D}))

    def test_keeps_type_parameters_already_followed(self, recursion):
        _parse_arg(D, {}, frozenset({U}))
        recursion.assert_called_once_with(Ok, {}, frozenset({U, D}))

    def test_adds_forms_from_default(self):
        assert _parse_arg(D, {}) == (Ok,)

    def test_follows_each_default_in_a_slot_separately(self, unpack_union, recursion):
        slot = object()
        unpack_union.side_effect = lambda arg: (
            (FIRST_DEFAULT, SECOND_DEFAULT) if arg is slot else (arg,)
        )
        _parse_arg(slot, {})
        assert recursion.call_args_list == [
            call(Ok, {}, frozenset({FIRST_DEFAULT})),
            call(NotFound, {}, frozenset({SECOND_DEFAULT})),
        ]

    @pytest.mark.parametrize(
        "type_parameter",
        [TWO_STEP_CHAIN_END, THREE_STEP_CHAIN_END],
        ids=["two_steps", "three_steps"],
    )
    def test_follows_default_chain_to_its_form(self, type_parameter):
        assert _parse_arg(type_parameter, {}) == (Ok,)

    def test_adds_nothing_for_never_default(self):
        assert _parse_arg(NEVER_DEFAULT, {}) == ()

    def test_propagates_error_reading_default(self, mocker):
        type_parameter = mocker.Mock(spec=TypeVar)
        type_parameter.has_default.return_value = True
        type(type_parameter).__default__ = mocker.PropertyMock(side_effect=NameError("Missing"))
        with pytest.raises(NameError, match="Missing"):
            _parse_arg(type_parameter, {})

    def test_leaves_param_map_unchanged(self):
        param_map = dict[TypeVar, tuple[object, ...]]({T: (Ok,)})
        _parse_arg(D, param_map)
        assert param_map == {T: (Ok,)}

    def test_raises_when_type_parameter_unfilled_without_default(self):
        with pytest.raises(TypeError, match="Type parameter T is left unfilled"):
            _parse_arg(T, {})

    def test_resolves_entries_that_are_not_type_parameters(self, resolve):
        param_map = dict[TypeVar, tuple[object, ...]]({T: (Ok,)})
        defaults_seen = frozenset({U})
        _parse_arg(SearchResults[T], param_map, defaults_seen)
        resolve.assert_called_once_with(SearchResults[T], param_map, defaults_seen)

    @pytest.mark.parametrize(
        "resolved", [SearchResults[Issue], (Ok, Pending)], ids=["form", "tuple"]
    )
    def test_adds_resolved_entry_as_one_item(self, resolve, resolved):
        resolve.side_effect = None
        resolve.return_value = resolved
        assert _parse_arg(SearchResults[T], {}) == (resolved,)

    def test_propagates_resolve_error(self, resolve):
        resolve.side_effect = PydanticSchemaGenerationError("cannot build")
        with pytest.raises(PydanticSchemaGenerationError, match="cannot build"):
            _parse_arg(SearchResults[T], {})

    def test_keeps_entries_in_order(self, unpack_union):
        unpack_union.side_effect = None
        unpack_union.return_value = (Ok, T, NotFound)
        assert _parse_arg(object(), {T: (Pending, TimeOut)}) == (Ok, Pending, TimeOut, NotFound)


class TestRemoveRepeats:
    @pytest.mark.parametrize(
        ("forms", "expected"),
        [
            ((), ()),
            ((Ok,), (Ok,)),
            ((Ok, Pending), (Ok, Pending)),
            ((Ok, Ok, Pending), (Ok, Pending)),
            ((Ok, Pending, Ok), (Ok, Pending)),
            ((Ok, Pending, Ok, NotFound, Pending), (Ok, Pending, NotFound)),
            ((Ok, Ok, Ok), (Ok,)),
        ],
        ids=[
            "empty",
            "one",
            "no_repeats",
            "repeat_next_to_first",
            "repeat_further_on",
            "several_repeats",
            "all_the_same",
        ],
    )
    def test_keeps_first_place_of_each_form(self, forms, expected):
        assert _remove_repeats(forms) == expected

    def test_treats_equal_objects_as_repeats(self):
        assert len(_remove_repeats((list[Ok], list[Ok]))) == 1

    def test_keeps_first_of_equal_objects(self):
        first = list[Ok]
        assert _remove_repeats((first, list[Ok]))[0] is first

    def test_treats_unions_in_either_order_as_repeats(self):
        assert len(_remove_repeats((Ok | Pending, Pending | Ok))) == 1

    def test_keeps_unhashable_form(self):
        form = Annotated[Ok, {"x": 1}]
        assert _remove_repeats((form,)) == (form,)

    def test_removes_repeated_unhashable_form(self):
        assert len(_remove_repeats((Annotated[Ok, {"x": 1}], Annotated[Ok, {"x": 1}]))) == 1


class TestResolveMissingPlaceholders:
    @pytest.mark.parametrize(
        "entry",
        [
            list[Ok],
            Annotated[Ok, 1],
            Literal["x"],
            None,
            "Ok",
            int,
            PlainMixin,
            GenericMixin,
            Any,
            Ok,
            SearchResults[Issue],
            BaseModel,
        ],
        ids=[
            "list",
            "annotated",
            "literal",
            "none",
            "string",
            "builtin_class",
            "plain_class",
            "non_pydantic_generic",
            "any",
            "form",
            "filled_generic_form",
            "base_model",
        ],
    )
    def test_returns_entry_without_placeholders_unchanged(self, parse_arg, entry):
        assert _resolve_missing_placeholders(entry, {}, frozenset()) is entry

    @pytest.mark.parametrize(
        "entry",
        [list[Ok], "Ok", int, Ok, SearchResults[Issue]],
        ids=["list", "string", "builtin_class", "form", "filled_generic_form"],
    )
    def test_parses_nothing_for_entry_without_placeholders(self, parse_arg, entry):
        _resolve_missing_placeholders(entry, {}, frozenset())
        parse_arg.assert_not_called()

    def test_parses_placeholder_with_map_and_defaults_seen(self, parse_arg):
        param_map = dict[TypeVar, tuple[object, ...]]({T: (Issue,)})
        defaults_seen = frozenset({U})
        _resolve_missing_placeholders(SearchResults[T], param_map, defaults_seen)
        parse_arg.assert_called_once_with(T, param_map, defaults_seen)

    def test_parses_only_placeholders_left(self, parse_arg):
        parse_arg.side_effect = None
        parse_arg.return_value = (User,)
        _resolve_missing_placeholders(Pair[Issue, T], {}, frozenset())
        parse_arg.assert_called_once_with(T, {}, frozenset())

    def test_parses_each_placeholder_in_order(self, parse_arg):
        parse_arg.side_effect = None
        parse_arg.return_value = (Issue,)
        _resolve_missing_placeholders(Pair[T, U], {}, frozenset())
        assert parse_arg.call_args_list == [call(T, {}, frozenset()), call(U, {}, frozenset())]

    def test_parses_own_placeholder_of_bare_generic_form(self, parse_arg):
        parse_arg.side_effect = None
        parse_arg.return_value = (Issue,)
        _resolve_missing_placeholders(SearchResults, {}, frozenset())
        parse_arg.assert_called_once_with(SearchResults.__type_params__[0], {}, frozenset())

    def test_propagates_parse_error(self, parse_arg):
        parse_arg.side_effect = TypeError("left unfilled")
        with pytest.raises(TypeError, match="left unfilled"):
            _resolve_missing_placeholders(SearchResults[T], {}, frozenset())

    @pytest.mark.parametrize(
        ("entry", "parsed", "expected"),
        [
            (Opt[T], [()], Opt[Never]),
            (SearchResults[T], [(Issue,)], SearchResults[Issue]),
            (SearchResults[T], [(Issue, User)], SearchResults[Issue | User]),
            (Pair[T, U], [(Issue,), (User,)], Pair[Issue, User]),
            (Pair[T, U], [(), (User,)], Pair[Never, User]),
            (Pair[Issue, T], [(User,)], Pair[Issue, User]),
            (Pages[T], [(Issue,)], Pages[Issue]),
            (Paginated[T], [(int,)], Paginated[int]),
        ],
        ids=[
            "no_forms_where_never_fits",
            "one_form",
            "several_forms",
            "two_placeholders",
            "no_forms_then_one_form",
            "partly_filled",
            "nested",
            "pydantic_model_that_is_not_a_form",
        ],
    )
    def test_fills_placeholders(self, parse_arg, entry, parsed, expected):
        parse_arg.side_effect = parsed
        assert _resolve_missing_placeholders(entry, {}, frozenset()) is expected

    def test_propagates_pydantic_error_where_never_does_not_fit(self, parse_arg):
        parse_arg.side_effect = None
        parse_arg.return_value = ()
        with pytest.raises(PydanticSchemaGenerationError):
            _resolve_missing_placeholders(SearchResults[T], {}, frozenset())


class TestUnpackUnion:
    def test_returns_single_form(self):
        assert _unpack_union(Ok) == (Ok,)

    @pytest.mark.parametrize("target", [Never, NoReturn], ids=["never", "no_return"])
    def test_returns_nothing_for_no_possible_value(self, target):
        assert _unpack_union(target) == ()

    @pytest.mark.parametrize(
        ("target", "expected"),
        [
            (Ok | Pending, (Ok, Pending)),
            ((Ok | Pending) | NotFound, (Ok, Pending, NotFound)),
            (NotFound | Never, (NotFound,)),
            (NotFound | NoReturn, (NotFound,)),
            (T | NotFound, (T, NotFound)),
            (Ok | None, (Ok, type(None))),
        ],
        ids=[
            "two_forms",
            "nested_union",
            "with_never",
            "with_no_return",
            "with_type_parameter",
            "with_none",
        ],
    )
    def test_returns_union_members_in_order(self, target, expected):
        assert _unpack_union(target) == expected

    def test_returns_lone_type_parameter(self):
        assert _unpack_union(T) == (T,)

    @pytest.mark.parametrize(
        "target",
        [
            list[Ok],
            Annotated[Ok, 1],
            Literal["a", "b"],
            SearchResults[T],
            type[Ok],
            "Ok",
            Any,
            None,
        ],
        ids=[
            "list",
            "annotated",
            "literal",
            "generic_form",
            "type_of",
            "string",
            "any",
            "none",
        ],
    )
    def test_keeps_non_union_whole(self, target):
        assert _unpack_union(target) == (target,)
