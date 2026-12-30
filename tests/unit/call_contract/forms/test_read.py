from math import nan
from types import NoneType
from typing import Annotated, Any, Literal, Never, NoReturn, TypeAliasType, TypeVar, get_args
from unittest.mock import ANY, call

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError

from call_contract.exceptions import ContractError
from call_contract.forms import RequestForm, SuccessForm
from call_contract.forms.read import (
    _fill_generic_form,
    _parse_alias,
    _parse_arg,
    _remove_repeats,
    _unpack_union,
    get_forms,
)
from tests.helpers import (
    ALIAS_PARAMETER,
    FORM_INSIDE_ITSELF,
    AllDefaultsAlias,
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    GenericClass,
    GenericForm,
    GenericFormSubclass,
    GenericModel,
    OneParameterAlias,
    OptionalFieldForm,
    OtherForms,
    PlainAlias,
    PlainClass,
    ReorderedParametersRequestForm,
    SecondError,
    SecondItem,
    SecondSharedError,
    SecondSuccess,
    SelfContainingForm,
    SharedError,
    SharedErrorRequestForm,
    ThirdError,
    ThreeParameterForm,
    TwoParameterAlias,
    TwoParameterForm,
    TwoSharedErrorsRequestForm,
    build_request,
)
from tests.unit.call_contract.forms.helpers import (
    ALIAS_DEFAULT,
    DEFAULT_ALIAS_PARAMETER,
    EARLIER_PARAMETER,
    EARLIER_PARAMETER_DEFAULT,
    ERROR_DEFAULT,
    ERROR_PARAMETER,
    FIRST_ALIAS_PARAMETER,
    NEVER_DEFAULT,
    NONE_DEFAULT,
    OTHER_D,
    OTHER_T,
    SECOND_ALIAS_PARAMETER,
    SELF_LOOP,
    SUCCESS_PARAMETER,
    THREE_STEP_CHAIN_END,
    THREE_STEP_LOOP,
    TWO_STEP_LOOP,
    UNION_DEFAULT,
    D,
    FormEqualToOtherClasses,
    FormWithInheritedParameter,
    MixinRequestForm,
    OtherAliases,
    OtherClasses,
    OtherRequestForms,
    T,
    U,
    fill_alias,
)

pytestmark = pytest.mark.unit


@pytest.fixture
def parse_arg(mocker):
    return mocker.patch(
        "call_contract.forms.read._parse_arg", side_effect=lambda arg, *rest: (arg,)
    )


