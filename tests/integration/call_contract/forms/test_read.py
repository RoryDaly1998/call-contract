from operator import methodcaller
from types import NoneType
from typing import Annotated, Any, Literal, Never, NoReturn

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError, ValidationError

from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from call_contract.forms.read import get_forms
from tests.helpers import (
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    GenericClass,
    GenericForm,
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
from tests.integration.call_contract.forms.helpers import (
    ALIAS_PARAMETER,
    FIRST_LOOP_PARAMETER,
    LIST_PARAMETER,
    SECOND_LOOP_PARAMETER,
    THIRD_LOOP_PARAMETER,
    AddsSuccessRequestForm,
    AddsThirdErrorRequestForm,
    AliasDefaultItemRequestForm,
    AliasDefaultRequestForm,
    AliasInFormInAliasRequestForm,
    AliasInFormInAliasValueRequestForm,
    AliasInFormRequestForm,
    AliasInTwoParameterFormRequestForm,
    AliasLoopDefaultRequestForm,
    AliasOfAlias,
    AliasOfNone,
    AliasOfSameNameAlias,
    AliasRequestForm,
    AllDefaultsAlias,
    AllDefaultsRequestForm,
    BareFormDefaultRequestForm,
    BareGenericFormAlias,
    BothSlotsRequestForm,
    ChainedDefaultsRequestForm,
    DefaultedAlias,
    DefaultedGenericForm,
    DefaultedGenericFormAlias,
    DefaultedGenericModel,
    DefaultItemRequestForm,
    DefaultLoopAlias,
    EarlierDefaultAlias,
    EarlierDefaultForm,
    EarlierDefaultFormRequestForm,
    EarlierParameterInFormRequestForm,
    ErrorAlias,
    EveryFeatureLayerRequestForm,
    FieldsModelRequestForm,
    FilledFormSubclass,
    FormDefaultAlias,
    FormInsideItselfAlias,
    FormItemRequestForm,
    FormOrGenericFormRequestForm,
    FourStepChainRequestForm,
    GenericErrorForm,
    GenericErrorFormAlias,
    GenericErrorFormRequestForm,
    GenericFormAlias,
    GenericFormDefaultRequestForm,
    GenericFormLoopRequestForm,
    GenericFormRequestForm,
    GenericFormSubclass,
    GenericFormSubclassRequestForm,
    GenericModelFirstRequestForm,
    GenericModelLastRequestForm,
    GenericModelRequestForm,
    GrowingLoopAlias,
    ItemAlias,
    ItemInUnionRequestForm,
    ItemsAlias,
    LeadsIntoLoopAlias,
    LeadsIntoLoopRequestForm,
    ListItemRequestForm,
    ListOfParameterRequestForm,
    ListRepeatRequestForm,
    LoopThenUnfilledRequestForm,
    LoopThroughAliasRequestForm,
    MissingAlias,
    MissingDefaultRequestForm,
    NestedNoneRepeatRequestForm,
    NestedNoneUnionRequestForm,
    NeverAlias,
    NeverDefaultAlias,
    NeverInDefaultRequestForm,
    NeverInUnionAlias,
    NoneAlias,
    NoneDefaultRequestForm,
    NoneFixedRequestForm,
    NoneRepeatRequestForm,
    NoneUnionInEverySlotRequestForm,
    NoneUnionInsideFormRequestForm,
    NoneUnionRequestForm,
    NoReturnAlias,
    NoReturnDefaultRequestForm,
    OptionalFieldFormRequestForm,
    OuterAlias,
    OuterGenericFormRequestForm,
    PartlyFilledFormAlias,
    PartlyFilledFormRequestForm,
    PartlyFilledRepeatRequestForm,
    PlainClassRequestForm,
    RecursiveItemAlias,
    RepeatAfterFillRequestForm,
    RepeatingAlias,
    RepeatThroughAliasRequestForm,
    RequestWithFields,
    SameNameAliases,
    SameNameParameterRequestForm,
    SameParameterTwiceRequestForm,
    SecondStepLoopAlias,
    SelfContainingFormRequestForm,
    SelfLoopAlias,
    SelfLoopRequestForm,
    SeveralBareBasesRequestForm,
    SeveralFormsAlias,
    SharedBeforeAddedRequestForm,
    SharedDefaultsRequestForm,
    SharedFirstRequestForm,
    SharedParameterRequestForm,
    StringAlias,
    StringDefaultRequestForm,
    SubclassForm,
    SuccessAndErrorForm,
    SwappedAlias,
    ThirdStepLoopAlias,
    ThreeParameterAlias,
    ThreeParameterFormRequestForm,
    ThreeStepLoopAlias,
    TooManyValuesInsideAlias,
    TooManyValuesLoopAlias,
    TwoGenericFormsRequestForm,
    TwoParameterFormRequestForm,
    TwoStepLoopAlias,
    TwoStepLoopRequestForm,
    UndeclaredParameterRequestForm,
    UnfilledDefaultRequestForm,
    UnfilledThenLoopRequestForm,
    UnhashableAlias,
    UnhashableDefaultRequestForm,
    UnionDefaultRequestForm,
    UnionLoopRequestForm,
    UnrelatedParameterRequestForm,
    UnusedLoopRequestForm,
    UnusedParameterAlias,
    define_request_form_with_looping_field,
)

pytestmark = pytest.mark.integration


class TestGetFormsPlainRequests:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(RequestForm[FirstSuccess]),
                ((FirstSuccess,), ()),
            ),
            (
                build_request(RequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess | SecondSuccess, FirstError | SecondError]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
            ),
            (
                build_request(RequestForm[SecondSuccess | FirstSuccess, SecondError | FirstError]),
                ((SecondSuccess, FirstSuccess), (SecondError, FirstError)),
            ),
            (
                build_request(
                    RequestForm[FirstSuccess, FirstError | SecondError | ThirdError | SharedError]
                ),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, NoReturn]),
                ((FirstSuccess,), ()),
            ),
            (
                build_request(RequestForm[FirstSuccess | Never, Never | FirstError]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess | NoReturn, NoReturn | FirstError]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(build_request(RequestForm[FirstSuccess, FirstError])),
                ((FirstSuccess,), (FirstError,)),
            ),
            (RequestForm[FirstSuccess, FirstError], ((FirstSuccess,), (FirstError,))),
            (build_request(RequestForm[Never, FirstError]), ((), (FirstError,))),
            (build_request(RequestForm[NoReturn, FirstError]), ((), (FirstError,))),
            (build_request(RequestForm[Never | NoReturn, FirstError]), ((), (FirstError,))),
            (
                build_request(RequestForm[FirstSuccess | SubclassForm]),
                ((FirstSuccess, SubclassForm), ()),
            ),
            (
                build_request(RequestForm[FirstSuccess | OtherForms.FirstSuccess]),
                ((FirstSuccess, OtherForms.FirstSuccess), ()),
            ),
            (
                build_request(RequestForm[GenericForm[FirstItem] | GenericForm[SecondItem]]),
                ((GenericForm[FirstItem], GenericForm[SecondItem]), ()),
            ),
            (
                build_request(RequestForm[SuccessForm, ErrorForm]),
                ((SuccessForm,), (ErrorForm,)),
            ),
            (
                build_request(RequestForm[FirstError, FirstSuccess]),
                ((FirstError,), (FirstSuccess,)),
            ),
            (
                build_request(RequestForm[SuccessAndErrorForm, SuccessAndErrorForm]),
                ((SuccessAndErrorForm,), (SuccessAndErrorForm,)),
            ),
        ],
        ids=[
            "success_only",
            "success_and_error",
            "unions_in_both_slots",
            "same_unions_in_other_order",
            "union_of_four_forms",
            "no_return_error_slot",
            "never_in_both_unions",
            "no_return_in_both_unions",
            "subclass_of_subclass",
            "parametrised_request_form_passed_directly",
            "never_success_slot",
            "no_return_success_slot",
            "never_and_no_return_success_slot",
            "form_and_its_subclass",
            "different_forms_with_same_name",
            "generic_form_filled_two_ways",
            "library_base_forms",
            "forms_in_wrong_slots",
            "form_of_both_kinds_in_both_slots",
        ],
    )
    def test_returns_forms_from_each_slot(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsStackedBases:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(SharedErrorRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(SharedErrorRequestForm[FirstSuccess]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (
                build_request(SharedErrorRequestForm[FirstSuccess | SecondSuccess, FirstError]),
                ((FirstSuccess, SecondSuccess), (FirstError, SharedError)),
            ),
            (
                build_request(TwoSharedErrorsRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SecondSharedError, SharedError)),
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
                build_request(FixedSuccessRequestForm[FirstError]),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(AddsSuccessRequestForm[FirstSuccess]),
                ((FirstSuccess, SecondSuccess), (SharedError,)),
            ),
            (
                build_request(ReorderedParametersRequestForm[FirstError, int, FirstSuccess]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(SameNameParameterRequestForm[FirstError]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (RequestWithFields, ((FirstSuccess,), (FirstError, SharedError))),
            (
                SharedErrorRequestForm[FirstSuccess, FirstError],
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(SharedErrorRequestForm[FirstSuccess, SharedError | FirstError]),
                ((FirstSuccess,), (SharedError, FirstError)),
            ),
            (
                build_request(SharedFirstRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (SharedError, FirstError, SecondSharedError)),
            ),
            (
                build_request(SharedBeforeAddedRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SharedError, SecondSharedError)),
            ),
        ],
        ids=[
            "two_layers",
            "two_layers_without_error_forms",
            "two_layers_with_success_union",
            "three_layers",
            "three_layers_with_error_union",
            "base_fixing_success_form",
            "base_adding_success_form",
            "parameters_in_other_order",
            "layer_with_parameter_of_same_name_that_it_does_not_use",
            "request_and_base_with_fields",
            "filled_base_passed_directly",
            "request_lists_shared_form_first",
            "middle_layer_lists_shared_form_first",
            "middle_layer_lists_shared_form_before_its_own",
        ],
    )
    def test_returns_forms_with_every_layer_filled_in(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsDefaults:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(FixedSuccessRequestForm),
                ((FirstSuccess,), (SharedError,)),
            ),
            (
                build_request(UnionDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (
                build_request(AllDefaultsRequestForm),
                ((FirstSuccess,), (SecondError, FirstError, ThirdError)),
            ),
            (
                build_request(ChainedDefaultsRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (
                build_request(ChainedDefaultsRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError,)),
            ),
            (
                build_request(ChainedDefaultsRequestForm[FirstError, ThirdError]),
                ((FirstSuccess,), (FirstError, ThirdError, SecondError)),
            ),
            (
                build_request(FourStepChainRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (
                build_request(GenericFormDefaultRequestForm),
                ((GenericForm[FirstItem], SecondSuccess), ()),
            ),
            (build_request(NoneDefaultRequestForm), ((OptionalFieldForm[None],), ())),
            (build_request(NeverInDefaultRequestForm), ((FirstSuccess,), (FirstError,))),
            (
                build_request(NoReturnDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (
                build_request(build_request(build_request(FixedSuccessRequestForm))),
                ((FirstSuccess,), (SharedError,)),
            ),
            (build_request(UnrelatedParameterRequestForm[int]), ((FirstSuccess,), (SharedError,))),
            (build_request(UnionDefaultRequestForm[FirstSuccess, Never]), ((FirstSuccess,), ())),
            (
                build_request(SharedDefaultsRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (
                build_request(EarlierParameterInFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
            ),
            (build_request(BareFormDefaultRequestForm), ((DefaultedGenericForm[FirstItem],), ())),
            (build_request(SelfLoopRequestForm[FirstSuccess]), ((FirstSuccess,), ())),
            (build_request(UnusedLoopRequestForm), ((FirstSuccess,), ())),
            (build_request(MissingDefaultRequestForm[FirstSuccess]), ((FirstSuccess,), ())),
        ],
        ids=[
            "never_default",
            "union_default",
            "every_parameter_defaulted",
            "default_naming_earlier_parameter",
            "earlier_parameter_filled",
            "both_parameters_filled",
            "chain_of_four_defaults",
            "generic_form_default",
            "none_default",
            "never_in_union_default",
            "no_return_default",
            "several_bases_without_brackets",
            "unrelated_parameter_filled",
            "never_instead_of_default",
            "two_defaults_naming_same_parameter",
            "generic_form_default_naming_earlier_parameter",
            "bare_generic_form_default_with_parameter_of_same_name",
            "looping_default_not_used",
            "looping_default_of_parameter_no_form_uses",
            "undefined_default_not_used",
        ],
    )
    def test_returns_forms_when_request_base_has_defaults(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsOtherBases:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "request_class",
        [
            build_request(PlainClass, SharedErrorRequestForm[FirstSuccess, FirstError]),
            build_request(SharedErrorRequestForm[FirstSuccess, FirstError], PlainClass),
            build_request(PlainClassRequestForm[FirstSuccess, FirstError]),
            build_request(GenericClass[int], SharedErrorRequestForm[FirstSuccess, FirstError]),
            build_request(GenericModelFirstRequestForm[FirstSuccess, FirstError]),
            build_request(GenericModelLastRequestForm[FirstSuccess, FirstError]),
            build_request(SharedParameterRequestForm[FirstSuccess, FirstError]),
            build_request(GenericModel, SharedErrorRequestForm[FirstSuccess, FirstError]),
            build_request(DefaultedGenericModel, SharedErrorRequestForm[FirstSuccess, FirstError]),
            build_request(FieldsModelRequestForm[FirstSuccess, FirstError]),
            build_request(ThirdError, SharedErrorRequestForm[FirstSuccess, FirstError]),
        ],
        ids=[
            "plain_class_first",
            "plain_class_last",
            "plain_class_between_layers",
            "generic_class",
            "pydantic_generic_class_before_generic_base",
            "pydantic_generic_class_after_generic_base",
            "pydantic_generic_class_sharing_type_parameter",
            "pydantic_generic_class_without_brackets",
            "pydantic_generic_class_with_default_without_brackets",
            "pydantic_class_with_fields",
            "form_as_base",
        ],
    )
    def test_returns_only_forms_from_request_bases(self, request_class):
        assert get_forms(request_class) == ((FirstSuccess,), (FirstError, SharedError))


class TestGetFormsGenericForms:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(GenericFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), (SharedError,)),
            ),
            (
                build_request(GenericFormRequestForm[FirstItem | SecondItem]),
                ((GenericForm[FirstItem | SecondItem],), (SharedError,)),
            ),
            (
                build_request(GenericFormRequestForm[FirstItem | SecondItem | int]),
                ((GenericForm[FirstItem | SecondItem | int],), (SharedError,)),
            ),
            (
                build_request(GenericFormRequestForm[FirstItem | Never]),
                ((GenericForm[FirstItem],), (SharedError,)),
            ),
            (
                build_request(TwoParameterFormRequestForm[FirstItem, SecondItem]),
                ((TwoParameterForm[FirstItem, SecondItem],), ()),
            ),
            (
                build_request(ThreeParameterFormRequestForm[FirstItem, SecondItem, int]),
                ((ThreeParameterForm[int, FirstItem, SecondItem],), ()),
            ),
            (
                build_request(PartlyFilledFormRequestForm[SecondItem]),
                ((ThreeParameterForm[FirstItem, SecondItem, int],), ()),
            ),
            (
                build_request(OuterGenericFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
            ),
            (
                build_request(FormOrGenericFormRequestForm[FirstSuccess]),
                ((FirstSuccess, GenericForm[FirstSuccess]), ()),
            ),
            (
                build_request(TwoGenericFormsRequestForm[FirstItem, SecondItem]),
                ((GenericForm[FirstItem], GenericForm[SecondItem]), ()),
            ),
            (
                build_request(RepeatAfterFillRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
            ),
            (
                build_request(PartlyFilledRepeatRequestForm[SecondItem]),
                ((TwoParameterForm[FirstItem, SecondItem],), ()),
            ),
            (
                build_request(GenericErrorFormRequestForm[str]),
                ((FirstSuccess,), (GenericErrorForm[str],)),
            ),
            (
                build_request(RequestForm[DefaultedGenericForm]),
                ((DefaultedGenericForm[FirstItem],), ()),
            ),
            (build_request(DefaultItemRequestForm), ((GenericForm[FirstItem],), ())),
            (
                build_request(OptionalFieldFormRequestForm[Never]),
                ((OptionalFieldForm[Never],), ()),
            ),
            (build_request(RequestForm[GenericForm[FirstItem]]), ((GenericForm[FirstItem],), ())),
            (
                build_request(SameParameterTwiceRequestForm[FirstItem]),
                ((TwoParameterForm[FirstItem, FirstItem],), ()),
            ),
            (
                build_request(BothSlotsRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), (GenericErrorForm[FirstItem],)),
            ),
            (build_request(ListItemRequestForm[FirstItem]), ((GenericForm[list[FirstItem]],), ())),
            (
                build_request(FormItemRequestForm[FirstItem]),
                ((GenericForm[OptionalFieldForm[FirstItem]],), ()),
            ),
            (
                build_request(ItemInUnionRequestForm[FirstItem]),
                ((GenericForm[FirstItem | SecondItem],), ()),
            ),
            (
                build_request(GenericFormRequestForm[list[FirstItem]]),
                ((GenericForm[list[FirstItem]],), (SharedError,)),
            ),
            (
                build_request(GenericFormRequestForm[OptionalFieldForm[FirstItem]]),
                ((GenericForm[OptionalFieldForm[FirstItem]],), (SharedError,)),
            ),
            (
                build_request(SelfContainingFormRequestForm[FirstItem]),
                ((SelfContainingForm[FirstItem],), ()),
            ),
            (
                build_request(GenericFormSubclassRequestForm[FirstItem]),
                ((GenericFormSubclass[FirstItem],), ()),
            ),
            (build_request(RequestForm[FilledFormSubclass]), ((FilledFormSubclass,), ())),
            (
                build_request(EarlierDefaultFormRequestForm[FirstItem]),
                ((EarlierDefaultForm[FirstItem, FirstItem],), ()),
            ),
            (
                build_request(TwoParameterFormRequestForm[Never, SecondItem]),
                ((TwoParameterForm[Never, SecondItem],), ()),
            ),
        ],
        ids=[
            "one_item_shape",
            "union_of_two_item_shapes",
            "union_of_three_item_shapes",
            "never_in_item_union",
            "two_parameters",
            "three_parameters_in_other_order",
            "partly_filled",
            "through_three_layers",
            "form_and_generic_form_in_one_slot",
            "same_generic_form_with_two_parameters",
            "repeat_once_filled",
            "repeat_once_partly_filled_form_is_filled",
            "generic_error_form",
            "bare_generic_form_with_default",
            "parameter_default",
            "never_where_form_can_use_it",
            "already_filled",
            "same_parameter_twice",
            "same_parameter_in_both_slots",
            "parameter_inside_list",
            "parameter_inside_other_generic_form",
            "parameter_inside_union",
            "list_as_item",
            "generic_form_as_item",
            "form_that_contains_itself",
            "subclass_of_generic_form",
            "subclass_of_filled_form",
            "form_default_naming_earlier_parameter",
            "never_for_first_of_two_parameters",
        ],
    )
    def test_returns_generic_forms_with_type_parameters_filled(self, request_class, expected):
        assert get_forms(request_class) == expected

    def test_returns_generic_form_filled_with_unhashable_values(self):
        one, two = Annotated[FirstItem, {"x": 1}], Annotated[FirstItem, {"x": 1}] | SecondItem
        form = get_forms(build_request(TwoParameterFormRequestForm[one, two]))[0][0]
        assert vars(form)["__pydantic_generic_metadata__"]["args"] == (one, two)

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        "request_class",
        [
            build_request(GenericFormRequestForm[FirstItem]),
            build_request(FormItemRequestForm[FirstItem]),
            build_request(AliasInFormRequestForm[FirstItem]),
            build_request(AliasDefaultItemRequestForm),
            build_request(RequestForm[FormInsideItselfAlias]),
        ],
        ids=[
            "form",
            "form_inside_form",
            "alias_inside_form",
            "alias_default",
            "alias_that_names_itself",
        ],
    )
    def test_returns_generic_form_that_rejects_items_of_other_shapes(self, request_class):
        form = get_forms(request_class)[0][0]
        validate = methodcaller("model_validate", {"total_count": 1, "items": ["text"]})
        with pytest.raises(ValidationError, match=r"items\.0"):
            validate(form)


class TestGetFormsNoneInGenericForms:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (build_request(OptionalFieldFormRequestForm[None]), ((OptionalFieldForm[None],), ())),
            (
                build_request(OptionalFieldFormRequestForm[NoneType]),
                ((OptionalFieldForm[None],), ()),
            ),
            (build_request(NoneUnionRequestForm[None]), ((OptionalFieldForm[None],), ())),
            (
                build_request(NoneUnionInEverySlotRequestForm[None, None]),
                ((TwoParameterForm[None, None],), (GenericErrorForm[None],)),
            ),
            (
                build_request(NoneFixedRequestForm[SecondItem]),
                ((ThreeParameterForm[None, None, SecondItem],), ()),
            ),
            (build_request(NoneUnionRequestForm[Never]), ((OptionalFieldForm[None],), ())),
            (
                build_request(OptionalFieldFormRequestForm[NoneAlias[None]]),
                ((OptionalFieldForm[None],), ()),
            ),
            (build_request(ListItemRequestForm[None]), ((GenericForm[list[None]],), ())),
            (
                build_request(FormItemRequestForm[None]),
                ((GenericForm[OptionalFieldForm[None]],), ()),
            ),
            (
                build_request(OptionalFieldFormRequestForm[None | FirstItem | SecondItem]),
                ((OptionalFieldForm[None | FirstItem | SecondItem],), ()),
            ),
            (
                build_request(ListItemRequestForm[FirstItem | None]),
                ((GenericForm[list[FirstItem | None]],), ()),
            ),
            (
                build_request(NoneUnionRequestForm[FirstItem]),
                ((OptionalFieldForm[FirstItem | None],), ()),
            ),
            (
                build_request(NestedNoneUnionRequestForm[FirstItem]),
                ((OptionalFieldForm[list[FirstItem | None]],), ()),
            ),
            (
                build_request(NestedNoneUnionRequestForm[None]),
                ((OptionalFieldForm[list[NoneType]],), ()),
            ),
            (
                build_request(NestedNoneUnionRequestForm[Never]),
                ((OptionalFieldForm[list[NoneType]],), ()),
            ),
            (
                build_request(NoneUnionInsideFormRequestForm[None]),
                ((GenericForm[OptionalFieldForm[NoneType]],), ()),
            ),
            (
                build_request(RequestForm[OptionalFieldForm[NoneType]]),
                ((OptionalFieldForm[NoneType],), ()),
            ),
            (
                build_request(ListItemRequestForm[TwoParameterAlias[None, None]]),
                ((GenericForm[list[NoneType]],), ()),
            ),
            (build_request(NoneRepeatRequestForm[None]), ((OptionalFieldForm[None],), ())),
            (
                build_request(NestedNoneRepeatRequestForm[None]),
                ((OptionalFieldForm[list[NoneType]], OptionalFieldForm[list[None]]), ()),
            ),
        ],
        ids=[
            "none_value",
            "none_type_value",
            "none_value_in_union_with_none",
            "none_value_in_every_union_with_none_in_both_slots",
            "none_and_none_type_written_in_partly_filled_form",
            "never_in_union_with_none",
            "alias_adding_none_to_none",
            "none_value_inside_list",
            "none_value_inside_other_generic_form",
            "union_value_with_none_first",
            "union_value_with_none_inside_list",
            "item_in_union_with_none",
            "item_in_nested_union_with_none",
            "none_value_in_nested_union_with_none",
            "never_in_nested_union_with_none",
            "none_value_in_union_with_none_inside_other_generic_form",
            "none_type_written_in_filled_form",
            "none_given_twice_through_alias_inside_list",
            "repeat_once_filled_with_none",
            "nested_none_and_none_type_kept_separate",
        ],
    )
    def test_returns_generic_forms_that_hold_none(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsAliases:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(RequestForm[PlainAlias, ErrorAlias]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, ThirdError | ErrorAlias | SharedError]),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, ErrorAlias | SameNameAliases.ErrorAlias]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, AliasOfAlias]),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, SameNameAliases.ErrorAlias]),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, AliasOfSameNameAlias]),
                (
                    (FirstSuccess,),
                    (ThirdError, FirstError, SecondError, SharedError, SecondSharedError),
                ),
            ),
            (
                build_request(SharedErrorRequestForm[PlainAlias, ErrorAlias]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError, SharedError)),
            ),
            (
                build_request(AliasDefaultRequestForm),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError, SharedError)),
            ),
            (build_request(RequestForm[FirstSuccess, NeverAlias]), ((FirstSuccess,), ())),
            (
                build_request(RequestForm[FirstSuccess, NoReturnAlias | FirstError]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, NeverInUnionAlias]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, RepeatingAlias]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
            ),
        ],
        ids=[
            "alias_in_each_slot",
            "between_forms_in_union",
            "two_aliases_with_same_name",
            "inside_other_alias",
            "inside_other_alias_with_same_name",
            "chain_of_four_aliases",
            "passed_to_request_base",
            "parameter_default",
            "alias_of_never",
            "alias_of_no_return_in_union",
            "never_in_union_inside_alias",
            "repeats_inside_alias",
        ],
    )
    def test_returns_forms_in_place_of_type_alias(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsAliasParameters:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(RequestForm[FirstSuccess, OneParameterAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(
                    RequestForm[FirstSuccess, OneParameterAlias[FirstError | SecondError]]
                ),
                ((FirstSuccess,), (FirstError, SecondError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, OneParameterAlias[ErrorAlias]]),
                ((FirstSuccess,), (FirstError, SecondError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, OneParameterAlias[Never]]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, OneParameterAlias[NoReturn]]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (
                build_request(
                    RequestForm[FirstSuccess, TwoParameterAlias[FirstError, SecondError]]
                ),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (
                build_request(
                    RequestForm[
                        FirstSuccess, ThreeParameterAlias[FirstError, SecondError, ThirdError]
                    ]
                ),
                (
                    (FirstSuccess,),
                    (SharedError, ThirdError, FirstError, SecondError, SecondSharedError),
                ),
            ),
            (
                build_request(RequestForm[FirstSuccess, SwappedAlias[FirstError, SecondError]]),
                ((FirstSuccess,), (SecondError, FirstError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, OuterAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
            ),
            (
                build_request(
                    RequestForm[
                        FirstSuccess, OneParameterAlias[FirstError] | OneParameterAlias[SecondError]
                    ]
                ),
                ((FirstSuccess,), (FirstError, SharedError, SecondError)),
            ),
            (
                build_request(
                    RequestForm[
                        FirstSuccess, DefaultedAlias[DefaultedAlias[FirstError], ThirdError]
                    ]
                ),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
            ),
            (
                build_request(
                    AliasRequestForm[FirstSuccess, FirstError | SecondError | ThirdError]
                ),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, DefaultedAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SecondError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, DefaultedAlias[FirstError, ThirdError]]),
                ((FirstSuccess,), (FirstError, ThirdError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, DefaultedAlias[FirstError, Never]]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, EarlierDefaultAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SharedError, ThirdError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, NeverDefaultAlias]),
                ((FirstSuccess,), (SharedError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, AllDefaultsAlias]),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, AllDefaultsAlias[()]]),
                ((FirstSuccess,), (FirstError, SharedError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, DefaultLoopAlias[SecondError]]),
                ((FirstSuccess,), (SecondError, FirstError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, UnusedParameterAlias]),
                ((FirstSuccess,), (FirstError,)),
            ),
            (
                build_request(RequestForm[FirstSuccess, UnusedParameterAlias[SecondError]]),
                ((FirstSuccess,), (FirstError,)),
            ),
        ],
        ids=[
            "one_value",
            "union_value",
            "alias_value",
            "never_value",
            "no_return_value",
            "two_values",
            "three_values_between_other_forms",
            "parameters_swapped_by_outer_alias",
            "parameter_passed_to_inner_alias",
            "same_alias_used_twice",
            "same_alias_inside_itself",
            "parameter_of_request_base",
            "value_left_out_with_default",
            "default_replaced",
            "never_instead_of_default",
            "alias_default_naming_earlier_parameter",
            "never_default",
            "every_default_without_brackets",
            "every_default_with_empty_brackets",
            "looping_default_not_used",
            "unused_parameter_left_out",
            "unused_parameter_filled",
        ],
    )
    def test_returns_forms_from_type_alias_with_parameters(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsAliasesWithGenericForms:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(
                    RequestForm[GenericFormAlias[FirstItem], GenericErrorFormAlias[SecondItem]]
                ),
                (
                    (GenericForm[FirstItem], SecondSuccess),
                    (GenericErrorForm[SecondItem], SharedError),
                ),
            ),
            (
                build_request(RequestForm[PartlyFilledFormAlias[SecondItem, int]]),
                ((ThreeParameterForm[int, FirstItem, SecondItem],), ()),
            ),
            (
                build_request(RequestForm[SeveralFormsAlias[FirstItem, SecondItem]]),
                (
                    (
                        GenericForm[FirstItem],
                        SecondSuccess,
                        GenericForm[list[SecondItem]],
                        GenericForm[OptionalFieldForm[SecondItem]],
                    ),
                    (),
                ),
            ),
            (
                build_request(RequestForm[DefaultedGenericFormAlias]),
                ((DefaultedGenericForm[FirstItem],), ()),
            ),
            (
                build_request(GenericFormRequestForm[int | ItemsAlias]),
                ((GenericForm[int | FirstItem | SecondItem],), (SharedError,)),
            ),
            (
                build_request(TwoParameterFormRequestForm[NeverAlias, SecondItem]),
                ((TwoParameterForm[Never, SecondItem],), ()),
            ),
            (
                build_request(AliasDefaultItemRequestForm),
                ((GenericForm[FirstItem | SecondItem],), ()),
            ),
            (
                build_request(RequestForm[FormDefaultAlias]),
                ((GenericForm[FirstItem], SecondSuccess), ()),
            ),
            (
                build_request(AliasInFormInAliasRequestForm[FirstItem]),
                ((GenericForm[FirstItem | SecondItem], SecondSuccess), ()),
            ),
            (
                build_request(RepeatThroughAliasRequestForm[FirstItem]),
                ((GenericForm[FirstItem], SecondSuccess), ()),
            ),
            (
                build_request(EveryFeatureLayerRequestForm),
                (
                    (GenericForm[FirstItem | SecondItem], SecondSuccess),
                    (ThirdError, SharedError, GenericErrorForm[FirstItem | SecondItem]),
                ),
            ),
            (
                build_request(EveryFeatureLayerRequestForm[SecondItem, SharedError]),
                (
                    (GenericForm[SecondItem], SecondSuccess),
                    (SharedError, ThirdError, GenericErrorForm[SecondItem]),
                ),
            ),
            (build_request(RequestForm[GenericForm[ItemsAlias]]), ((GenericForm[ItemsAlias],), ())),
            (
                build_request(
                    RequestForm[GenericForm[ItemsAlias] | GenericForm[FirstItem | SecondItem]]
                ),
                ((GenericForm[ItemsAlias], GenericForm[FirstItem | SecondItem]), ()),
            ),
            (
                build_request(AliasInFormRequestForm[FirstItem]),
                ((GenericForm[ItemAlias[FirstItem]],), ()),
            ),
            (
                build_request(AliasInTwoParameterFormRequestForm[SecondItem]),
                ((TwoParameterForm[ItemsAlias, SecondItem],), ()),
            ),
            (
                build_request(AliasInFormInAliasValueRequestForm[FirstItem]),
                ((GenericForm[ItemAlias[FirstItem]], SecondSuccess), ()),
            ),
            (
                build_request(RequestForm[GenericForm[RecursiveItemAlias]]),
                ((GenericForm[RecursiveItemAlias],), ()),
            ),
            (
                build_request(GenericFormRequestForm[RecursiveItemAlias]),
                ((GenericForm[FirstItem | list[RecursiveItemAlias]],), (SharedError,)),
            ),
        ],
        ids=[
            "form_inside_alias_in_each_slot",
            "partly_filled_form_inside_alias",
            "several_forms_inside_alias",
            "alias_of_form_with_default",
            "alias_in_item_union",
            "never_alias_for_first_of_two_parameters",
            "alias_as_item_default",
            "form_as_alias_default",
            "alias_inside_form_inside_alias",
            "repeat_through_alias",
            "every_feature_with_defaults",
            "every_feature_filled",
            "alias_written_in_form_brackets",
            "form_written_with_and_without_alias",
            "alias_in_form_brackets_filled_from_request_base",
            "alias_in_form_brackets_beside_parameter",
            "alias_in_form_brackets_inside_value_of_other_alias",
            "recursive_alias_written_in_form_brackets",
            "recursive_alias_as_item",
        ],
    )
    def test_returns_generic_forms_used_with_type_aliases(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsPassThrough:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            (
                build_request(RequestForm[list[FirstSuccess] | list[SecondSuccess]]),
                ((list[FirstSuccess], list[SecondSuccess]), ()),
            ),
            (
                build_request(
                    RequestForm[FirstSuccess, FirstError | list[SecondError] | ThirdError]
                ),
                ((FirstSuccess,), (FirstError, list[SecondError], ThirdError)),
            ),
            (
                build_request(RequestForm[FirstSuccess, Annotated[FirstError | SecondError, "x"]]),
                ((FirstSuccess,), (Annotated[FirstError | SecondError, "x"],)),
            ),
            (
                build_request(RequestForm[Annotated[FirstSuccess, {"x": 1}]]),
                ((Annotated[FirstSuccess, {"x": 1}],), ()),
            ),
            (build_request(RequestForm[Literal["a"]]), ((Literal["a"],), ())),
            (build_request(RequestForm[FirstSuccess | None]), ((FirstSuccess, NoneType), ())),
            (build_request(RequestForm[BaseModel]), ((BaseModel,), ())),
            (build_request(RequestForm["FirstSuccess"]), (("FirstSuccess",), ())),
            (build_request(RequestForm[None]), ((None,), ())),
            (build_request(RequestForm[FirstSuccess, None]), ((FirstSuccess,), (None,))),
            (build_request(RequestForm[FirstSuccess, Any]), ((FirstSuccess,), (Any,))),
            (build_request(RequestForm[FirstSuccess, ()]), ((FirstSuccess,), ((),))),
            (
                build_request(RequestForm[FirstSuccess, FirstError()]),
                ((FirstSuccess,), (FirstError(),)),
            ),
            (
                build_request(RequestForm[FirstSuccess, RequestForm[FirstSuccess]]),
                ((FirstSuccess,), (RequestForm[FirstSuccess],)),
            ),
            (
                build_request(RequestForm[FirstSuccess, GenericClass[int]]),
                ((FirstSuccess,), (GenericClass[int],)),
            ),
            (build_request(GenericModelRequestForm[FirstItem]), ((GenericModel[FirstItem],), ())),
            (
                build_request(ListOfParameterRequestForm[FirstSuccess]),
                ((list[LIST_PARAMETER],), ()),
            ),
            (
                build_request(
                    SharedErrorRequestForm[FirstSuccess, Annotated[FirstError, {"x": 1}]]
                ),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}], SharedError)),
            ),
            (
                build_request(
                    RequestForm[FirstSuccess, OneParameterAlias[Annotated[FirstError, {"x": 1}]]]
                ),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}], SharedError)),
            ),
            (build_request(RequestForm[FirstSuccess, AliasOfNone]), ((FirstSuccess,), (None,))),
            (
                build_request(RequestForm[FirstSuccess, StringAlias]),
                ((FirstSuccess,), ("FirstError",)),
            ),
            (
                build_request(RequestForm[FirstSuccess, UnhashableAlias]),
                ((FirstSuccess,), (list[Annotated[FirstError, {"x": 1}]],)),
            ),
            (build_request(StringDefaultRequestForm), (("FirstSuccess",), ())),
            (
                build_request(UnhashableDefaultRequestForm),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}],)),
            ),
            (
                build_request(RequestForm[FirstSuccess, (FirstError, SecondError)]),
                ((FirstSuccess,), ((FirstError, SecondError),)),
            ),
            (
                build_request(RequestForm[FirstSuccess, [FirstError, SecondError]]),
                ((FirstSuccess,), ([FirstError, SecondError],)),
            ),
            (
                build_request(ListRepeatRequestForm[list[FirstError]]),
                ((FirstSuccess,), (list[FirstError],)),
            ),
        ],
        ids=[
            "two_lists",
            "list_between_forms",
            "annotated_union",
            "unhashable_annotated",
            "literal",
            "none_in_union",
            "base_model_itself",
            "string",
            "none_in_success_slot",
            "none_in_error_slot",
            "any",
            "empty_tuple",
            "form_instance",
            "filled_request_form",
            "plain_generic_class",
            "pydantic_generic_class",
            "list_of_type_parameter",
            "unhashable_through_request_base",
            "unhashable_through_alias",
            "alias_of_none",
            "alias_of_string",
            "alias_of_unhashable_list",
            "string_default",
            "unhashable_default",
            "tuple_of_forms",
            "list_of_forms",
            "equal_values_once",
        ],
    )
    def test_returns_values_that_are_not_forms(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsErrors:
    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "message"),
        [
            (build_request(SharedErrorRequestForm), "Type parameter S is left unfilled"),
            (build_request(RequestForm[GenericForm]), "Type parameter T is left unfilled"),
            (
                build_request(RequestForm[GenericForm[TwoParameterForm]]),
                "Type parameter A is left unfilled",
            ),
            (build_request(UnfilledDefaultRequestForm), "Type parameter A is left unfilled"),
            (build_request(EarlierParameterInFormRequestForm), "Type parameter T is left unfilled"),
            (
                build_request(RequestForm[FirstSuccess, TwoParameterAlias]),
                "Type parameter A is left unfilled",
            ),
            (
                build_request(RequestForm[FirstSuccess, TwoParameterAlias[FirstError]]),
                "Type parameter B is left unfilled",
            ),
            (
                build_request(
                    RequestForm[FirstSuccess, OneParameterAlias[TwoParameterAlias[FirstError]]]
                ),
                "Type parameter B is left unfilled",
            ),
            (build_request(RequestForm[BareGenericFormAlias]), "Type parameter T is left unfilled"),
            (
                build_request(UndeclaredParameterRequestForm[SecondError]),
                "Type parameter E is left unfilled",
            ),
            (
                RequestForm[FirstSuccess, OneParameterAlias[FirstError] | ALIAS_PARAMETER],
                "Type parameter A is left unfilled",
            ),
            (build_request(SelfLoopRequestForm), "type parameter S leads back to itself"),
            (build_request(TwoStepLoopRequestForm), "type parameter S leads back to itself"),
            (RequestForm[FIRST_LOOP_PARAMETER], "type parameter A leads back to itself"),
            (RequestForm[SECOND_LOOP_PARAMETER], "type parameter B leads back to itself"),
            (RequestForm[THIRD_LOOP_PARAMETER], "type parameter C leads back to itself"),
            (build_request(LeadsIntoLoopRequestForm), "type parameter P leads back to itself"),
            (
                build_request(UnusedLoopRequestForm[FirstSuccess]),
                "type parameter X leads back to itself",
            ),
            (build_request(UnionLoopRequestForm), "type parameter S leads back to itself"),
            (build_request(GenericFormLoopRequestForm), "type parameter S leads back to itself"),
            (build_request(LoopThroughAliasRequestForm), "type parameter S leads back to itself"),
            (
                build_request(RequestForm[FirstSuccess, SelfLoopAlias]),
                "type alias SelfLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, TwoStepLoopAlias]),
                "type alias TwoStepLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, ThreeStepLoopAlias]),
                "type alias ThreeStepLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, SecondStepLoopAlias]),
                "type alias SecondStepLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, ThirdStepLoopAlias]),
                "type alias ThirdStepLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, LeadsIntoLoopAlias]),
                "type alias SelfLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, GrowingLoopAlias[ThirdError]]),
                "type alias GrowingLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, DefaultLoopAlias]),
                "type alias DefaultLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, OneParameterAlias[SelfLoopAlias]]),
                "type alias SelfLoopAlias leads back to itself",
            ),
            (
                build_request(AliasLoopDefaultRequestForm),
                "type alias SelfLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, TooManyValuesLoopAlias[SecondError]]),
                "type alias TooManyValuesLoopAlias leads back to itself",
            ),
            (
                build_request(RequestForm[FirstSuccess, OneParameterAlias[FirstError, Never]]),
                "OneParameterAlias was given 2 values in square brackets, but takes at most 1",
            ),
            (
                build_request(
                    RequestForm[
                        FirstSuccess,
                        DefaultedAlias[FirstError, SecondError, ThirdError, SharedError],
                    ]
                ),
                "DefaultedAlias was given 4 values in square brackets, but takes at most 2",
            ),
            (
                build_request(RequestForm[FirstSuccess, TooManyValuesInsideAlias[FirstError]]),
                "OneParameterAlias was given 2 values in square brackets, but takes at most 1",
            ),
            (
                build_request(
                    RequestForm[
                        FirstSuccess, OneParameterAlias[TwoParameterAlias[FirstError], SecondError]
                    ]
                ),
                "OneParameterAlias was given 2 values",
            ),
            (build_request(UnfilledThenLoopRequestForm), "Type parameter S is left unfilled"),
            (build_request(LoopThenUnfilledRequestForm), "type parameter S leads back to itself"),
            (build_request(RequestForm), "^Request must subclass RequestForm"),
            (SeveralBareBasesRequestForm, "^SeveralBareBasesRequestForm must subclass RequestForm"),
            (RequestForm, "^RequestForm must subclass RequestForm"),
        ],
        ids=[
            "unfilled_base",
            "unfilled_generic_form",
            "unfilled_generic_form_inside_generic_form",
            "unfilled_parameter_named_by_default",
            "unfilled_parameter_named_by_generic_form_default",
            "unfilled_alias_with_two_parameters",
            "unfilled_second_parameter_of_alias",
            "unfilled_inside_value_of_alias",
            "unfilled_alias_of_bare_generic_form",
            "unfilled_parameter_alias_does_not_declare",
            "unfilled_alias_parameter_used_outside_its_alias",
            "default_loop_self",
            "default_loop_two_steps",
            "default_loop_three_steps_from_first",
            "default_loop_three_steps_from_second",
            "default_loop_three_steps_from_third",
            "default_loop_into_loop_of_other_parameter",
            "default_loop_parameter_no_form_uses",
            "default_loop_through_union",
            "default_loop_through_generic_form",
            "default_loop_through_alias",
            "alias_loop_self",
            "alias_loop_two_steps",
            "alias_loop_three_steps_from_first",
            "alias_loop_three_steps_from_second",
            "alias_loop_three_steps_from_third",
            "alias_loop_into_loop_of_other_alias",
            "alias_loop_values_that_change_each_time",
            "alias_loop_through_own_default",
            "alias_loop_inside_value_of_alias",
            "alias_loop_through_default_of_request_base",
            "alias_loop_with_too_many_values",
            "too_many_values_extra_never",
            "too_many_values_two_extra_values_with_default",
            "too_many_values_inside_other_alias",
            "too_many_values_with_one_unfilled",
            "both_slots_wrong_unfilled_then_loop",
            "both_slots_wrong_loop_then_unfilled",
            "no_filled_request_form_in_bare_subclass",
            "no_filled_request_form_in_several_bare_bases_and_plain_class",
            "no_filled_request_form_in_request_form_itself",
        ],
    )
    def test_raises_type_error_that_names_the_cause(self, request_class, message):
        with pytest.raises(TypeError, match=message):
            get_forms(request_class)

    @pytest.mark.doc_example
    @pytest.mark.parametrize(
        ("request_class", "error", "message"),
        [
            (build_request(MissingDefaultRequestForm), NameError, "TypeCheckingOnlyForm"),
            (build_request(RequestForm[MissingAlias]), NameError, "TypeCheckingOnlyForm"),
            (
                build_request(GenericFormRequestForm[Never]),
                PydanticSchemaGenerationError,
                "typing.Never",
            ),
            (
                build_request(RequestForm[GenericFormAlias[Never]]),
                PydanticSchemaGenerationError,
                "typing.Never",
            ),
        ],
        ids=[
            "undefined_class_in_default",
            "undefined_class_in_alias",
            "never_that_does_not_fit_through_request_base",
            "never_that_does_not_fit_through_alias",
        ],
    )
    def test_propagates_error_from_python_or_pydantic(self, request_class, error, message):
        with pytest.raises(error, match=message):
            get_forms(request_class)

    def test_pydantic_raises_recursion_error_for_field_that_uses_looping_default(self):
        with pytest.raises(RecursionError, match="maximum recursion depth exceeded"):
            define_request_form_with_looping_field()
