from typing import Annotated, Literal, Never, NoReturn

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError

from call_contract.forms import RequestForm
from call_contract.forms.read import get_forms
from tests.helpers import (
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    GenericClass,
    GenericErrorForm,
    GenericForm,
    NestedGenericForm,
    OptionalFieldForm,
    PlainClass,
    SecondError,
    SecondItem,
    SecondSharedError,
    SecondSuccess,
    SharedError,
    SharedErrorRequestForm,
    ThirdError,
    TwoParameterForm,
    TwoSharedErrorsRequestForm,
    build_request,
)
from tests.integration.call_contract.forms.helpers import (
    AddsSuccessRequestForm,
    AddsThirdErrorRequestForm,
    AllDefaultsRequestForm,
    BareMiddleRequestForm,
    ChainedDefaultsRequestForm,
    DefaultedGenericForm,
    DefaultItemRequestForm,
    FieldsModelRequestForm,
    FormOrGenericFormRequestForm,
    GenericErrorFormRequestForm,
    GenericFormDefaultRequestForm,
    GenericFormLoopRequestForm,
    GenericFormRequestForm,
    GenericModelFirstRequestForm,
    GenericModelLastRequestForm,
    LayerFourError,
    LayerFourRequestForm,
    LayerOneError,
    LayerThreeError,
    LayerTwoError,
    MissingDefaultRequestForm,
    NestedGenericFormRequestForm,
    NonGenericRequestForm,
    NoReturnDefaultRequestForm,
    OptionalFieldFormRequestForm,
    OuterGenericFormRequestForm,
    PartlyFilledFormRequestForm,
    PartlyFilledRepeatRequestForm,
    RepeatAfterFillRequestForm,
    SelfLoopRequestForm,
    SharedBeforeAddedRequestForm,
    SharedFirstRequestForm,
    ThreeStepLoopRequestForm,
    TwoParameterFormRequestForm,
    TwoStepLoopRequestForm,
    UnionDefaultRequestForm,
    UnionLoopRequestForm,
    UnrelatedParameterRequestForm,
)

pytestmark = pytest.mark.integration