class TestGetForms:
    @pytest.fixture
    def remove_repeats(self, mocker):
        return mocker.patch("call_contract.forms.read._remove_repeats")

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "slots"),
        [
            (RequestForm[FirstSuccess, FirstError], [FirstSuccess, FirstError]),
            (
                build_request(PlainClass, RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
            ),
            (
                build_request(OtherClasses.RequestForm, RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
            ),
            (
                build_request(GenericClass[int], RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
            ),
            (
                build_request(GenericModel[int], RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
            ),
            (
                build_request(RequestForm[FirstSuccess, FirstError], GenericModel[int]),
                [FirstSuccess, FirstError],
            ),
            (
                build_request(SharedErrorRequestForm),
                [SUCCESS_PARAMETER, ERROR_PARAMETER | SharedError],
            ),
            (
                build_request(build_request(build_request(SharedErrorRequestForm))),
                [SUCCESS_PARAMETER, ERROR_PARAMETER | SharedError],
            ),
            (build_request(RequestForm[FirstSuccess, FirstError]), [FirstSuccess, FirstError]),
            (
                build_request(RequestForm[FirstSuccess | SecondSuccess, FirstError | SecondError]),
                [FirstSuccess | SecondSuccess, FirstError | SecondError],
            ),
            (
                build_request(RequestForm[PlainAlias, OneParameterAlias[FirstError]]),
                [PlainAlias, OneParameterAlias[FirstError]],
            ),
            (build_request(RequestForm[FirstSuccess, FirstSuccess]), [FirstSuccess, FirstSuccess]),
            (build_request(RequestForm[None, list[FirstError]]), [None, list[FirstError]]),
            (
                build_request(RequestForm[(FirstSuccess, SecondSuccess), "FirstError"]),
                [(FirstSuccess, SecondSuccess), "FirstError"],
            ),
            (
                build_request(
                    RequestForm[Annotated[FirstSuccess, {"x": 1}], Annotated[FirstError, {"x": 1}]]
                ),
                [Annotated[FirstSuccess, {"x": 1}], Annotated[FirstError, {"x": 1}]],
            ),
            (build_request(RequestForm[FirstSuccess]), [FirstSuccess, Never]),
        ],
        ids=[
            "request_form_passed_directly",
            "plain_class_base",
            "plain_class_base_with_same_name_as_request_form",
            "generic_class_base",
            "pydantic_class_base",
            "pydantic_class_base_after_request_form",
            "one_base_without_brackets",
            "several_bases_without_brackets",
            "one_form_each",
            "several_forms_each",
            "type_aliases",
            "same_form_in_both_slots",
            "values_that_are_not_forms",
            "tuple_and_string",
            "unhashable_values",
            "error_slot_left_out",
        ],
    )
    def test_calls_parse_arg_only_on_request_form_slots_in_order_with_empty_map(
        self, parse_arg, remove_repeats, request_class, slots
    ):
        get_forms(request_class)
        assert parse_arg.call_args_list == [call(slot, {}) for slot in slots]

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("index", "members"),
        [(1, (SecondError, FirstError)), (3, (ERROR_PARAMETER, SharedError))],
        ids=["request_base_slot", "request_form_slot"],
    )
    def test_calls_parse_arg_on_unions_with_members_in_order_written(
        self, parse_arg, remove_repeats, index, members
    ):
        """Unions are equal in any order, so comparing whole calls would miss a changed order."""
        get_forms(build_request(SharedErrorRequestForm[FirstSuccess, SecondError | FirstError]))
        assert get_args(parse_arg.call_args_list[index].args[0]) == members

    @pytest.mark.parametrize(
        ("parsed", "error", "message"),
        [
            ([ContractError("left unfilled")], ContractError, "left unfilled"),
            ([(FirstSuccess,), ContractError("left unfilled")], ContractError, "left unfilled"),
            ([NameError("Missing")], NameError, "Missing"),
            (
                [PydanticSchemaGenerationError("cannot build")],
                PydanticSchemaGenerationError,
                "cannot build",
            ),
        ],
        ids=[
            "contract_error_from_success_slot",
            "contract_error_from_error_slot",
            "name_error",
            "pydantic_error",
        ],
    )
    def test_propagates_error_from_parse_arg(self, parse_arg, parsed, error, message):
        parse_arg.side_effect = parsed
        with pytest.raises(error, match=message):
            get_forms(build_request(RequestForm[FirstSuccess, FirstError]))

    @pytest.mark.doc_example
    def test_calls_remove_repeats_on_last_layer_when_earlier_slot_has_no_forms(
        self, parse_arg, remove_repeats
    ):
        """A base filled with Never still gives the forms it lists itself."""
        parse_arg.side_effect = [(), (FirstSuccess,), (SharedError,)]
        get_forms(build_request(FixedSuccessRequestForm[Never]))
        assert remove_repeats.call_args_list == [call((FirstSuccess,)), call((SharedError,))]

    @pytest.mark.doc_example
    def test_calls_remove_repeats_only_on_last_layer_slots(self, parse_arg, remove_repeats):
        """A later layer can repeat a form, so removing repeats any earlier would miss some."""
        get_forms(build_request(TwoSharedErrorsRequestForm[FirstSuccess, FirstError]))
        assert remove_repeats.call_args_list == [
            call((SUCCESS_PARAMETER,)),
            call((ERROR_PARAMETER | SharedError,)),
        ]

    @pytest.mark.parametrize(
        ("success_forms", "error_forms"),
        [
            ((), ()),
            ((FirstSuccess,), (FirstError,)),
            ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
            ((FirstSuccess,), (FirstSuccess,)),
        ],
        ids=["no_forms", "one_form_each", "several_forms_each", "same_form_in_both_slots"],
    )
    def test_calls_remove_repeats_on_each_parsed_slot(
        self, parse_arg, remove_repeats, success_forms, error_forms
    ):
        """Each slot holds Never to show that only what _parse_arg returned is passed on."""
        parse_arg.side_effect = [success_forms, error_forms]
        get_forms(build_request(RequestForm[FirstSuccess | Never, FirstError | Never]))
        assert remove_repeats.call_args_list == [call(success_forms), call(error_forms)]

    @pytest.mark.parametrize(
        "results", [((), ()), ("success", "error")], ids=["no_forms", "one_value_each"]
    )
    def test_returns_remove_repeats_result_for_each_slot(self, parse_arg, remove_repeats, results):
        remove_repeats.side_effect = results
        assert get_forms(build_request(RequestForm[FirstSuccess, FirstError])) == results

    @pytest.mark.doc_example
    def test_calls_parse_arg_on_last_layer_with_only_the_latest_map(
        self, parse_arg, remove_repeats
    ):
        """Each base uses only its own type parameters, so older layers' maps are not needed."""
        first_layer_s, first_layer_e = TwoSharedErrorsRequestForm.__pydantic_generic_metadata__[
            "parameters"
        ]
        get_forms(build_request(TwoSharedErrorsRequestForm[FirstSuccess, FirstError]))
        assert parse_arg.call_args_list[-1] == call(
            ERROR_PARAMETER | SharedError,
            {
                SUCCESS_PARAMETER: (first_layer_s,),
                ERROR_PARAMETER: (first_layer_e | SecondSharedError,),
            },
        )

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("success_forms", "error_forms"),
        [
            ((), ()),
            ((FirstSuccess,), (FirstError,)),
            ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
            ((Annotated[FirstSuccess, {"x": 1}],), (Annotated[FirstError, {"x": 1}],)),
        ],
        ids=["no_forms", "one_form_each", "several_forms_each", "unhashable_values"],
    )
    def test_calls_parse_arg_on_next_layer_with_map_of_parsed_slots(
        self, parse_arg, remove_repeats, success_forms, error_forms
    ):
        param_map = {SUCCESS_PARAMETER: success_forms, ERROR_PARAMETER: error_forms}
        parse_arg.side_effect = [success_forms, error_forms, (), ()]
        get_forms(build_request(SharedErrorRequestForm[FirstSuccess, FirstError]))
        assert parse_arg.call_args_list[2:] == [
            call(SUCCESS_PARAMETER, param_map),
            call(ERROR_PARAMETER | SharedError, param_map),
        ]

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_base", "values"),
        [
            (FixedSuccessRequestForm, (FirstError,)),
            (ReorderedParametersRequestForm, (FirstError, int, FirstSuccess)),
            (MixinRequestForm, (FirstSuccess, FirstError)),
            (OtherRequestForms.RequestForm, (FirstSuccess, FirstError)),
        ],
        ids=[
            "one_parameter",
            "reordered_parameters",
            "with_plain_class_base",
            "same_name_as_request_form",
        ],
    )
    def test_calls_parse_arg_with_map_of_every_parameter_of_request_base(
        self, parse_arg, remove_repeats, request_base, values
    ):
        """A request base can have any type parameters in any order, not just success then error."""
        parameters = request_base.__type_params__
        get_forms(build_request(request_base[values]))
        parse_arg.assert_called_with(
            ANY, {parameter: (value,) for parameter, value in zip(parameters, values, strict=True)}
        )

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "name"),
        [(build_request(RequestForm), "Request"), (RequestForm, "RequestForm")],
        ids=["bare_request_form_subclass", "request_form_itself"],
    )
    def test_raises_contract_error_without_filled_request_form(self, request_class, name):
        message = rf"^{name} must subclass RequestForm\[\.\.\.\] with its forms filled in"
        with pytest.raises(ContractError, match=message):
            get_forms(request_class)


