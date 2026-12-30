from collections.abc import Callable
from math import nan
from types import NoneType
from typing import (
    Annotated,
    Any,
    ForwardRef,
    Literal,
    Never,
    NoReturn,
    TypeAliasType,
    TypeVar,
    get_args,
)
from unittest.mock import ANY, call

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError

from call_contract.exceptions import ContractError
from call_contract.forms import RequestForm, SuccessForm
from call_contract.forms.read import (
    _fill_generic_form,
    _holds_placeholder,
    _join_forms,
    _parse_alias,
    _parse_arg,
    _remove_repeats,
    _TypeHolder,
    _unpack_union,
    get_forms,
)
from tests.helpers import (
    ALIAS_PARAMETER,
    DEFAULT_ALIAS_PARAMETER,
    FORM_INSIDE_ITSELF,
    AllDefaultsAlias,
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    FormEqualToOtherClasses,
    GenericClass,
    GenericForm,
    GenericFormSubclass,
    GenericModel,
    OneParameterAlias,
    OptionalFieldForm,
    OtherForms,
    PlainAlias,
    PlainClass,
    PydanticRecursiveRef,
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
    EARLIER_PARAMETER,
    EARLIER_PARAMETER_DEFAULT,
    ERROR_DEFAULT,
    ERROR_PARAMETER,
    FIRST_ALIAS_PARAMETER,
    LOOPING_PARAMETER,
    NEVER_DEFAULT,
    NONE_DEFAULT,
    OTHER_D,
    OTHER_T,
    PLACEHOLDER,
    SECOND_ALIAS_PARAMETER,
    SELF_LOOP,
    SUCCESS_PARAMETER,
    THREE_STEP_CHAIN_END,
    THREE_STEP_LOOP,
    TWO_STEP_LOOP,
    UNION_DEFAULT,
    D,
    FormWithInheritedParameter,
    MixinRequestForm,
    OtherAliases,
    OtherClasses,
    OtherRequestForms,
    PlaceholderAlias,
    T,
    U,
    fill_alias,
)


@pytest.fixture
def parse_arg(mocker):
    return mocker.patch(
        "call_contract.forms.read._parse_arg", side_effect=lambda arg, *rest: (arg,)
    )