class TestGetFormsPlainRequests:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(RequestForm[FirstSuccess]),
                ((FirstSuccess,), ()),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(RequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError,)),
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | SecondSuccess, FirstError | SecondError]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
                marks=pytest.mark.doc_example,
            ),
            (build_request(RequestForm[FirstSuccess, Never]), ((FirstSuccess,), ())),
            pytest.param(
                build_request(RequestForm[FirstSuccess, NoReturn]),
                ((FirstSuccess,), ()),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(RequestForm[FirstSuccess, FirstError | Never]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, FirstError | NoReturn]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(build_request(RequestForm[FirstSuccess, FirstError])),
                ((FirstSuccess,), (FirstError,)),
            ),
            (RequestForm[FirstSuccess, FirstError], ((FirstSuccess,), (FirstError,))),
        ],
        ids=[
            "success_only",
            "success_and_error",
            "unions_in_both_slots",
            "never_error_slot",
            "no_return_error_slot",
            "never_in_union",
            "no_return_in_union",
            "subclass_of_subclass",
            "parametrised_request_form_passed_directly",
        ],
    )
    def test_returns_forms_from_each_slot(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsStackedBases:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SharedError)),
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess]),
                ((FirstSuccess,), (SharedError,)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(SharedErrorRequestForm[FirstSuccess | SecondSuccess, FirstError]),
                ((FirstSuccess, SecondSuccess), (FirstError, SharedError)),
            ),
            pytest.param(
                build_request(TwoSharedErrorsRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SecondSharedError, SharedError)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(
                    AddsThirdErrorRequestForm[FirstSuccess, SharedError | SecondSharedError]
                ),
                (
                    (FirstSuccess,),
                    (SharedError, SecondSharedError, ThirdError, SecondError, FirstError),
                ),
            ),
            (
                build_request(LayerFourRequestForm[FirstSuccess, FirstError]),
                (
                    (FirstSuccess,),
                    (FirstError, LayerFourError, LayerThreeError, LayerTwoError, LayerOneError),
                ),
            ),
            (
                build_request(FixedSuccessRequestForm[FirstError]),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(AddsSuccessRequestForm[FirstSuccess]),
                ((FirstSuccess, SecondSuccess), (SharedError,)),
            ),
            (build_request(NonGenericRequestForm), ((FirstSuccess,), (SharedError,))),
        ],
        ids=[
            "two_layers",
            "two_layers_without_error_forms",
            "two_layers_with_success_union",
            "three_layers",
            "three_layers_with_error_union",
            "five_layers",
            "base_fixing_success_form",
            "base_adding_success_form",
            "non_generic_class_between_layers",
        ],
    )
    def test_returns_forms_from_every_layer(self, request_class, expected):
        assert get_forms(request_class) == expected

    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess, SharedError | FirstError]),
                ((FirstSuccess,), (SharedError, FirstError)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(SharedFirstRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (SharedError, FirstError)),
            ),
            pytest.param(
                build_request(SharedBeforeAddedRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SharedError, SecondSharedError)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(
                    TwoSharedErrorsRequestForm[FirstSuccess, SecondSharedError | SharedError]
                ),
                ((FirstSuccess,), (SecondSharedError, SharedError)),
            ),
            (
                build_request(
                    SharedErrorRequestForm[FirstSuccess | FirstSuccess, FirstError | FirstError]
                ),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
        ],
        ids=[
            "request_lists_shared_form_first",
            "middle_layer_lists_shared_form_first",
            "middle_layer_lists_shared_form_before_its_own",
            "request_repeats_every_shared_form",
            "repeats_within_request",
        ],
    )
    def test_returns_repeated_forms_once_in_first_place(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsDefaults:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(FixedSuccessRequestForm),
                ((FirstSuccess,), (SharedError,)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(UnionDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (build_request(AllDefaultsRequestForm), ((FirstSuccess,), (FirstError, SecondError))),
            pytest.param(
                build_request(ChainedDefaultsRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(ChainedDefaultsRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError,)),
            ),
            (
                build_request(ChainedDefaultsRequestForm[FirstError, ThirdError]),
                ((FirstSuccess,), (FirstError, ThirdError, SecondError)),
            ),
            (build_request(GenericFormDefaultRequestForm), ((GenericForm[FirstItem],), ())),
            (
                build_request(NoReturnDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (build_request(BareMiddleRequestForm), ((FirstSuccess,), (SharedError,))),
            (build_request(UnrelatedParameterRequestForm[int]), ((FirstSuccess,), (SharedError,))),
        ],
        ids=[
            "never_default",
            "union_default",
            "every_parameter_defaulted",
            "default_naming_earlier_parameter",
            "earlier_parameter_filled",
            "both_parameters_filled",
            "generic_form_default",
            "no_return_default",
            "bare_middle_layer",
            "unrelated_parameter_in_map",
        ],
    )
    def test_returns_forms_from_defaults(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsPlainClasses:
    @pytest.mark.parametrize(
        "request_class",
        [
            build_request(PlainClass, SharedErrorRequestForm[FirstSuccess, FirstError]),
            build_request(SharedErrorRequestForm[FirstSuccess, FirstError], PlainClass),
            build_request(GenericClass[int], SharedErrorRequestForm[FirstSuccess, FirstError]),
            pytest.param(
                build_request(GenericModelFirstRequestForm[FirstSuccess, FirstError]),
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericModelLastRequestForm[FirstSuccess, FirstError]),
                marks=pytest.mark.doc_example,
            ),
            build_request(FieldsModelRequestForm[FirstSuccess, FirstError]),
        ],
        ids=[
            "plain_class_first",
            "plain_class_last",
            "generic_class",
            "pydantic_generic_class_before_generic_base",
            "pydantic_generic_class_after_generic_base",
            "pydantic_class_with_fields",
        ],
    )
    def test_returns_only_forms_from_request_bases(self, request_class):
        assert get_forms(request_class) == ((FirstSuccess,), (FirstError, SharedError))


class TestGetFormsGenericForms:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), (SharedError,)),
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem | SecondItem]),
                ((GenericForm[FirstItem | SecondItem],), (SharedError,)),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(GenericFormRequestForm[FirstItem | Never]),
                ((GenericForm[FirstItem],), (SharedError,)),
            ),
            (
                build_request(NestedGenericFormRequestForm[FirstItem]),
                ((NestedGenericForm[FirstItem],), ()),
            ),
            (
                build_request(TwoParameterFormRequestForm[FirstItem, SecondItem]),
                ((TwoParameterForm[FirstItem, SecondItem],), ()),
            ),
            (
                build_request(PartlyFilledFormRequestForm[SecondItem]),
                ((TwoParameterForm[FirstItem, SecondItem],), ()),
            ),
            (
                build_request(OuterGenericFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
            ),
            (
                build_request(FormOrGenericFormRequestForm[FirstSuccess]),
                ((FirstSuccess, GenericForm[FirstSuccess]), ()),
            ),
            pytest.param(
                build_request(RepeatAfterFillRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
                marks=pytest.mark.doc_example,
            ),
            (
                build_request(PartlyFilledRepeatRequestForm[SecondItem]),
                ((TwoParameterForm[FirstItem, SecondItem],), ()),
            ),
            (
                build_request(GenericErrorFormRequestForm[str]),
                ((FirstSuccess,), (GenericErrorForm[str],)),
            ),
            pytest.param(
                build_request(RequestForm[DefaultedGenericForm]),
                ((DefaultedGenericForm[FirstItem],), ()),
                marks=pytest.mark.doc_example,
            ),
            (build_request(DefaultItemRequestForm), ((GenericForm[FirstItem],), ())),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[Never]),
                ((OptionalFieldForm[Never],), ()),
                marks=pytest.mark.doc_example,
            ),
            (build_request(RequestForm[GenericForm[FirstItem]]), ((GenericForm[FirstItem],), ())),
        ],
        ids=[
            "one_item_shape",
            "union_of_item_shapes",
            "never_in_item_union",
            "nested",
            "two_parameters",
            "partly_filled",
            "through_three_layers",
            "form_and_generic_form_in_one_slot",
            "repeat_once_filled",
            "repeat_once_partly_filled_form_is_filled",
            "generic_error_form",
            "bare_generic_form_with_default",
            "parameter_default",
            "never_where_form_can_use_it",
            "already_filled",
        ],
    )
    def test_returns_generic_forms_with_type_parameters_filled(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsPassThrough:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (build_request(RequestForm[list[FirstSuccess]]), ((list[FirstSuccess],), ())),
            (
                build_request(RequestForm[Annotated[FirstSuccess, 1]]),
                ((Annotated[FirstSuccess, 1],), ()),
            ),
            (
                build_request(RequestForm[Annotated[FirstSuccess, {"x": 1}]]),
                ((Annotated[FirstSuccess, {"x": 1}],), ()),
            ),
            (build_request(RequestForm[Literal["a"]]), ((Literal["a"],), ())),
            (build_request(RequestForm[FirstSuccess | None]), ((FirstSuccess, type(None)), ())),
            (build_request(RequestForm[BaseModel]), ((BaseModel,), ())),
            (build_request(RequestForm["FirstSuccess"]), (("FirstSuccess",), ())),
            (
                build_request(RequestForm[FirstSuccess, list[FirstError]]),
                ((FirstSuccess,), (list[FirstError],)),
            ),
        ],
        ids=[
            "list",
            "annotated",
            "unhashable_annotated",
            "literal",
            "none_in_union",
            "base_model_itself",
            "string",
            "list_in_error_slot",
        ],
    )
    def test_returns_values_that_are_not_forms_unchanged(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsErrors:
    @pytest.mark.parametrize(
        ("request_class", "name"),
        [
            pytest.param(build_request(SharedErrorRequestForm), "S", marks=pytest.mark.doc_example),
            pytest.param(
                build_request(RequestForm[GenericForm]), "T", marks=pytest.mark.doc_example
            ),
        ],
        ids=["bare_base", "bare_generic_form"],
    )
    def test_raises_unfilled_error_naming_type_parameter(self, request_class, name):
        with pytest.raises(TypeError, match=f"Type parameter {name} is left unfilled"):
            get_forms(request_class)

    @pytest.mark.parametrize(
        "request_class",
        [
            pytest.param(build_request(SelfLoopRequestForm), marks=pytest.mark.doc_example),
            pytest.param(build_request(TwoStepLoopRequestForm), marks=pytest.mark.doc_example),
            build_request(ThreeStepLoopRequestForm),
            build_request(UnionLoopRequestForm),
            build_request(GenericFormLoopRequestForm),
        ],
        ids=["self", "two_steps", "three_steps", "through_union", "through_generic_form"],
    )
    def test_raises_loop_error_for_default_loop(self, request_class):
        with pytest.raises(TypeError, match="leads back to itself"):
            get_forms(request_class)

    def test_raises_name_error_from_reading_default(self):
        with pytest.raises(NameError, match="TypeCheckingOnlyForm"):
            get_forms(build_request(MissingDefaultRequestForm))

    @pytest.mark.doc_example
    def test_raises_pydantic_error_where_never_does_not_fit(self):
        with pytest.raises(PydanticSchemaGenerationError):
            get_forms(build_request(GenericFormRequestForm[Never]))

    @pytest.mark.parametrize(
        ("request_class", "name"),
        [(build_request(RequestForm), "Request"), (RequestForm, "RequestForm")],
        ids=["bare_request_form_subclass", "request_form_itself"],
    )
    def test_raises_type_error_without_filled_request_form(self, request_class, name):
        with pytest.raises(TypeError, match=f"^{name} must subclass RequestForm"):
            get_forms(request_class)