class TestFillGenericForm:
    @pytest.fixture(
        params=[
            list[FirstSuccess],
            list[T],
            GenericClass[T],
            Annotated[FirstSuccess, {"x": 1}],
            Literal["x"],
            None,
            "FirstSuccess",
            (GenericForm[T], SecondSuccess),
            BaseModel,
            NoneType,
            int,
            PlainClass,
            GenericClass,
            Any,
            FirstSuccess,
            GenericForm[FirstItem],
            OptionalFieldForm[NoneType],
            GenericForm[PlainAlias],
            FORM_INSIDE_ITSELF,
        ],
        ids=[
            "list",
            "list_of_type_parameter",
            "non_pydantic_generic_of_type_parameter",
            "unhashable_annotated",
            "literal",
            "none",
            "string",
            "tuple",
            "base_model",
            "none_type",
            "builtin_class",
            "plain_class",
            "non_pydantic_generic",
            "any",
            "form",
            "filled_generic_form",
            "generic_form_filled_with_none_type",
            "generic_form_filled_with_type_alias",
            "generic_form_filled_with_type_alias_that_names_itself",
        ],
    )
    def unfillable_entry(self, request):
        return request.param

    def test_does_not_call_parse_arg_when_nothing_to_fill(self, parse_arg, unfillable_entry):
        _fill_generic_form(unfillable_entry, {}, frozenset())
        parse_arg.assert_not_called()

    @pytest.mark.doc_example
    def test_returns_same_entry_when_nothing_to_fill(self, unfillable_entry):
        assert _fill_generic_form(unfillable_entry, {}, frozenset()) is unfillable_entry

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("entry", "type_parameters"),
        [
            (GenericForm[T], [T]),
            (TwoParameterForm[FirstItem, T], [T]),
            (TwoParameterForm[T, U], [T, U]),
            (TwoParameterForm[U, T], [U, T]),
            (GenericForm, [*GenericForm.__type_params__]),
        ],
        ids=["one", "partly_filled", "two", "two_in_reverse", "without_brackets"],
    )
    def test_calls_parse_arg_on_each_type_parameter_left_in_order_with_map_and_already_seen(
        self, parse_arg, entry, type_parameters
    ):
        param_map = {T: (FirstItem,)}
        already_seen = frozenset({U})
        parse_arg.side_effect = [(FirstItem,), (SecondItem,)]
        _fill_generic_form(entry, param_map, already_seen)
        assert parse_arg.call_args_list == [
            call(type_parameter, param_map, already_seen) for type_parameter in type_parameters
        ]

    def test_leaves_param_map_unchanged(self, parse_arg):
        """The caller uses the same map for its other entries, so a change would affect them."""
        param_map = {T: (FirstItem,)}
        _fill_generic_form(TwoParameterForm[T, U], param_map, frozenset())
        assert param_map == {T: (FirstItem,)}

    def test_propagates_error_from_parse_arg(self, parse_arg):
        parse_arg.side_effect = ContractError("left unfilled")
        with pytest.raises(ContractError, match="left unfilled"):
            _fill_generic_form(GenericForm[T], {}, frozenset())

    @pytest.mark.doc_example
    def test_propagates_pydantic_error_where_never_does_not_fit(self, parse_arg):
        """No values means T becomes Never, and pydantic cannot build a list[Never] field."""
        parse_arg.side_effect = [()]
        with pytest.raises(PydanticSchemaGenerationError, match="typing.Never"):
            _fill_generic_form(GenericForm[T], {}, frozenset())

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("entry", "parsed", "expected"),
        [
            (
                FormEqualToOtherClasses[T],
                [(FirstItem,)],
                FormEqualToOtherClasses[FirstItem],
            ),
            (
                FormWithInheritedParameter,
                [(FirstItem,)],
                FormWithInheritedParameter[FirstItem],
            ),
            (
                TwoParameterForm[T, U],
                [(FirstItem,), (SecondItem,)],
                TwoParameterForm[FirstItem, SecondItem],
            ),
            (
                ThreeParameterForm[T, U, D],
                [(FirstItem,), (SecondItem,), (int,)],
                ThreeParameterForm[FirstItem, SecondItem, int],
            ),
            (TwoParameterForm[T, T], [(FirstItem,)], TwoParameterForm[FirstItem, FirstItem]),
            (OptionalFieldForm[T], [()], OptionalFieldForm[Never]),
            (TwoParameterForm[T, U], [(), (SecondItem,)], TwoParameterForm[Never, SecondItem]),
            (TwoParameterForm[T, U], [(FirstItem,), ()], TwoParameterForm[FirstItem, Never]),
            (GenericForm[T], [(FirstItem,)], GenericForm[FirstItem]),
            (OptionalFieldForm[T], [("FirstItem",)], OptionalFieldForm["FirstItem"]),
            (OptionalFieldForm[T], [(None,)], OptionalFieldForm[None]),
            (GenericForm[list[T]], [(None,)], GenericForm[list[None]]),
            (GenericForm[T], [(FirstItem, SecondItem)], GenericForm[FirstItem | SecondItem]),
            (
                GenericForm[T],
                [(FirstItem, SecondItem, int)],
                GenericForm[FirstItem | SecondItem | int],
            ),
            (GenericForm[T], [(FirstItem, FirstItem)], GenericForm[FirstItem]),
            (GenericForm[T], [(FirstItem, NoneType)], GenericForm[FirstItem | None]),
            (GenericForm, [(FirstItem,)], GenericForm[FirstItem]),
            (GenericFormSubclass, [(FirstItem,)], GenericFormSubclass[FirstItem]),
            (
                TwoParameterForm[FirstItem, T],
                [(SecondItem,)],
                TwoParameterForm[FirstItem, SecondItem],
            ),
            (
                ThreeParameterForm[T, int, U],
                [(FirstItem,), (SecondItem,)],
                ThreeParameterForm[FirstItem, int, SecondItem],
            ),
            (
                TwoParameterForm[PlainAlias, T],
                [(FirstItem,)],
                TwoParameterForm[PlainAlias, FirstItem],
            ),
            (GenericForm[list[T]], [(FirstItem,)], GenericForm[list[FirstItem]]),
            (
                GenericForm[OptionalFieldForm[T]],
                [(FirstItem,)],
                GenericForm[OptionalFieldForm[FirstItem]],
            ),
            (GenericForm[T | SecondItem], [(FirstItem,)], GenericForm[FirstItem | SecondItem]),
            (
                GenericForm[OneParameterAlias[T]],
                [(FirstItem,)],
                GenericForm[OneParameterAlias[FirstItem]],
            ),
            (SelfContainingForm[T], [(FirstItem,)], SelfContainingForm[FirstItem]),
            (GenericModel[T], [(int,)], GenericModel[int]),
            (OptionalFieldForm[T], [(NoneType,)], OptionalFieldForm[None]),
            (
                OptionalFieldForm[T],
                [(FormEqualToOtherClasses[int],)],
                OptionalFieldForm[FormEqualToOtherClasses[int]],
            ),
            (TwoParameterForm[NoneType, T], [(FirstItem,)], TwoParameterForm[None, FirstItem]),
            (OptionalFieldForm[T | None], [(None,)], OptionalFieldForm[None]),
            (
                TwoParameterForm[T, U | None],
                [(FirstItem,), (None,)],
                TwoParameterForm[FirstItem, None],
            ),
            (OptionalFieldForm[T | None], [()], OptionalFieldForm[None]),
            (
                OptionalFieldForm[list[T | None]],
                [(FirstItem,)],
                OptionalFieldForm[list[FirstItem | None]],
            ),
            (OptionalFieldForm[list[T | None]], [(None,)], OptionalFieldForm[list[NoneType]]),
            (OptionalFieldForm[list[T | None]], [()], OptionalFieldForm[list[NoneType]]),
            (OptionalFieldForm[list[T]], [(NoneType,)], OptionalFieldForm[list[NoneType]]),
            (
                OptionalFieldForm[OptionalFieldForm[T | None]],
                [(None,)],
                OptionalFieldForm[OptionalFieldForm[NoneType]],
            ),
        ],
        ids=[
            "form_equal_to_base_model",
            "inherited_type_parameter",
            "two_type_parameters",
            "three_type_parameters",
            "same_type_parameter_twice",
            "no_values_where_never_fits",
            "no_values_then_one_value",
            "one_value_then_no_values",
            "one_value",
            "string_value",
            "none_value",
            "none_value_inside_list",
            "two_values",
            "three_values",
            "same_value_twice",
            "one_value_and_none",
            "without_brackets",
            "subclass_without_brackets",
            "partly_filled",
            "partly_filled_in_the_middle",
            "partly_filled_with_type_alias",
            "type_parameter_inside_list",
            "type_parameter_inside_generic_form",
            "type_parameter_inside_union",
            "type_parameter_inside_type_alias",
            "form_that_contains_itself",
            "pydantic_model_that_is_not_a_form",
            "none_type_value",
            "value_equal_to_none_type",
            "none_type_already_filled_in",
            "none_value_inside_union_with_none",
            "none_value_inside_union_after_other_value",
            "no_values_inside_union_with_none",
            "one_value_inside_list_of_union_with_none",
            "none_value_in_union_inside_list_becomes_none_type",
            "no_values_in_union_inside_list_becomes_none_type",
            "none_type_value_inside_list_kept",
            "none_value_in_union_inside_generic_form_becomes_none_type",
        ],
    )
    def test_returns_exact_class_for_parsed_values(self, parse_arg, entry, parsed, expected):
        """pydantic keeps one class for each way a form is filled, so it must be that exact one."""
        parse_arg.side_effect = parsed
        assert _fill_generic_form(entry, {}, frozenset()) is expected

    @pytest.mark.parametrize(
        ("parsed", "expected"),
        [
            ((Annotated[FirstItem, {"x": 1}],), Annotated[FirstItem, {"x": 1}]),
            (
                (Annotated[FirstItem, {"x": 1}], SecondItem),
                Annotated[FirstItem, {"x": 1}] | SecondItem,
            ),
            (((FirstItem, SecondItem),), (FirstItem, SecondItem)),
        ],
        ids=["one_unhashable_value", "unhashable_value_and_other_value", "tuple_value"],
    )
    def test_returns_class_with_parsed_values_as_argument(self, parse_arg, parsed, expected):
        """A class written here would be a new one each time, or would hide a tuple being split."""
        parse_arg.side_effect = [parsed]
        filled_form = _fill_generic_form(GenericForm[T], {}, frozenset())
        assert vars(filled_form)["__pydantic_generic_metadata__"]["args"] == (expected,)