class TestGetForms:
    @pytest.fixture
    def remove_repeats(self, mocker):
        return mocker.patch("call_contract.forms.read._remove_repeats")

    @pytest.mark.parametrize(
        ("request_class", "slots"),
        [
            pytest.param(
                RequestForm[FirstSuccess, FirstError],
                [FirstSuccess, FirstError],
                id="request_form_passed_directly",
            ),
            pytest.param(
                build_request(PlainClass, RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
                id="plain_class_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(OtherClasses.RequestForm, RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
                id="plain_class_base_with_same_name_as_request_form",
            ),
            pytest.param(
                build_request(GenericClass[int], RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
                id="generic_class_base",
            ),
            pytest.param(
                build_request(GenericModel[int], RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
                id="pydantic_class_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, FirstError], GenericModel[int]),
                [FirstSuccess, FirstError],
                id="pydantic_class_base_after_request_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedErrorRequestForm),
                [SUCCESS_PARAMETER, ERROR_PARAMETER | SharedError],
                id="one_base_without_brackets",
            ),
            pytest.param(
                build_request(build_request(build_request(SharedErrorRequestForm))),
                [SUCCESS_PARAMETER, ERROR_PARAMETER | SharedError],
                id="several_bases_without_brackets",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, FirstError]),
                [FirstSuccess, FirstError],
                id="one_form_each",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | SecondSuccess, FirstError | SecondError]),
                [FirstSuccess | SecondSuccess, FirstError | SecondError],
                id="several_forms_each",
            ),
            pytest.param(
                build_request(RequestForm[PlainAlias, OneParameterAlias[FirstError]]),
                [PlainAlias, OneParameterAlias[FirstError]],
                id="type_aliases",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, FirstSuccess]),
                [FirstSuccess, FirstSuccess],
                id="same_form_in_both_slots",
            ),
            pytest.param(
                build_request(RequestForm[None, list[FirstError]]),
                [None, list[FirstError]],
                id="values_that_are_not_forms",
            ),
            pytest.param(
                build_request(RequestForm[(FirstSuccess, SecondSuccess), "FirstError"]),
                [(FirstSuccess, SecondSuccess), "FirstError"],
                id="tuple_and_string",
            ),
            pytest.param(
                build_request(
                    RequestForm[Annotated[FirstSuccess, {"x": 1}], Annotated[FirstError, {"x": 1}]]
                ),
                [Annotated[FirstSuccess, {"x": 1}], Annotated[FirstError, {"x": 1}]],
                id="unhashable_values",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess]),
                [FirstSuccess, Never],
                id="error_slot_left_out",
                marks=pytest.mark.doc_example,
            ),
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
        [
            pytest.param(1, (SecondError, FirstError), id="request_base_slot"),
            pytest.param(3, (ERROR_PARAMETER, SharedError), id="request_form_slot"),
        ],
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
            pytest.param(
                [ContractError("left unfilled")],
                ContractError,
                "left unfilled",
                id="contract_error_from_success_slot",
            ),
            pytest.param(
                [(FirstSuccess,), ContractError("left unfilled")],
                ContractError,
                "left unfilled",
                id="contract_error_from_error_slot",
            ),
            pytest.param([NameError("Missing")], NameError, "Missing", id="name_error"),
            pytest.param(
                [PydanticSchemaGenerationError("cannot build")],
                PydanticSchemaGenerationError,
                "cannot build",
                id="pydantic_error",
            ),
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
            pytest.param((), (), id="no_forms"),
            pytest.param((FirstSuccess,), (FirstError,), id="one_form_each"),
            pytest.param(
                (FirstSuccess, SecondSuccess), (FirstError, SecondError), id="several_forms_each"
            ),
            pytest.param((FirstSuccess,), (FirstSuccess,), id="same_form_in_both_slots"),
        ],
    )
    def test_calls_remove_repeats_on_each_parsed_slot(
        self, parse_arg, remove_repeats, success_forms, error_forms
    ):
        """Each slot holds Never to show that only what _parse_arg returned is passed on."""
        parse_arg.side_effect = [success_forms, error_forms]
        get_forms(build_request(RequestForm[FirstSuccess | Never, FirstError | Never]))
        assert remove_repeats.call_args_list == [call(success_forms), call(error_forms)]

    @pytest.mark.parametrize(
        "results",
        [
            pytest.param(((), ()), id="no_forms"),
            pytest.param(("success", "error"), id="one_value_each"),
        ],
    )
    def test_returns_remove_repeats_result_for_each_slot(self, parse_arg, remove_repeats, results):
        remove_repeats.side_effect = results
        assert get_forms(build_request(RequestForm[FirstSuccess, FirstError])) == results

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

    @pytest.mark.parametrize(
        ("success_forms", "error_forms"),
        [
            pytest.param((), (), id="no_forms"),
            pytest.param(
                (FirstSuccess,), (FirstError,), id="one_form_each", marks=pytest.mark.doc_example
            ),
            pytest.param(
                (FirstSuccess, SecondSuccess), (FirstError, SecondError), id="several_forms_each"
            ),
            pytest.param(
                (Annotated[FirstSuccess, {"x": 1}],),
                (Annotated[FirstError, {"x": 1}],),
                id="unhashable_values",
            ),
        ],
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

    @pytest.mark.parametrize(
        ("request_base", "values"),
        [
            pytest.param(
                FixedSuccessRequestForm,
                (FirstError,),
                id="one_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                ReorderedParametersRequestForm,
                (FirstError, int, FirstSuccess),
                id="reordered_parameters",
            ),
            pytest.param(MixinRequestForm, (FirstSuccess, FirstError), id="with_plain_class_base"),
            pytest.param(
                OtherRequestForms.RequestForm,
                (FirstSuccess, FirstError),
                id="same_name_as_request_form",
            ),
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

    @pytest.mark.parametrize(
        ("request_class", "name"),
        [
            pytest.param(
                build_request(RequestForm),
                "Request",
                id="bare_request_form_subclass",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(RequestForm, "RequestForm", id="request_form_itself"),
        ],
    )
    def test_raises_contract_error_without_filled_request_form(self, request_class, name):
        message = rf"^{name} must subclass RequestForm\[\.\.\.\] with its forms filled in"
        with pytest.raises(ContractError, match=message):
            get_forms(request_class)


class TestFillGenericForm:
    @pytest.fixture
    def join_forms(self, mocker):
        return mocker.patch(
            "call_contract.forms.read._join_forms", side_effect=lambda forms: forms[0]
        )

    @pytest.fixture(
        params=[
            pytest.param(list[FirstSuccess], id="list"),
            pytest.param(GenericClass[int], id="filled_non_pydantic_generic"),
            pytest.param(Annotated[FirstSuccess, {"x": 1}], id="unhashable_annotated"),
            pytest.param(Literal["x"], id="literal"),
            pytest.param(None, id="none"),
            pytest.param("FirstSuccess", id="string"),
            pytest.param((GenericForm[T], SecondSuccess), id="tuple"),
            pytest.param(BaseModel, id="base_model"),
            pytest.param(NoneType, id="none_type"),
            pytest.param(int, id="builtin_class"),
            pytest.param(PlainClass, id="plain_class"),
            pytest.param(GenericClass, id="non_pydantic_generic"),
            pytest.param(Any, id="any"),
            pytest.param(FirstSuccess, id="form"),
            pytest.param(GenericForm[FirstItem], id="filled_generic_form"),
            pytest.param(OptionalFieldForm[NoneType], id="generic_form_filled_with_none_type"),
            pytest.param(
                GenericForm[PlainAlias],
                id="generic_form_filled_with_type_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                FORM_INSIDE_ITSELF,
                id="generic_form_filled_with_type_alias_that_names_itself",
                marks=pytest.mark.doc_example,
            ),
        ]
    )
    def unfillable_entry(self, request):
        return request.param

    def test_does_not_call_parse_arg_when_nothing_to_fill(self, parse_arg, unfillable_entry):
        _fill_generic_form(unfillable_entry, {}, frozenset())
        parse_arg.assert_not_called()

    def test_returns_same_entry_when_nothing_to_fill(self, unfillable_entry):
        assert _fill_generic_form(unfillable_entry, {}, frozenset()) is unfillable_entry

    def test_returns_same_entry_when_wrapper_of_equal_one_exists(self):
        """pydantic reuses the wrapper of an equal type, and that wrapper holds the other type."""
        _wrapper = _TypeHolder[Annotated[FirstSuccess, 1]]
        entry = Annotated[FirstSuccess, True]
        assert _fill_generic_form(entry, {}, frozenset()) is entry

    @pytest.mark.parametrize(
        ("entry", "type_parameters"),
        [
            pytest.param(GenericForm[T], [T], id="one"),
            pytest.param(TwoParameterForm[FirstItem, T], [T], id="partly_filled"),
            pytest.param(TwoParameterForm[T, U], [T, U], id="two"),
            pytest.param(TwoParameterForm[U, T], [U, T], id="two_in_reverse"),
            pytest.param(GenericForm, [*GenericForm.__type_params__], id="without_brackets"),
            pytest.param(list[T], [T], id="list"),
            pytest.param(dict[U, T], [U, T], id="dict_with_two_in_reverse"),
            pytest.param(
                list[GenericForm],
                [*GenericForm.__type_params__],
                id="without_brackets_inside_list",
            ),
        ],
    )
    def test_calls_parse_arg_on_each_type_parameter_left_in_order_with_map_and_already_seen(
        self, parse_arg, join_forms, entry, type_parameters
    ):
        param_map = {T: (FirstItem,)}
        already_seen = frozenset({U})
        parse_arg.side_effect = [(FirstItem,), (SecondItem,)]
        _fill_generic_form(entry, param_map, already_seen)
        assert parse_arg.call_args_list == [
            call(type_parameter, param_map, already_seen) for type_parameter in type_parameters
        ]

    def test_calls_join_forms_on_forms_of_each_type_parameter_in_order(self, parse_arg, join_forms):
        parse_arg.side_effect = [(), (FirstItem, SecondItem)]
        join_forms.side_effect = [FirstItem, SecondItem]
        _fill_generic_form(TwoParameterForm[T, U], {}, frozenset())
        assert join_forms.call_args_list == [call(()), call((FirstItem, SecondItem))]

    def test_leaves_param_map_unchanged(self, parse_arg, join_forms):
        """The caller uses the same map for its other entries, so a change would affect them."""
        param_map = {T: (FirstItem,)}
        _fill_generic_form(TwoParameterForm[T, U], param_map, frozenset())
        assert param_map == {T: (FirstItem,)}

    def test_propagates_error_from_parse_arg(self, parse_arg):
        parse_arg.side_effect = ContractError("left unfilled")
        with pytest.raises(ContractError, match="left unfilled"):
            _fill_generic_form(GenericForm[T], {}, frozenset())

    @pytest.mark.doc_example
    def test_propagates_pydantic_error_where_never_does_not_fit(self, parse_arg, join_forms):
        """pydantic cannot build the list[Never] field that this gives."""
        join_forms.side_effect = [Never]
        with pytest.raises(PydanticSchemaGenerationError, match="typing.Never"):
            _fill_generic_form(GenericForm[T], {}, frozenset())

    @pytest.mark.parametrize(
        ("entry", "joined", "expected"),
        [
            pytest.param(
                FormEqualToOtherClasses[T],
                [FirstItem],
                FormEqualToOtherClasses[FirstItem],
                id="form_equal_to_base_model",
            ),
            pytest.param(
                FormWithInheritedParameter,
                [FirstItem],
                FormWithInheritedParameter[FirstItem],
                id="inherited_type_parameter",
            ),
            pytest.param(
                TwoParameterForm[T, U],
                [FirstItem, SecondItem],
                TwoParameterForm[FirstItem, SecondItem],
                id="two_type_parameters",
            ),
            pytest.param(
                ThreeParameterForm[T, U, D],
                [FirstItem, SecondItem, int],
                ThreeParameterForm[FirstItem, SecondItem, int],
                id="three_type_parameters",
            ),
            pytest.param(
                TwoParameterForm[T, T],
                [FirstItem],
                TwoParameterForm[FirstItem, FirstItem],
                id="same_type_parameter_twice",
            ),
            pytest.param(
                OptionalFieldForm[T],
                [Never],
                OptionalFieldForm[Never],
                id="never_where_it_fits",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                TwoParameterForm[T, U],
                [Never, SecondItem],
                TwoParameterForm[Never, SecondItem],
                id="never_then_other_value",
            ),
            pytest.param(
                TwoParameterForm[T, U],
                [FirstItem, Never],
                TwoParameterForm[FirstItem, Never],
                id="other_value_then_never",
            ),
            pytest.param(
                GenericForm[T],
                [FirstItem],
                GenericForm[FirstItem],
                id="one_value",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                OptionalFieldForm[T],
                ["FirstItem"],
                OptionalFieldForm["FirstItem"],
                id="string_value",
            ),
            pytest.param(OptionalFieldForm[T], [None], OptionalFieldForm[None], id="none_value"),
            pytest.param(
                GenericForm[list[T]],
                [None],
                GenericForm[list[None]],
                id="none_value_inside_list",
            ),
            pytest.param(
                GenericForm[T],
                [FirstItem | SecondItem],
                GenericForm[FirstItem | SecondItem],
                id="union_value",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                GenericForm[T],
                [FirstItem | NoneType],
                GenericForm[FirstItem | None],
                id="union_value_with_none",
            ),
            pytest.param(
                GenericForm,
                [FirstItem],
                GenericForm[FirstItem],
                id="without_brackets",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                GenericFormSubclass,
                [FirstItem],
                GenericFormSubclass[FirstItem],
                id="subclass_without_brackets",
            ),
            pytest.param(
                TwoParameterForm[FirstItem, T],
                [SecondItem],
                TwoParameterForm[FirstItem, SecondItem],
                id="partly_filled",
            ),
            pytest.param(
                ThreeParameterForm[T, int, U],
                [FirstItem, SecondItem],
                ThreeParameterForm[FirstItem, int, SecondItem],
                id="partly_filled_in_the_middle",
            ),
            pytest.param(
                TwoParameterForm[PlainAlias, T],
                [FirstItem],
                TwoParameterForm[PlainAlias, FirstItem],
                id="partly_filled_with_type_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                GenericForm[list[T]],
                [FirstItem],
                GenericForm[list[FirstItem]],
                id="type_parameter_inside_list",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                GenericForm[OptionalFieldForm[T]],
                [FirstItem],
                GenericForm[OptionalFieldForm[FirstItem]],
                id="type_parameter_inside_generic_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                GenericForm[T | SecondItem],
                [FirstItem],
                GenericForm[FirstItem | SecondItem],
                id="type_parameter_inside_union",
            ),
            pytest.param(
                GenericForm[OneParameterAlias[T]],
                [FirstItem],
                GenericForm[OneParameterAlias[FirstItem]],
                id="type_parameter_inside_type_alias",
            ),
            pytest.param(
                SelfContainingForm[T],
                [FirstItem],
                SelfContainingForm[FirstItem],
                id="form_that_contains_itself",
            ),
            pytest.param(
                GenericModel[T], [int], GenericModel[int], id="pydantic_model_that_is_not_a_form"
            ),
            pytest.param(
                OptionalFieldForm[T], [NoneType], OptionalFieldForm[None], id="none_type_value"
            ),
            pytest.param(
                OptionalFieldForm[T],
                [FormEqualToOtherClasses[int]],
                OptionalFieldForm[FormEqualToOtherClasses[int]],
                id="value_equal_to_none_type",
            ),
            pytest.param(
                TwoParameterForm[NoneType, T],
                [FirstItem],
                TwoParameterForm[None, FirstItem],
                id="none_type_already_filled_in",
            ),
            pytest.param(
                OptionalFieldForm[T | None],
                [None],
                OptionalFieldForm[None],
                id="none_value_inside_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                TwoParameterForm[T, U | None],
                [FirstItem, None],
                TwoParameterForm[FirstItem, None],
                id="none_value_inside_union_after_other_value",
            ),
            pytest.param(
                OptionalFieldForm[T | None],
                [Never],
                OptionalFieldForm[None],
                id="never_inside_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                OptionalFieldForm[list[T | None]],
                [FirstItem],
                OptionalFieldForm[list[FirstItem | None]],
                id="one_value_inside_list_of_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                OptionalFieldForm[list[T | None]],
                [None],
                OptionalFieldForm[list[NoneType]],
                id="none_value_in_union_inside_list_becomes_none_type",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                OptionalFieldForm[list[T | None]],
                [Never],
                OptionalFieldForm[list[NoneType]],
                id="never_in_union_inside_list_becomes_none_type",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                OptionalFieldForm[list[T]],
                [NoneType],
                OptionalFieldForm[list[NoneType]],
                id="none_type_value_inside_list_kept",
            ),
            pytest.param(
                OptionalFieldForm[OptionalFieldForm[T | None]],
                [None],
                OptionalFieldForm[OptionalFieldForm[NoneType]],
                id="none_value_in_union_inside_generic_form_becomes_none_type",
            ),
        ],
    )
    def test_returns_exact_class_for_joined_values(
        self, parse_arg, join_forms, entry, joined, expected
    ):
        """pydantic keeps one class for each way a form is filled, so it must be that exact one."""
        join_forms.side_effect = joined
        assert _fill_generic_form(entry, {}, frozenset()) is expected

    @pytest.mark.parametrize(
        ("joined", "expected"),
        [
            pytest.param(
                Annotated[FirstItem, {"x": 1}],
                Annotated[FirstItem, {"x": 1}],
                id="unhashable_value",
            ),
            pytest.param((FirstItem, SecondItem), (FirstItem, SecondItem), id="tuple_value"),
        ],
    )
    def test_returns_class_with_joined_value_as_argument(
        self, parse_arg, join_forms, joined, expected
    ):
        """A class written here would be a new one each time, or would hide a tuple being split."""
        join_forms.side_effect = [joined]
        filled_form = _fill_generic_form(GenericForm[T], {}, frozenset())
        assert vars(filled_form)["__pydantic_generic_metadata__"]["args"] == (expected,)

    @pytest.mark.parametrize(
        ("entry", "joined", "expected"),
        [
            pytest.param(
                list[T],
                [FirstItem],
                list[FirstItem],
                id="list",
            ),
            pytest.param(
                GenericClass[T],
                [FirstItem],
                GenericClass[FirstItem],
                id="plain_generic_class",
            ),
            pytest.param(
                Annotated[T, {"x": 1}],
                [FirstItem],
                Annotated[FirstItem, {"x": 1}],
                id="unhashable_annotated",
            ),
            pytest.param(
                dict[U, T],
                [str, FirstItem],
                dict[str, FirstItem],
                id="two_type_parameters",
            ),
            pytest.param(
                dict[str, T],
                [FirstItem],
                dict[str, FirstItem],
                id="partly_filled",
            ),
            pytest.param(list[T], [Never], list[Never], id="never_value"),
            pytest.param(
                list[T],
                [None],
                list[None],
                id="none_value",
            ),
            pytest.param(
                list[T | None],
                [None],
                list[NoneType],
                id="none_value_inside_union_becomes_none_type",
            ),
            pytest.param(
                list[GenericForm[T]],
                [FirstItem],
                list[GenericForm[FirstItem]],
                id="generic_form_inside",
            ),
            pytest.param(
                list[GenericForm],
                [FirstItem],
                list[GenericForm[FirstItem]],
                id="generic_form_without_brackets_inside",
            ),
            pytest.param(
                list[OneParameterAlias[T]],
                [FirstItem],
                list[OneParameterAlias[FirstItem]],
                id="type_alias_inside",
            ),
        ],
    )
    def test_returns_type_that_is_not_pydantic_class_for_joined_values(
        self, parse_arg, join_forms, entry, joined, expected
    ):
        join_forms.side_effect = joined
        assert _fill_generic_form(entry, {}, frozenset()) == expected


class TestHoldsPlaceholder:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            pytest.param(PLACEHOLDER, True, id="placeholder"),
            pytest.param("PydanticRecursiveRef", False, id="string"),
            pytest.param(PydanticRecursiveRef, False, id="form_with_same_name_as_placeholder"),
            pytest.param(PLACEHOLDER | FirstSuccess, True, id="first_in_union"),
            pytest.param(FirstSuccess | PLACEHOLDER, True, id="last_in_union"),
            pytest.param(dict[str, list[PLACEHOLDER]], True, id="inside_list_inside_dict"),
            pytest.param(Annotated[PLACEHOLDER, {"x": 1}], True, id="inside_unhashable_annotated"),
            pytest.param(OneParameterAlias[PLACEHOLDER], True, id="in_brackets_of_type_alias"),
            pytest.param(OptionalFieldForm[PLACEHOLDER], True, id="inside_generic_form"),
            pytest.param(
                TwoParameterForm[PLACEHOLDER, FirstItem], True, id="first_in_generic_form"
            ),
            pytest.param(
                TwoParameterForm[FirstItem, PLACEHOLDER], True, id="second_in_generic_form"
            ),
            pytest.param(
                list[OptionalFieldForm[list[PLACEHOLDER]]],
                True,
                id="inside_generic_form_between_lists",
            ),
            pytest.param(
                Callable[[FirstItem, PLACEHOLDER], int], True, id="inside_parameters_of_callable"
            ),
            pytest.param(Callable[[FirstItem], int], False, id="callable_without_placeholder"),
            pytest.param(None, False, id="none"),
            pytest.param(GenericForm, False, id="generic_form_without_brackets"),
            pytest.param(OptionalFieldForm[list[FirstItem]], False, id="filled_generic_form"),
            pytest.param(SelfContainingForm[FirstItem], False, id="form_that_contains_itself"),
            pytest.param(FirstSuccess | list[SecondSuccess], False, id="union_of_form_and_list"),
            pytest.param(LOOPING_PARAMETER, False, id="type_parameter_with_placeholder_as_default"),
            pytest.param(
                PlaceholderAlias,
                False,
                id="type_alias_of_placeholder",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                FORM_INSIDE_ITSELF,
                False,
                id="form_filled_with_alias_that_names_itself",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_returns_whether_value_holds_placeholder(self, value, expected):
        assert _holds_placeholder(value) is expected


class TestJoinForms:
    @pytest.mark.doc_example
    def test_returns_never_when_there_are_no_forms(self):
        assert _join_forms(()) is Never

    @pytest.mark.parametrize(
        "form",
        [
            pytest.param(FirstItem, id="form", marks=pytest.mark.doc_example),
            pytest.param(None, id="none"),
            pytest.param(NoneType, id="none_type"),
            pytest.param("FirstItem", id="string"),
            pytest.param((FirstItem, SecondItem), id="tuple"),
            pytest.param(Annotated[FirstItem, {"x": 1}], id="unhashable"),
            pytest.param(FirstItem | SecondItem, id="union"),
        ],
    )
    def test_returns_only_form_unchanged(self, form):
        assert _join_forms((form,)) is form

    def test_returns_first_of_equal_forms(self):
        """Comparing with == cannot show which of two equal forms was kept."""
        first = list[FirstItem | SecondItem]
        assert _join_forms((first, list[SecondItem | FirstItem])) is first

    @pytest.mark.parametrize(
        ("form", "expected"),
        [
            pytest.param(FirstItem, FirstItem, id="form"),
            pytest.param(None, NoneType, id="none"),
        ],
    )
    def test_returns_single_type_for_form_given_twice(self, form, expected):
        assert _join_forms((form, form)) is expected

    @pytest.mark.parametrize(
        ("forms", "expected"),
        [
            pytest.param(
                (FirstItem, SecondItem),
                (FirstItem, SecondItem),
                id="two_forms",
                marks=pytest.mark.doc_example,
            ),
            pytest.param((SecondItem, FirstItem), (SecondItem, FirstItem), id="two_in_reverse"),
            pytest.param(
                (FirstItem, SecondItem, int), (FirstItem, SecondItem, int), id="three_forms"
            ),
            pytest.param(
                (FirstSuccess, OtherForms.FirstSuccess),
                (FirstSuccess, OtherForms.FirstSuccess),
                id="different_forms_with_same_name",
            ),
            pytest.param(
                (SuccessForm, FirstSuccess), (SuccessForm, FirstSuccess), id="base_class_and_form"
            ),
            pytest.param((FirstItem, None), (FirstItem, NoneType), id="form_and_none"),
            pytest.param((None, FirstItem), (NoneType, FirstItem), id="none_and_form"),
            pytest.param((FirstItem, Any), (FirstItem, Any), id="form_and_any"),
            pytest.param(
                (FirstItem, "SecondItem"),
                (FirstItem, ForwardRef("SecondItem")),
                id="form_and_string",
            ),
            pytest.param(
                (Annotated[FirstItem, {"x": 1}], SecondItem),
                (Annotated[FirstItem, {"x": 1}], SecondItem),
                id="unhashable_and_form",
            ),
            pytest.param(
                (FirstItem, FirstItem, SecondItem),
                (FirstItem, SecondItem),
                id="repeat_next_to_first",
            ),
            pytest.param(
                (FirstItem, SecondItem, FirstItem),
                (FirstItem, SecondItem),
                id="repeat_further_on",
            ),
        ],
    )
    def test_returns_union_with_members_in_order_given(self, forms, expected):
        """Unions are equal in any order, so this compares their members instead."""
        assert get_args(_join_forms(forms)) == expected


class TestParseAlias:
    @pytest.fixture
    def undefined_alias(self, mocker):
        alias = mocker.Mock(spec=TypeAliasType, __name__="UndefinedAlias", __type_params__=())
        type(alias).__value__ = mocker.PropertyMock(side_effect=NameError("Missing"))
        return alias

    @pytest.mark.parametrize(
        ("entry", "already_seen", "message"),
        [
            pytest.param(
                PlainAlias,
                frozenset({PlainAlias, OneParameterAlias}),
                "type alias PlainAlias leads back to itself",
                id="already_followed",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                OneParameterAlias[FirstError],
                frozenset({PlainAlias, OneParameterAlias}),
                "type alias OneParameterAlias leads back to itself",
                id="filled_and_already_followed",
            ),
            pytest.param(
                OneParameterAlias[FirstError, SecondError],
                frozenset({OneParameterAlias}),
                "type alias OneParameterAlias leads back to itself",
                id="already_followed_with_too_many_values",
            ),
            pytest.param(
                fill_alias(PlainAlias, FirstError),
                frozenset(),
                "PlainAlias was given 1 .* but takes at most 0",
                id="one_value_for_no_parameters",
            ),
            pytest.param(
                OneParameterAlias[FirstError, SecondError],
                frozenset(),
                "OneParameterAlias was given 2 values in square brackets, but takes at most 1",
                id="two_values_for_one_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                TwoParameterAlias[FirstError, SecondError, ThirdError],
                frozenset(),
                "TwoParameterAlias was given 3 values in square brackets, but takes at most 2",
                id="three_values_for_two_parameters",
            ),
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

    @pytest.mark.parametrize(
        ("entry", "values"),
        [
            pytest.param(PlainAlias, [], id="no_values"),
            pytest.param(OneParameterAlias[T], [T], id="one_value"),
            pytest.param(OneParameterAlias[None], [None], id="none_value"),
            pytest.param(
                OneParameterAlias[Annotated[FirstError, {"x": 1}]],
                [Annotated[FirstError, {"x": 1}]],
                id="unhashable_value",
            ),
            pytest.param(
                TwoParameterAlias[SecondError, FirstError],
                [SecondError, FirstError],
                id="two_values",
            ),
            pytest.param(OneParameterAlias[PlainAlias], [PlainAlias], id="type_alias_as_value"),
            pytest.param(
                OneParameterAlias[OneParameterAlias[FirstError]],
                [OneParameterAlias[FirstError]],
                id="same_type_alias_as_value",
            ),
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
        [
            pytest.param(0, (FirstError, SecondError), id="value"),
            pytest.param(1, (ALIAS_PARAMETER, SharedError), id="definition"),
        ],
    )
    def test_calls_parse_arg_on_unions_with_members_in_order_written(
        self, parse_arg, index, members
    ):
        """Unions are equal in any order, so comparing whole calls would miss a changed order."""
        _parse_alias(OneParameterAlias[FirstError | SecondError], {}, frozenset())
        assert get_args(parse_arg.call_args_list[index].args[0]) == members

    @pytest.mark.parametrize(
        "parsed",
        [
            pytest.param([ContractError("left unfilled")], id="value"),
            pytest.param([(FirstError,), ContractError("left unfilled")], id="definition"),
        ],
    )
    def test_propagates_error_from_parse_arg(self, parse_arg, parsed):
        parse_arg.side_effect = parsed
        with pytest.raises(ContractError, match="left unfilled"):
            _parse_alias(OneParameterAlias[FirstError], {}, frozenset())

    @pytest.mark.parametrize(
        ("entry", "alias", "parsed_values", "expected"),
        [
            pytest.param(PlainAlias, PlainAlias, [], {}, id="plain"),
            pytest.param(
                OneParameterAlias[FirstError],
                OneParameterAlias,
                [(FirstError,)],
                {ALIAS_PARAMETER: (FirstError,)},
                id="one_value",
            ),
            pytest.param(
                TwoParameterAlias[FirstError, SecondError],
                TwoParameterAlias,
                [(FirstError,), (SecondError,)],
                {FIRST_ALIAS_PARAMETER: (FirstError,), SECOND_ALIAS_PARAMETER: (SecondError,)},
                id="two_values",
            ),
            pytest.param(
                TwoParameterAlias[FirstError, FirstError],
                TwoParameterAlias,
                [(FirstError,), (FirstError,)],
                {FIRST_ALIAS_PARAMETER: (FirstError,), SECOND_ALIAS_PARAMETER: (FirstError,)},
                id="same_value_twice",
            ),
            pytest.param(
                TwoParameterAlias[FirstError],
                TwoParameterAlias,
                [(FirstError,)],
                {FIRST_ALIAS_PARAMETER: (FirstError,)},
                id="last_value_left_out",
            ),
            pytest.param(TwoParameterAlias, TwoParameterAlias, [], {}, id="all_values_left_out"),
            pytest.param(
                AllDefaultsAlias, AllDefaultsAlias, [], {}, id="value_with_default_left_out"
            ),
            pytest.param(
                AllDefaultsAlias[SecondError],
                AllDefaultsAlias,
                [(SecondError,)],
                {DEFAULT_ALIAS_PARAMETER: (SecondError,)},
                id="value_instead_of_default",
            ),
            pytest.param(
                OneParameterAlias[Never],
                OneParameterAlias,
                [()],
                {ALIAS_PARAMETER: ()},
                id="value_with_no_forms",
            ),
            pytest.param(
                OneParameterAlias[FirstError | SecondError],
                OneParameterAlias,
                [(FirstError, SecondError)],
                {ALIAS_PARAMETER: (FirstError, SecondError)},
                id="value_with_several_forms",
            ),
            pytest.param(
                OneParameterAlias[T | FirstError],
                OneParameterAlias,
                [(FirstError, SecondError, FirstError)],
                {ALIAS_PARAMETER: (FirstError, SecondError, FirstError)},
                id="value_with_repeated_form",
            ),
        ],
    )
    def test_calls_parse_arg_on_definition_with_own_type_parameters_added_to_map(
        self, parse_arg, entry, alias, parsed_values, expected
    ):
        """An alias inside a generic class can use the class's type parameters, so they are kept."""
        parse_arg.side_effect = [*parsed_values, ()]
        param_map = {T: (ThirdError,), D: (SecondSuccess,)}
        _parse_alias(entry, param_map, frozenset({OtherAliases.PlainAlias}))
        parse_arg.assert_called_with(alias.__value__, {**param_map, **expected}, ANY)

    @pytest.mark.parametrize(
        "param_map",
        [
            pytest.param({ALIAS_PARAMETER: (SecondError,)}, id="other_form_in_map"),
            pytest.param({ALIAS_PARAMETER: ()}, id="no_forms_in_map"),
        ],
    )
    def test_calls_parse_arg_on_definition_with_value_in_brackets_over_one_in_map(
        self, parse_arg, param_map
    ):
        """A request base can list an alias's own type parameter, so the map may already hold it."""
        _parse_alias(OneParameterAlias[FirstError], param_map, frozenset())
        parse_arg.assert_called_with(
            OneParameterAlias.__value__, {ALIAS_PARAMETER: (FirstError,)}, ANY
        )

    @pytest.mark.parametrize(
        ("entry", "param_map", "expected"),
        [
            pytest.param(
                AllDefaultsAlias,
                {T: (ThirdError,), DEFAULT_ALIAS_PARAMETER: (SecondError,)},
                {T: (ThirdError,)},
                id="without_brackets",
            ),
            pytest.param(
                TwoParameterAlias[FirstError],
                {SECOND_ALIAS_PARAMETER: (SecondError,), T: (ThirdError,)},
                {T: (ThirdError,), FIRST_ALIAS_PARAMETER: (FirstError,)},
                id="second_left_out_of_brackets",
            ),
            pytest.param(
                OneParameterAlias[FirstError],
                {EARLIER_PARAMETER: (SecondError,)},
                {EARLIER_PARAMETER: (SecondError,), ALIAS_PARAMETER: (FirstError,)},
                id="other_type_parameter_with_same_name_kept",
            ),
        ],
    )
    def test_calls_parse_arg_on_definition_without_map_values_of_own_type_parameters_left_out(
        self, parse_arg, entry, param_map, expected
    ):
        """One left out must take its default, not a value the map holds from outside the alias."""
        _parse_alias(entry, param_map, frozenset())
        parse_arg.assert_called_with(entry.__value__, expected, ANY)

    def test_leaves_param_map_unchanged(self, parse_arg):
        """The caller uses the same map for its other entries, so a change would affect them."""
        param_map = {T: (FirstError,)}
        _parse_alias(OneParameterAlias[T], param_map, frozenset())
        assert param_map == {T: (FirstError,)}

    @pytest.mark.parametrize(
        ("entry", "already_seen", "expected"),
        [
            pytest.param(PlainAlias, frozenset(), frozenset({PlainAlias}), id="none_followed"),
            pytest.param(PlainAlias, frozenset({U}), frozenset({U, PlainAlias}), id="one_followed"),
            pytest.param(
                PlainAlias, frozenset({T, U}), frozenset({T, U, PlainAlias}), id="two_followed"
            ),
            pytest.param(
                PlainAlias,
                frozenset({OtherAliases.PlainAlias}),
                frozenset({OtherAliases.PlainAlias, PlainAlias}),
                id="other_type_alias_with_same_name_followed",
            ),
            pytest.param(
                OneParameterAlias[FirstError],
                frozenset(),
                frozenset({OneParameterAlias}),
                id="filled",
            ),
            pytest.param(
                OneParameterAlias[()],
                frozenset(),
                frozenset({OneParameterAlias}),
                id="empty_brackets",
            ),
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

    @pytest.mark.parametrize(
        "forms",
        [
            pytest.param((), id="no_forms"),
            pytest.param((FirstError,), id="one_form"),
            pytest.param(
                (FirstError, SharedError), id="several_forms", marks=pytest.mark.doc_example
            ),
            pytest.param((FirstError, SharedError, FirstError), id="repeated_form"),
        ],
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

    @pytest.fixture(autouse=True)
    def holds_placeholder(self, mocker):
        return mocker.patch("call_contract.forms.read._holds_placeholder", return_value=False)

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

    @pytest.mark.parametrize(
        "type_parameter", [pytest.param(T, id="mapped"), pytest.param(D, id="default")]
    )
    def test_leaves_param_map_unchanged(self, fill_generic_form, type_parameter):
        """The caller uses the same map for its other slots, so a change would affect them."""
        param_map = {T: (FirstSuccess,)}
        _parse_arg(type_parameter, param_map)
        assert param_map == {T: (FirstSuccess,)}

    @pytest.mark.doc_example
    def test_returns_empty_tuple_when_only_mapped_type_parameter_has_no_forms(self):
        """A map with no forms in it, as from Base[Never], must not count as an empty map."""
        assert _parse_arg(T, {T: ()}) == ()

    @pytest.mark.parametrize(
        ("type_parameter", "already_seen", "forms"),
        [
            pytest.param(T, frozenset(), (), id="no_forms"),
            pytest.param(T, frozenset(), (None, FirstSuccess), id="none_and_form"),
            pytest.param(
                T,
                frozenset(),
                (SecondSuccess, FirstSuccess),
                id="several_forms",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(T, frozenset(), (FirstSuccess, FirstSuccess), id="repeated_form"),
            pytest.param(D, frozenset(), (SecondSuccess,), id="instead_of_default"),
            pytest.param(D, frozenset(), (), id="no_forms_instead_of_default"),
            pytest.param(
                D, frozenset({D}), (SecondSuccess,), id="instead_of_default_already_followed"
            ),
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
        [
            pytest.param((T, T), id="type_parameter_twice"),
            pytest.param((T, FirstSuccess), id="type_parameter_and_its_form"),
        ],
    )
    def test_returns_same_form_each_time_it_is_listed(
        self, unpack_union, fill_generic_form, entries
    ):
        """Repeats are kept at this point, because get_forms removes them at the end."""
        unpack_union.side_effect = [entries]
        assert _parse_arg(object(), {T: (FirstSuccess,)}) == (FirstSuccess, FirstSuccess)

    @pytest.mark.parametrize(
        ("type_parameter", "param_map", "already_seen", "message"),
        [
            pytest.param(
                D,
                {},
                frozenset({D, ERROR_DEFAULT}),
                "type parameter D leads back to itself",
                id="first_of_two_already_followed",
            ),
            pytest.param(
                ERROR_DEFAULT,
                {},
                frozenset({D, ERROR_DEFAULT}),
                "type parameter ErrorDefault leads back to itself",
                id="second_of_two_already_followed",
            ),
            pytest.param(
                SELF_LOOP,
                {},
                frozenset(),
                "type parameter S leads back to itself",
                id="default_that_is_itself",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                TWO_STEP_LOOP,
                {},
                frozenset(),
                "type parameter A leads back to itself",
                id="two_step_default_loop",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                THREE_STEP_LOOP,
                {},
                frozenset(),
                "type parameter A leads back to itself",
                id="three_step_default_loop",
            ),
            pytest.param(
                EARLIER_PARAMETER_DEFAULT,
                {},
                frozenset(),
                "Type parameter A is left unfilled",
                id="default_that_is_unfilled_type_parameter",
            ),
            pytest.param(
                T,
                {},
                frozenset(),
                "Type parameter T is left unfilled",
                id="unfilled_without_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                T,
                {OTHER_T: (FirstSuccess,)},
                frozenset(),
                "Type parameter T is left unfilled",
                id="unfilled_with_other_of_same_name_in_map",
            ),
        ],
    )
    def test_raises_contract_error_that_names_the_cause(
        self, type_parameter, param_map, already_seen, message
    ):
        with pytest.raises(ContractError, match=message):
            _parse_arg(type_parameter, param_map, already_seen)

    def test_calls_holds_placeholder_on_default(self, holds_placeholder, fill_generic_form):
        _parse_arg(D, {})
        holds_placeholder.assert_called_once_with(FirstSuccess)

    @pytest.mark.doc_example
    def test_raises_contract_error_when_default_holds_placeholder(self, holds_placeholder):
        """pydantic leaves one where it met the loop first, so already_seen never shows it."""
        holds_placeholder.return_value = True
        with pytest.raises(ContractError, match="type parameter D leads back to itself"):
            _parse_arg(D, {})

    @pytest.mark.parametrize(
        ("type_parameter", "param_map", "already_seen", "expected"),
        [
            pytest.param(
                D,
                {},
                frozenset({OTHER_D}),
                (FirstSuccess,),
                id="form_after_other_type_parameter_with_same_name",
            ),
            pytest.param(
                EARLIER_PARAMETER_DEFAULT,
                {EARLIER_PARAMETER: (SecondSuccess,)},
                frozenset(),
                (SecondSuccess,),
                id="filled_type_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                THREE_STEP_CHAIN_END, {}, frozenset(), (FirstSuccess,), id="three_step_chain"
            ),
            pytest.param(
                NEVER_DEFAULT, {}, frozenset(), (), id="never", marks=pytest.mark.doc_example
            ),
            pytest.param(NONE_DEFAULT, {}, frozenset(), (None,), id="none"),
        ],
    )
    def test_returns_values_default_stands_for(
        self, fill_generic_form, type_parameter, param_map, already_seen, expected
    ):
        assert _parse_arg(type_parameter, param_map, already_seen) == expected

    @pytest.mark.parametrize(
        ("arg", "alias", "expected_already_seen"),
        [
            pytest.param(ALIAS_DEFAULT, PlainAlias, frozenset({U, ALIAS_DEFAULT}), id="default"),
            pytest.param(PlainAlias, PlainAlias, frozenset({U}), id="plain"),
            pytest.param(OneParameterAlias[T], OneParameterAlias[T], frozenset({U}), id="filled"),
            pytest.param(
                OneParameterAlias[GenericForm[T]],
                OneParameterAlias[GenericForm[T]],
                frozenset({U}),
                id="filled_with_generic_form",
            ),
        ],
    )
    def test_calls_parse_alias_on_type_alias_with_map_and_already_seen(
        self, parse_alias, arg, alias, expected_already_seen
    ):
        param_map = {T: (FirstSuccess,)}
        _parse_arg(arg, param_map, frozenset({U}))
        parse_alias.assert_called_once_with(alias, param_map, expected_already_seen)

    @pytest.mark.parametrize(
        ("already_seen", "expected"),
        [
            pytest.param(frozenset(), frozenset({D}), id="none_followed"),
            pytest.param(frozenset({U}), frozenset({U, D}), id="one_followed"),
            pytest.param(frozenset({T, U}), frozenset({T, U, D}), id="two_followed"),
        ],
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

    @pytest.mark.parametrize(
        "entries",
        [
            pytest.param((FirstSuccess, T), id="after_form"),
            pytest.param((T, U), id="before_other_unfilled"),
        ],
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

    @pytest.mark.parametrize(
        "forms",
        [
            pytest.param((), id="no_forms"),
            pytest.param((FirstSuccess,), id="one_form"),
            pytest.param((None, FirstSuccess), id="none_and_form"),
            pytest.param((FirstSuccess, FirstSuccess), id="repeated_form"),
        ],
    )
    def test_returns_every_form_from_parse_alias(self, parse_alias, forms):
        parse_alias.return_value = forms
        assert _parse_arg(PlainAlias, {}) == forms

    @pytest.mark.parametrize(
        "entry",
        [
            pytest.param(FirstSuccess, id="form"),
            pytest.param(GenericForm[T], id="generic_form"),
            pytest.param(
                GenericForm[OneParameterAlias[T]], id="generic_form_filled_with_type_alias"
            ),
            pytest.param(list[FirstSuccess], id="list"),
            pytest.param(Annotated[FirstSuccess, {"x": 1}], id="unhashable"),
            pytest.param(Annotated[PlainAlias, 1], id="annotated_type_alias"),
            pytest.param("FirstSuccess", id="string"),
            pytest.param((FirstSuccess, SecondSuccess), id="tuple"),
            pytest.param(None, id="none"),
            pytest.param(NoneType, id="none_type"),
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

    @pytest.mark.parametrize(
        "filled",
        [
            pytest.param(GenericForm[FirstItem], id="form"),
            pytest.param((FirstSuccess, SecondSuccess), id="tuple"),
        ],
    )
    def test_returns_fill_generic_form_result_as_one_item(self, fill_generic_form, filled):
        """A tuple written in place of a form must stay whole, not be split into forms."""
        fill_generic_form.side_effect = [filled]
        assert _parse_arg(GenericForm[T], {}) == (filled,)


class TestRemoveRepeats:
    @pytest.mark.parametrize(
        ("values", "expected"),
        [
            pytest.param((), (), id="empty"),
            pytest.param((FirstSuccess,), (FirstSuccess,), id="one"),
            pytest.param(
                (FirstSuccess, SecondSuccess), (FirstSuccess, SecondSuccess), id="no_repeats"
            ),
            pytest.param(
                (FirstSuccess, OtherForms.FirstSuccess),
                (FirstSuccess, OtherForms.FirstSuccess),
                id="different_forms_with_same_name",
            ),
            pytest.param(
                (GenericForm[FirstItem], GenericForm[SecondItem]),
                (GenericForm[FirstItem], GenericForm[SecondItem]),
                id="generic_form_filled_two_ways",
            ),
            pytest.param(
                (GenericForm[FirstItem], OptionalFieldForm[FirstItem]),
                (GenericForm[FirstItem], OptionalFieldForm[FirstItem]),
                id="two_generic_forms_filled_the_same_way",
            ),
            pytest.param(
                (GenericForm[FirstItem | SecondItem], GenericForm[SecondItem | FirstItem]),
                (GenericForm[FirstItem | SecondItem], GenericForm[SecondItem | FirstItem]),
                id="generic_form_filled_with_union_in_two_orders",
            ),
            pytest.param(
                (GenericForm[PlainAlias], GenericForm[FirstSuccess | SecondSuccess]),
                (GenericForm[PlainAlias], GenericForm[FirstSuccess | SecondSuccess]),
                id="generic_form_filled_with_type_alias_and_its_union",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                (GenericForm[list[None]], GenericForm[list[NoneType]]),
                (GenericForm[list[None]], GenericForm[list[NoneType]]),
                id="generic_form_filled_with_list_of_none_and_of_none_type",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                (SuccessForm, FirstSuccess),
                (SuccessForm, FirstSuccess),
                id="form_after_its_base_class",
            ),
            pytest.param(
                (FirstSuccess, SuccessForm),
                (FirstSuccess, SuccessForm),
                id="form_before_its_base_class",
            ),
            pytest.param(
                (None, "FirstSuccess", int, list[FirstSuccess]),
                (None, "FirstSuccess", int, list[FirstSuccess]),
                id="values_that_are_not_forms",
            ),
            pytest.param(
                (FirstSuccess, "FirstSuccess"),
                (FirstSuccess, "FirstSuccess"),
                id="form_and_its_name_as_string",
            ),
            pytest.param((None, NoneType), (None, NoneType), id="none_and_none_type"),
            pytest.param(
                (FirstSuccess, FirstSuccess, SecondSuccess),
                (FirstSuccess, SecondSuccess),
                id="repeat_next_to_first",
            ),
            pytest.param(
                (FirstSuccess, SecondSuccess, FirstSuccess),
                (FirstSuccess, SecondSuccess),
                id="repeat_further_on",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                (FirstSuccess, SecondSuccess, FirstSuccess, FirstError, SecondSuccess),
                (FirstSuccess, SecondSuccess, FirstError),
                id="several_repeats",
            ),
            pytest.param(
                (FirstSuccess, FirstSuccess, FirstSuccess), (FirstSuccess,), id="all_the_same"
            ),
            pytest.param(
                (list[FirstSuccess], list[FirstSuccess]), (list[FirstSuccess],), id="equal_objects"
            ),
            pytest.param((1, True), (1,), id="equal_values_of_different_types"),
            pytest.param((nan, nan), (nan,), id="same_object_not_equal_to_itself"),
            pytest.param(
                (Annotated[FirstSuccess, {"x": 1}],),
                (Annotated[FirstSuccess, {"x": 1}],),
                id="unhashable",
            ),
            pytest.param(
                (Annotated[FirstSuccess, {"x": 1}], Annotated[FirstSuccess, {"x": 1}]),
                (Annotated[FirstSuccess, {"x": 1}],),
                id="repeated_unhashable",
            ),
            pytest.param(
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
                id="repeated_unhashable_between_forms",
            ),
        ],
    )
    def test_returns_each_value_once_in_first_place(self, values, expected):
        assert _remove_repeats(values) == expected

    def test_returns_first_of_equal_objects(self):
        """Comparing with == cannot show which of two equal objects was kept."""
        first = list[FirstSuccess]
        assert _remove_repeats((first, list[FirstSuccess]))[0] is first


class TestUnpackUnion:
    @pytest.mark.parametrize(
        ("target", "expected"),
        [
            pytest.param(
                FirstSuccess | SecondSuccess,
                (FirstSuccess, SecondSuccess),
                id="two_forms",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                SecondSuccess | FirstSuccess,
                (SecondSuccess, FirstSuccess),
                id="two_forms_in_reverse",
            ),
            pytest.param(T | FirstError, (T, FirstError), id="with_type_parameter"),
            pytest.param(
                FirstError | PlainAlias | SecondError,
                (FirstError, PlainAlias, SecondError),
                id="with_type_alias",
            ),
            pytest.param(FirstSuccess | None, (FirstSuccess, NoneType), id="with_none"),
            pytest.param(
                list[FirstSuccess | SecondSuccess] | FirstError,
                (list[FirstSuccess | SecondSuccess], FirstError),
                id="with_list_of_union",
            ),
            pytest.param(
                Annotated[FirstSuccess, {"x": 1}] | FirstError,
                (Annotated[FirstSuccess, {"x": 1}], FirstError),
                id="with_unhashable",
            ),
            pytest.param(FirstSuccess, (FirstSuccess,), id="form"),
            pytest.param(T, (T,), id="type_parameter"),
            pytest.param(PlainAlias, (PlainAlias,), id="type_alias"),
            pytest.param(
                OneParameterAlias[FirstError],
                (OneParameterAlias[FirstError],),
                id="filled_type_alias",
            ),
            pytest.param(list[FirstSuccess], (list[FirstSuccess],), id="list"),
            pytest.param(
                list[FirstSuccess | SecondSuccess],
                (list[FirstSuccess | SecondSuccess],),
                id="list_of_union",
            ),
            pytest.param(Annotated[FirstSuccess, 1], (Annotated[FirstSuccess, 1],), id="annotated"),
            pytest.param(Literal["a", "b"], (Literal["a", "b"],), id="literal"),
            pytest.param(GenericForm[T], (GenericForm[T],), id="generic_form"),
            pytest.param(type[FirstSuccess], (type[FirstSuccess],), id="type_of"),
            pytest.param("FirstSuccess", ("FirstSuccess",), id="string"),
            pytest.param(
                (FirstSuccess, SecondSuccess), ((FirstSuccess, SecondSuccess),), id="tuple"
            ),
            pytest.param(Any, (Any,), id="any"),
            pytest.param(None, (None,), id="none"),
            pytest.param(ANY, (ANY,), id="equal_to_everything"),
            pytest.param(
                FirstError | Never, (FirstError,), id="with_never", marks=pytest.mark.doc_example
            ),
            pytest.param(
                FirstError | NoReturn,
                (FirstError,),
                id="with_no_return",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                FirstError | Never | NoReturn | SecondError,
                (FirstError, SecondError),
                id="with_never_and_no_return_between_forms",
            ),
            pytest.param(Never | NoReturn, (), id="never_and_no_return_only"),
            pytest.param(Never, (), id="never"),
            pytest.param(NoReturn, (), id="no_return"),
        ],
    )
    def test_returns_members_in_order_without_never_or_no_return(self, target, expected):
        assert _unpack_union(target) == expected