class TestParseAlias:
    @pytest.fixture
    def undefined_alias(self, mocker):
        alias = mocker.Mock(spec=TypeAliasType, __name__="UndefinedAlias", __type_params__=())
        type(alias).__value__ = mocker.PropertyMock(side_effect=NameError("Missing"))
        return alias

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("entry", "already_seen", "message"),
        [
            (
                PlainAlias,
                frozenset({PlainAlias, OneParameterAlias}),
                "type alias PlainAlias leads back to itself",
            ),
            (
                OneParameterAlias[FirstError],
                frozenset({PlainAlias, OneParameterAlias}),
                "type alias OneParameterAlias leads back to itself",
            ),
            (
                OneParameterAlias[FirstError, SecondError],
                frozenset({OneParameterAlias}),
                "type alias OneParameterAlias leads back to itself",
            ),
            (
                fill_alias(PlainAlias, FirstError),
                frozenset(),
                "PlainAlias was given 1 .* but takes at most 0",
            ),
            (
                OneParameterAlias[FirstError, SecondError],
                frozenset(),
                "OneParameterAlias was given 2 values in square brackets, but takes at most 1",
            ),
            (
                TwoParameterAlias[FirstError, SecondError, ThirdError],
                frozenset(),
                "TwoParameterAlias was given 3 values in square brackets, but takes at most 2",
            ),
        ],
        ids=[
            "already_followed",
            "filled_and_already_followed",
            "already_followed_with_too_many_values",
            "one_value_for_no_parameters",
            "two_values_for_one_parameter",
            "three_values_for_two_parameters",
        ],
    )
    def test_raises_contract_error_that_names_the_cause(
        self, parse_arg, entry, already_seen, message
    ):
        """_parse_arg is set to fail too, which shows that the alias itself is checked first."""
        parse_arg.side_effect = ContractError("left unfilled")
        with pytest.raises(ContractError, match=message):
            _parse_alias(entry, {}, already_seen)

    def test_returns_forms_when_other_type_alias_with_same_name_was_followed(self, parse_arg):
        """Two aliases can share a name, so matching by name would report a false loop."""
        parse_arg.side_effect = [(FirstSuccess,)]
        assert _parse_alias(PlainAlias, {}, frozenset({OtherAliases.PlainAlias})) == (FirstSuccess,)

    @pytest.mark.doc_example
    def test_raises_too_many_values_error_when_class_in_definition_is_not_defined(
        self, undefined_alias
    ):
        with pytest.raises(ContractError, match="UndefinedAlias was given 1 .* at most 0"):
            _parse_alias(fill_alias(undefined_alias, FirstError), {}, frozenset())

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("entry", "values"),
        [
            (PlainAlias, []),
            (OneParameterAlias[T], [T]),
            (OneParameterAlias[None], [None]),
            (
                OneParameterAlias[Annotated[FirstError, {"x": 1}]],
                [Annotated[FirstError, {"x": 1}]],
            ),
            (TwoParameterAlias[SecondError, FirstError], [SecondError, FirstError]),
            (OneParameterAlias[PlainAlias], [PlainAlias]),
            (OneParameterAlias[OneParameterAlias[FirstError]], [OneParameterAlias[FirstError]]),
        ],
        ids=[
            "no_values",
            "one_value",
            "none_value",
            "unhashable_value",
            "two_values",
            "type_alias_as_value",
            "same_type_alias_as_value",
        ],
    )
    def test_calls_parse_arg_on_each_value_in_order_with_map_and_already_seen(
        self, parse_arg, entry, values
    ):
        """The values are written outside the alias, so they are filled from the caller's map."""
        param_map = {T: (FirstError,)}
        already_seen = frozenset({U})
        _parse_alias(entry, param_map, already_seen)
        assert parse_arg.call_args_list[:-1] == [
            call(value, param_map, already_seen) for value in values
        ]

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("index", "members"),
        [(0, (FirstError, SecondError)), (1, (ALIAS_PARAMETER, SharedError))],
        ids=["value", "definition"],
    )
    def test_calls_parse_arg_on_unions_with_members_in_order_written(
        self, parse_arg, index, members
    ):
        """Unions are equal in any order, so comparing whole calls would miss a changed order."""
        _parse_alias(OneParameterAlias[FirstError | SecondError], {}, frozenset())
        assert get_args(parse_arg.call_args_list[index].args[0]) == members

    @pytest.mark.parametrize(
        "parsed",
        [[ContractError("left unfilled")], [(FirstError,), ContractError("left unfilled")]],
        ids=["value", "definition"],
    )
    def test_propagates_error_from_parse_arg(self, parse_arg, parsed):
        parse_arg.side_effect = parsed
        with pytest.raises(ContractError, match="left unfilled"):
            _parse_alias(OneParameterAlias[FirstError], {}, frozenset())

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("entry", "alias", "parsed_values", "expected"),
        [
            (PlainAlias, PlainAlias, [], {}),
            (
                OneParameterAlias[FirstError],
                OneParameterAlias,
                [(FirstError,)],
                {ALIAS_PARAMETER: (FirstError,)},
            ),
            (
                TwoParameterAlias[FirstError, SecondError],
                TwoParameterAlias,
                [(FirstError,), (SecondError,)],
                {FIRST_ALIAS_PARAMETER: (FirstError,), SECOND_ALIAS_PARAMETER: (SecondError,)},
            ),
            (
                TwoParameterAlias[FirstError, FirstError],
                TwoParameterAlias,
                [(FirstError,), (FirstError,)],
                {FIRST_ALIAS_PARAMETER: (FirstError,), SECOND_ALIAS_PARAMETER: (FirstError,)},
            ),
            (
                TwoParameterAlias[FirstError],
                TwoParameterAlias,
                [(FirstError,)],
                {FIRST_ALIAS_PARAMETER: (FirstError,)},
            ),
            (TwoParameterAlias, TwoParameterAlias, [], {}),
            (AllDefaultsAlias, AllDefaultsAlias, [], {}),
            (
                AllDefaultsAlias[SecondError],
                AllDefaultsAlias,
                [(SecondError,)],
                {DEFAULT_ALIAS_PARAMETER: (SecondError,)},
            ),
            (OneParameterAlias[Never], OneParameterAlias, [()], {ALIAS_PARAMETER: ()}),
            (
                OneParameterAlias[FirstError | SecondError],
                OneParameterAlias,
                [(FirstError, SecondError)],
                {ALIAS_PARAMETER: (FirstError, SecondError)},
            ),
            (
                OneParameterAlias[T | FirstError],
                OneParameterAlias,
                [(FirstError, SecondError, FirstError)],
                {ALIAS_PARAMETER: (FirstError, SecondError, FirstError)},
            ),
        ],
        ids=[
            "plain",
            "one_value",
            "two_values",
            "same_value_twice",
            "last_value_left_out",
            "all_values_left_out",
            "value_with_default_left_out",
            "value_instead_of_default",
            "value_with_no_forms",
            "value_with_several_forms",
            "value_with_repeated_form",
        ],
    )
    def test_calls_parse_arg_on_definition_with_map_of_own_type_parameters(
        self, parse_arg, entry, alias, parsed_values, expected
    ):
        """The definition can use only the alias's own type parameters, not the caller's."""
        parse_arg.side_effect = [*parsed_values, ()]
        _parse_alias(entry, {T: (ThirdError,)}, frozenset())
        parse_arg.assert_called_with(alias.__value__, expected, ANY)

    def test_leaves_param_map_unchanged(self, parse_arg):
        """The caller uses the same map for its other entries, so a change would affect them."""
        param_map = {T: (FirstError,)}
        _parse_alias(OneParameterAlias[T], param_map, frozenset())
        assert param_map == {T: (FirstError,)}

    @pytest.mark.parametrize(
        ("entry", "already_seen", "expected"),
        [
            (PlainAlias, frozenset(), frozenset({PlainAlias})),
            (PlainAlias, frozenset({U}), frozenset({U, PlainAlias})),
            (PlainAlias, frozenset({T, U}), frozenset({T, U, PlainAlias})),
            (
                PlainAlias,
                frozenset({OtherAliases.PlainAlias}),
                frozenset({OtherAliases.PlainAlias, PlainAlias}),
            ),
            (OneParameterAlias[FirstError], frozenset(), frozenset({OneParameterAlias})),
            (OneParameterAlias[()], frozenset(), frozenset({OneParameterAlias})),
        ],
        ids=[
            "none_followed",
            "one_followed",
            "two_followed",
            "other_type_alias_with_same_name_followed",
            "filled",
            "empty_brackets",
        ],
    )
    def test_calls_parse_arg_on_definition_with_type_alias_added_to_already_seen(
        self, parse_arg, entry, already_seen, expected
    ):
        """Adding the alias without its values finds a loop even if the values change each time."""
        _parse_alias(entry, {}, already_seen)
        parse_arg.assert_called_with(ANY, ANY, expected)

    def test_propagates_name_error_when_class_in_definition_is_not_defined(self, undefined_alias):
        """Python only reads a definition when it is used, so a missing name first fails here."""
        with pytest.raises(NameError, match="Missing"):
            _parse_alias(undefined_alias, {}, frozenset())

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "forms",
        [(), (FirstError,), (FirstError, SharedError), (FirstError, SharedError, FirstError)],
        ids=["no_forms", "one_form", "several_forms", "repeated_form"],
    )
    def test_returns_forms_from_definition(self, parse_arg, forms):
        parse_arg.side_effect = [(SecondError,), forms]
        assert _parse_alias(OneParameterAlias[SecondError], {}, frozenset()) == forms


class TestParseArg:
    @pytest.fixture(autouse=True)
    def unpack_union(self, mocker):
        return mocker.patch(
            "call_contract.forms.read._unpack_union",
            side_effect=lambda arg: () if arg is Never else (arg,),
        )

    @pytest.fixture
    def fill_generic_form(self, mocker):
        return mocker.patch(
            "call_contract.forms.read._fill_generic_form",
            side_effect=lambda entry, param_map, already_seen: entry,
        )

    @pytest.fixture
    def parse_alias(self, mocker):
        return mocker.patch("call_contract.forms.read._parse_alias", return_value=(FirstSuccess,))

    @pytest.fixture
    def recursion(self, mocker):
        return mocker.patch("call_contract.forms.read._parse_arg", wraps=_parse_arg)

    @pytest.fixture
    def undefined_default(self, mocker):
        type_parameter = mocker.Mock(spec=TypeVar)
        type_parameter.has_default.return_value = True
        type(type_parameter).__default__ = mocker.PropertyMock(side_effect=NameError("Missing"))
        return type_parameter

    def test_calls_unpack_union_on_arg(self, unpack_union, fill_generic_form):
        _parse_arg(FirstSuccess, {})
        unpack_union.assert_called_once_with(FirstSuccess)

    def test_returns_empty_tuple_when_unpack_union_returns_nothing(self):
        assert _parse_arg(Never, {}) == ()

    @pytest.mark.doc_example
    def test_returns_forms_in_order_of_entries(self, unpack_union, parse_alias, fill_generic_form):
        unpack_union.side_effect = [(SecondSuccess, T, PlainAlias, D, SecondError), (FirstSuccess,)]
        parse_alias.return_value = (SharedError, SecondSharedError)
        assert _parse_arg(object(), {T: (FirstError, ThirdError)}) == (
            SecondSuccess,
            FirstError,
            ThirdError,
            SharedError,
            SecondSharedError,
            FirstSuccess,
            SecondError,
        )

    @pytest.mark.doc_example
    def test_does_not_call_parse_arg_on_default_of_mapped_type_parameter(self, recursion):
        """An unused default could lead back to itself, so following it could raise needlessly."""
        _parse_arg(D, {D: (SecondSuccess,)})
        recursion.assert_not_called()

    @pytest.mark.parametrize("type_parameter", [T, D], ids=["mapped", "default"])
    def test_leaves_param_map_unchanged(self, fill_generic_form, type_parameter):
        """The caller uses the same map for its other slots, so a change would affect them."""
        param_map = {T: (FirstSuccess,)}
        _parse_arg(type_parameter, param_map)
        assert param_map == {T: (FirstSuccess,)}

    @pytest.mark.doc_example
    def test_returns_empty_tuple_when_only_mapped_type_parameter_has_no_forms(self):
        """A map with no forms in it, as from Base[Never], must not count as an empty map."""
        assert _parse_arg(T, {T: ()}) == ()

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("type_parameter", "already_seen", "forms"),
        [
            (T, frozenset(), ()),
            (T, frozenset(), (None, FirstSuccess)),
            (T, frozenset(), (SecondSuccess, FirstSuccess)),
            (T, frozenset(), (FirstSuccess, FirstSuccess)),
            (D, frozenset(), (SecondSuccess,)),
            (D, frozenset(), ()),
            (D, frozenset({D}), (SecondSuccess,)),
        ],
        ids=[
            "no_forms",
            "none_and_form",
            "several_forms",
            "repeated_form",
            "instead_of_default",
            "no_forms_instead_of_default",
            "instead_of_default_already_followed",
        ],
    )
    def test_returns_forms_mapped_to_type_parameter(self, type_parameter, already_seen, forms):
        param_map = {U: (FirstError,), type_parameter: forms, ERROR_DEFAULT: (SecondError,)}
        assert _parse_arg(type_parameter, param_map, already_seen) == forms

    @pytest.mark.doc_example
    def test_returns_mapped_forms_when_default_is_not_defined(self, undefined_default):
        """Python only works out a default when it is read, so an unused one must not be read."""
        param_map = {undefined_default: (FirstSuccess,)}
        assert _parse_arg(undefined_default, param_map) == (FirstSuccess,)

    @pytest.mark.parametrize(
        "entries",
        [(T, T), (T, FirstSuccess)],
        ids=["type_parameter_twice", "type_parameter_and_its_form"],
    )
    def test_returns_same_form_each_time_it_is_listed(
        self, unpack_union, fill_generic_form, entries
    ):
        """Repeats are kept at this point, because get_forms removes them at the end."""
        unpack_union.side_effect = [entries]
        assert _parse_arg(object(), {T: (FirstSuccess,)}) == (FirstSuccess, FirstSuccess)

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("type_parameter", "param_map", "already_seen", "message"),
        [
            (
                D,
                {},
                frozenset({D, ERROR_DEFAULT}),
                "type parameter D leads back to itself",
            ),
            (
                ERROR_DEFAULT,
                {},
                frozenset({D, ERROR_DEFAULT}),
                "type parameter ErrorDefault leads back to itself",
            ),
            (SELF_LOOP, {}, frozenset(), "type parameter S leads back to itself"),
            (TWO_STEP_LOOP, {}, frozenset(), "type parameter A leads back to itself"),
            (THREE_STEP_LOOP, {}, frozenset(), "type parameter A leads back to itself"),
            (EARLIER_PARAMETER_DEFAULT, {}, frozenset(), "Type parameter A is left unfilled"),
            (T, {}, frozenset(), "Type parameter T is left unfilled"),
            (T, {OTHER_T: (FirstSuccess,)}, frozenset(), "Type parameter T is left unfilled"),
        ],
        ids=[
            "first_of_two_already_followed",
            "second_of_two_already_followed",
            "default_that_is_itself",
            "two_step_default_loop",
            "three_step_default_loop",
            "default_that_is_unfilled_type_parameter",
            "unfilled_without_default",
            "unfilled_with_other_of_same_name_in_map",
        ],
    )
    def test_raises_contract_error_that_names_the_cause(
        self, type_parameter, param_map, already_seen, message
    ):
        with pytest.raises(ContractError, match=message):
            _parse_arg(type_parameter, param_map, already_seen)

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("type_parameter", "param_map", "already_seen", "expected"),
        [
            (D, {}, frozenset({OTHER_D}), (FirstSuccess,)),
            (
                EARLIER_PARAMETER_DEFAULT,
                {EARLIER_PARAMETER: (SecondSuccess,)},
                frozenset(),
                (SecondSuccess,),
            ),
            (THREE_STEP_CHAIN_END, {}, frozenset(), (FirstSuccess,)),
            (NEVER_DEFAULT, {}, frozenset(), ()),
            (NONE_DEFAULT, {}, frozenset(), (None,)),
        ],
        ids=[
            "form_after_other_type_parameter_with_same_name",
            "filled_type_parameter",
            "three_step_chain",
            "never",
            "none",
        ],
    )
    def test_returns_values_default_stands_for(
        self, fill_generic_form, type_parameter, param_map, already_seen, expected
    ):
        assert _parse_arg(type_parameter, param_map, already_seen) == expected

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("arg", "alias", "expected_already_seen"),
        [
            (ALIAS_DEFAULT, PlainAlias, frozenset({U, ALIAS_DEFAULT})),
            (PlainAlias, PlainAlias, frozenset({U})),
            (OneParameterAlias[T], OneParameterAlias[T], frozenset({U})),
            (
                OneParameterAlias[GenericForm[T]],
                OneParameterAlias[GenericForm[T]],
                frozenset({U}),
            ),
        ],
        ids=["default", "plain", "filled", "filled_with_generic_form"],
    )
    def test_calls_parse_alias_on_type_alias_with_map_and_already_seen(
        self, parse_alias, arg, alias, expected_already_seen
    ):
        param_map = {T: (FirstSuccess,)}
        _parse_arg(arg, param_map, frozenset({U}))
        parse_alias.assert_called_once_with(alias, param_map, expected_already_seen)

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("already_seen", "expected"),
        [
            (frozenset(), frozenset({D})),
            (frozenset({U}), frozenset({U, D})),
            (frozenset({T, U}), frozenset({T, U, D})),
        ],
        ids=["none_followed", "one_followed", "two_followed"],
    )
    def test_calls_parse_arg_on_default_with_map_and_type_parameter_added_to_already_seen(
        self, recursion, fill_generic_form, already_seen, expected
    ):
        param_map = {T: (SecondSuccess,)}
        _parse_arg(D, param_map, already_seen)
        recursion.assert_called_once_with(FirstSuccess, param_map, expected)

    def test_calls_parse_arg_on_each_default_with_separate_already_seen(
        self, unpack_union, recursion, fill_generic_form
    ):
        """Two defaults side by side must not be mistaken for a loop."""
        unpack_union.side_effect = [(D, ERROR_DEFAULT), (FirstSuccess,), (FirstError,)]
        _parse_arg(object(), {})
        assert recursion.call_args_list == [
            call(FirstSuccess, {}, frozenset({D})),
            call(FirstError, {}, frozenset({ERROR_DEFAULT})),
        ]

    @pytest.mark.doc_example
    def test_calls_unpack_union_on_default_with_members_in_order_written(
        self, unpack_union, fill_generic_form
    ):
        """Unions are equal in any order, so comparing whole calls would miss a changed order."""
        _parse_arg(UNION_DEFAULT, {})
        assert get_args(unpack_union.call_args.args[0]) == (FirstSuccess, SecondSuccess)

    def test_propagates_name_error_when_default_is_not_defined(self, undefined_default):
        """Python only works out a default when it is read, so a missing name first fails here."""
        with pytest.raises(NameError, match="Missing"):
            _parse_arg(undefined_default, {})

    @pytest.mark.doc_example
    def test_returns_every_form_in_default(self, unpack_union, fill_generic_form):
        unpack_union.side_effect = [(D,), (FirstSuccess, SecondSuccess)]
        assert _parse_arg(D, {}) == (FirstSuccess, SecondSuccess)

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "entries", [(FirstSuccess, T), (T, U)], ids=["after_form", "before_other_unfilled"]
    )
    def test_raises_unfilled_error_naming_first_unfilled_type_parameter(
        self, unpack_union, fill_generic_form, entries
    ):
        unpack_union.side_effect = [entries]
        with pytest.raises(ContractError, match="Type parameter T is left unfilled"):
            _parse_arg(object(), {})

    def test_propagates_error_from_parse_alias(self, parse_alias):
        parse_alias.side_effect = ContractError("leads back to itself")
        with pytest.raises(ContractError, match="leads back to itself"):
            _parse_arg(PlainAlias, {})

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "forms",
        [(), (FirstSuccess,), (None, FirstSuccess), (FirstSuccess, FirstSuccess)],
        ids=["no_forms", "one_form", "none_and_form", "repeated_form"],
    )
    def test_returns_every_form_from_parse_alias(self, parse_alias, forms):
        parse_alias.return_value = forms
        assert _parse_arg(PlainAlias, {}) == forms

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "entry",
        [
            FirstSuccess,
            GenericForm[T],
            GenericForm[OneParameterAlias[T]],
            list[FirstSuccess],
            Annotated[FirstSuccess, {"x": 1}],
            Annotated[PlainAlias, 1],
            "FirstSuccess",
            (FirstSuccess, SecondSuccess),
            None,
            NoneType,
        ],
        ids=[
            "form",
            "generic_form",
            "generic_form_filled_with_type_alias",
            "list",
            "unhashable",
            "annotated_type_alias",
            "string",
            "tuple",
            "none",
            "none_type",
        ],
    )
    def test_calls_fill_generic_form_on_other_entries_with_map_and_already_seen(
        self, fill_generic_form, entry
    ):
        param_map = {T: (FirstSuccess,)}
        already_seen = frozenset({U})
        _parse_arg(entry, param_map, already_seen)
        fill_generic_form.assert_called_once_with(entry, param_map, already_seen)

    def test_propagates_error_from_fill_generic_form(self, fill_generic_form):
        fill_generic_form.side_effect = PydanticSchemaGenerationError("cannot build")
        with pytest.raises(PydanticSchemaGenerationError, match="cannot build"):
            _parse_arg(GenericForm[T], {})

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "filled", [GenericForm[FirstItem], (FirstSuccess, SecondSuccess)], ids=["form", "tuple"]
    )
    def test_returns_fill_generic_form_result_as_one_item(self, fill_generic_form, filled):
        """A tuple written in place of a form must stay whole, not be split into forms."""
        fill_generic_form.side_effect = [filled]
        assert _parse_arg(GenericForm[T], {}) == (filled,)


class TestRemoveRepeats:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("values", "expected"),
        [
            ((), ()),
            ((FirstSuccess,), (FirstSuccess,)),
            ((FirstSuccess, SecondSuccess), (FirstSuccess, SecondSuccess)),
            (
                (FirstSuccess, OtherForms.FirstSuccess),
                (FirstSuccess, OtherForms.FirstSuccess),
            ),
            (
                (GenericForm[FirstItem], GenericForm[SecondItem]),
                (GenericForm[FirstItem], GenericForm[SecondItem]),
            ),
            (
                (GenericForm[FirstItem], OptionalFieldForm[FirstItem]),
                (GenericForm[FirstItem], OptionalFieldForm[FirstItem]),
            ),
            (
                (GenericForm[FirstItem | SecondItem], GenericForm[SecondItem | FirstItem]),
                (GenericForm[FirstItem | SecondItem], GenericForm[SecondItem | FirstItem]),
            ),
            (
                (GenericForm[PlainAlias], GenericForm[FirstSuccess | SecondSuccess]),
                (GenericForm[PlainAlias], GenericForm[FirstSuccess | SecondSuccess]),
            ),
            (
                (GenericForm[list[None]], GenericForm[list[NoneType]]),
                (GenericForm[list[None]], GenericForm[list[NoneType]]),
            ),
            ((SuccessForm, FirstSuccess), (SuccessForm, FirstSuccess)),
            ((FirstSuccess, SuccessForm), (FirstSuccess, SuccessForm)),
            (
                (None, "FirstSuccess", int, list[FirstSuccess]),
                (None, "FirstSuccess", int, list[FirstSuccess]),
            ),
            ((FirstSuccess, "FirstSuccess"), (FirstSuccess, "FirstSuccess")),
            ((None, NoneType), (None, NoneType)),
            ((FirstSuccess, FirstSuccess, SecondSuccess), (FirstSuccess, SecondSuccess)),
            ((FirstSuccess, SecondSuccess, FirstSuccess), (FirstSuccess, SecondSuccess)),
            (
                (FirstSuccess, SecondSuccess, FirstSuccess, FirstError, SecondSuccess),
                (FirstSuccess, SecondSuccess, FirstError),
            ),
            ((FirstSuccess, FirstSuccess, FirstSuccess), (FirstSuccess,)),
            ((list[FirstSuccess], list[FirstSuccess]), (list[FirstSuccess],)),
            ((1, True), (1,)),
            ((nan, nan), (nan,)),
            ((Annotated[FirstSuccess, {"x": 1}],), (Annotated[FirstSuccess, {"x": 1}],)),
            (
                (Annotated[FirstSuccess, {"x": 1}], Annotated[FirstSuccess, {"x": 1}]),
                (Annotated[FirstSuccess, {"x": 1}],),
            ),
            (
                (
                    FirstSuccess,
                    Annotated[FirstSuccess, {"x": 1}],
                    SecondSuccess,
                    Annotated[FirstSuccess, {"x": 2}],
                    Annotated[FirstSuccess, {"x": 1}],
                ),
                (
                    FirstSuccess,
                    Annotated[FirstSuccess, {"x": 1}],
                    SecondSuccess,
                    Annotated[FirstSuccess, {"x": 2}],
                ),
            ),
        ],
        ids=[
            "empty",
            "one",
            "no_repeats",
            "different_forms_with_same_name",
            "generic_form_filled_two_ways",
            "two_generic_forms_filled_the_same_way",
            "generic_form_filled_with_union_in_two_orders",
            "generic_form_filled_with_type_alias_and_its_union",
            "generic_form_filled_with_list_of_none_and_of_none_type",
            "form_after_its_base_class",
            "form_before_its_base_class",
            "values_that_are_not_forms",
            "form_and_its_name_as_string",
            "none_and_none_type",
            "repeat_next_to_first",
            "repeat_further_on",
            "several_repeats",
            "all_the_same",
            "equal_objects",
            "equal_values_of_different_types",
            "same_object_not_equal_to_itself",
            "unhashable",
            "repeated_unhashable",
            "repeated_unhashable_between_forms",
        ],
    )
    def test_returns_each_value_once_in_first_place(self, values, expected):
        assert _remove_repeats(values) == expected

    def test_returns_first_of_equal_objects(self):
        """Comparing with == cannot show which of two equal objects was kept."""
        first = list[FirstSuccess]
        assert _remove_repeats((first, list[FirstSuccess]))[0] is first


class TestUnpackUnion:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("target", "expected"),
        [
            (FirstSuccess | SecondSuccess, (FirstSuccess, SecondSuccess)),
            (SecondSuccess | FirstSuccess, (SecondSuccess, FirstSuccess)),
            (T | FirstError, (T, FirstError)),
            (FirstError | PlainAlias | SecondError, (FirstError, PlainAlias, SecondError)),
            (FirstSuccess | None, (FirstSuccess, NoneType)),
            (
                list[FirstSuccess | SecondSuccess] | FirstError,
                (list[FirstSuccess | SecondSuccess], FirstError),
            ),
            (
                Annotated[FirstSuccess, {"x": 1}] | FirstError,
                (Annotated[FirstSuccess, {"x": 1}], FirstError),
            ),
            (FirstSuccess, (FirstSuccess,)),
            (T, (T,)),
            (PlainAlias, (PlainAlias,)),
            (OneParameterAlias[FirstError], (OneParameterAlias[FirstError],)),
            (list[FirstSuccess], (list[FirstSuccess],)),
            (list[FirstSuccess | SecondSuccess], (list[FirstSuccess | SecondSuccess],)),
            (Annotated[FirstSuccess, 1], (Annotated[FirstSuccess, 1],)),
            (Literal["a", "b"], (Literal["a", "b"],)),
            (GenericForm[T], (GenericForm[T],)),
            (type[FirstSuccess], (type[FirstSuccess],)),
            ("FirstSuccess", ("FirstSuccess",)),
            ((FirstSuccess, SecondSuccess), ((FirstSuccess, SecondSuccess),)),
            (Any, (Any,)),
            (None, (None,)),
            (ANY, (ANY,)),
            (FirstError | Never, (FirstError,)),
            (FirstError | NoReturn, (FirstError,)),
            (FirstError | Never | NoReturn | SecondError, (FirstError, SecondError)),
            (Never | NoReturn, ()),
            (Never, ()),
            (NoReturn, ()),
        ],
        ids=[
            "two_forms",
            "two_forms_in_reverse",
            "with_type_parameter",
            "with_type_alias",
            "with_none",
            "with_list_of_union",
            "with_unhashable",
            "form",
            "type_parameter",
            "type_alias",
            "filled_type_alias",
            "list",
            "list_of_union",
            "annotated",
            "literal",
            "generic_form",
            "type_of",
            "string",
            "tuple",
            "any",
            "none",
            "equal_to_everything",
            "with_never",
            "with_no_return",
            "with_never_and_no_return_between_forms",
            "never_and_no_return_only",
            "never",
            "no_return",
        ],
    )
    def test_returns_members_in_order_without_never_or_no_return(self, target, expected):
        assert _unpack_union(target) == expected
