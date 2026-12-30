from collections.abc import Callable
from operator import methodcaller
from types import NoneType
from typing import Annotated, Any, ForwardRef, Literal, Never, NoReturn, Union

import pytest
from pydantic import BaseModel, PydanticSchemaGenerationError, ValidationError

from call_contract.exceptions import ContractError
from call_contract.forms import ErrorForm, RequestForm, SuccessForm
from call_contract.forms.read import get_forms
from tests.helpers import (
    ALIAS_PARAMETER,
    FORM_INSIDE_ITSELF,
    AllDefaultsAlias,
    FirstError,
    FirstItem,
    FirstSuccess,
    FixedSuccessRequestForm,
    FormEqualToOtherClasses,
    FormInsideItselfAlias,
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
from tests.integration.call_contract.forms.helpers import (
    LOOP_PARAMETER,
    AddsSuccessRequestForm,
    AddsThirdErrorRequestForm,
    AliasDefaultItemRequestForm,
    AliasDefaultRequestForm,
    AliasInBracketsRequestForm,
    AliasInFormInAliasRequestForm,
    AliasInFormInAliasValueRequestForm,
    AliasInFormRequestForm,
    AliasInListValueRequestForm,
    AliasInTwoParameterFormRequestForm,
    AliasLoopDefaultRequestForm,
    AliasOfAlias,
    AliasOfFormWithAlias,
    AliasOfListValueRequestForm,
    AliasOfNone,
    AliasOfOneAlias,
    AliasOfSameNameAlias,
    AliasParameterLeftOutRequestForm,
    AliasParameterRequestForm,
    AliasRequestForm,
    AllDefaultsRequestForm,
    AnnotatedParameterRequestForm,
    BareFormBesideParameterAlias,
    BareFormDefaultRequestForm,
    BareFormSubclass,
    BareFormWithParameterAlias,
    BareGenericFormAlias,
    BothSlotsRequestForm,
    CallableDefaultRequestForm,
    ChainedDefaultsForm,
    ChainedDefaultsRequestForm,
    DeclaredInDefaultRequestForm,
    DefaultAliasParameterRequestForm,
    DefaultedAlias,
    DefaultedAliasParameterRequestForm,
    DefaultedFormRequestForm,
    DefaultedGenericForm,
    DefaultedGenericFormAlias,
    DefaultedGenericModel,
    DefaultItemRequestForm,
    DefaultLoopAlias,
    DictValueRequestForm,
    EarlierDefaultAlias,
    EarlierDefaultForm,
    EarlierDefaultFormRequestForm,
    EarlierParameterInFormRequestForm,
    EqualToOtherClassesRequestForm,
    ErrorAlias,
    EveryFeatureLayerRequestForm,
    FieldsModel,
    FieldsModelRequestForm,
    FilledFormSubclass,
    FormDefaultAlias,
    FormItemRequestForm,
    FormOrGenericFormRequestForm,
    FourStepChainRequestForm,
    GenericClassRequestForm,
    GenericErrorForm,
    GenericErrorFormAlias,
    GenericErrorFormRequestForm,
    GenericFormAlias,
    GenericFormDefaultRequestForm,
    GenericFormLoopRequestForm,
    GenericFormRequestForm,
    GenericFormSubclassRequestForm,
    GenericItem,
    GenericItemValueRequestForm,
    GenericModelFirstRequestForm,
    GenericModelLastRequestForm,
    GenericModelRequestForm,
    GrowingLoopAlias,
    InnerAliasDefaultRequestForm,
    ItemAlias,
    ItemInUnionRequestForm,
    ItemsAlias,
    LeadsIntoLoopAlias,
    LeadsIntoLoopRequestForm,
    ListDefaultRequestForm,
    ListItemRequestForm,
    ListLoopRequestForm,
    ListOfParameterRequestForm,
    ListRepeatRequestForm,
    ListValueRequestForm,
    LoopInsideAliasBracketsRequestForm,
    LoopInsideCallableRequestForm,
    LoopInsideFormRequestForm,
    LoopInsideListRequestForm,
    LoopInsideOtherFormRequestForm,
    LoopInsideTwoFormsRequestForm,
    LoopInsideUnionRequestForm,
    LoopThenUnfilledRequestForm,
    LoopThroughAliasRequestForm,
    MissingAlias,
    MissingDefaultAlias,
    MissingDefaultForm,
    MissingDefaultRequestForm,
    MissingWithParameterAlias,
    NestedNoneRepeatRequestForm,
    NestedNoneUnionRequestForm,
    NestedValueRequestForm,
    NeverAlias,
    NeverAndNoReturnAlias,
    NeverDefaultAlias,
    NeverInDefaultRequestForm,
    NoneAlias,
    NoneDefaultInsideListRequestForm,
    NoneDefaultRequestForm,
    NoneFixedRequestForm,
    NoneRepeatRequestForm,
    NoneUnionFormAlias,
    NoneUnionInEverySlotRequestForm,
    NoneUnionInsideFormRequestForm,
    NoneUnionRequestForm,
    NoReturnAlias,
    NoReturnDefaultRequestForm,
    OptionalFieldFormRequestForm,
    OtherRequestForms,
    OuterAlias,
    OuterDefaultsRequestForm,
    OuterGenericFormRequestForm,
    OuterListValueRequestForm,
    OuterParameterRequestForm,
    PartlyFilledFormAlias,
    PartlyFilledFormRequestForm,
    PartlyFilledRepeatRequestForm,
    PlaceholderNameDefaultRequestForm,
    PlainClassRequestForm,
    RecursiveItemAlias,
    RepeatAfterFillRequestForm,
    RepeatingAlias,
    RepeatThroughAliasRequestForm,
    RequestWithFields,
    SameNameAliases,
    SameNameAsAliasParameterRequestForm,
    SameNameBareBaseRequestForm,
    SameNameParameterInAliasRequestForm,
    SameNameParameterRequestForm,
    SameParameterTwiceRequestForm,
    SecondOrderAlias,
    SecondOrderRequest,
    SelfContainingFormRequestForm,
    SelfLoopAlias,
    SelfLoopDefaultAlias,
    SelfLoopForm,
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
    TwoParameterFormAlias,
    TwoParameterFormRequestForm,
    TwoStepLoopAlias,
    TwoStepLoopRequestForm,
    UndeclaredDefaultRequestForm,
    UndeclaredInOtherBaseRequestForm,
    UndeclaredItemRequestForm,
    UndeclaredParameterAlias,
    UndeclaredParameterRequestForm,
    UnfilledDefaultRequestForm,
    UnfilledFormSubclass,
    UnfilledInnerAliasDefaultRequestForm,
    UnfilledThenLoopRequestForm,
    UnhashableAlias,
    UnhashableDefaultRequestForm,
    UnionDefaultRequestForm,
    UnionLoopRequestForm,
    UnionNamingParameterRequestForm,
    UnrelatedParameterRequestForm,
    UnusedFirstParameterAlias,
    UnusedLoopRequestForm,
    UnusedMissingDefaultAlias,
    UnusedParameterAlias,
    WrittenOutAlias,
    define_request_form_with_looping_default_inside_list,
    define_request_form_with_looping_field,
)


class TestGetFormsPlainRequests:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(RequestForm[FirstSuccess]),
                ((FirstSuccess,), ()),
                id="success_only",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError,)),
                id="success_and_error",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | SecondSuccess, FirstError | SecondError]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
                id="unions_in_both_slots",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[SecondSuccess | FirstSuccess, SecondError | FirstError]),
                ((SecondSuccess, FirstSuccess), (SecondError, FirstError)),
                id="same_unions_in_other_order",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, FirstError | SecondError | ThirdError | SharedError]
                ),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError, SharedError)),
                id="union_of_four_forms",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, NoReturn]),
                ((FirstSuccess,), ()),
                id="no_return_error_slot",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | Never, Never | FirstError]),
                ((FirstSuccess,), (FirstError,)),
                id="never_in_both_unions",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | NoReturn, NoReturn | FirstError]),
                ((FirstSuccess,), (FirstError,)),
                id="no_return_in_both_unions",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess | Never | SecondSuccess, FirstError | NoReturn | SecondError
                    ]
                ),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
                id="never_and_no_return_between_forms",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(build_request(RequestForm[FirstSuccess, FirstError])),
                ((FirstSuccess,), (FirstError,)),
                id="subclass_of_subclass",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                RequestForm[FirstSuccess, FirstError],
                ((FirstSuccess,), (FirstError,)),
                id="parametrised_request_form_passed_directly",
            ),
            pytest.param(
                build_request(RequestForm[Never, FirstError]),
                ((), (FirstError,)),
                id="never_success_slot",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[NoReturn, FirstError]),
                ((), (FirstError,)),
                id="no_return_success_slot",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[Never | NoReturn, FirstError]),
                ((), (FirstError,)),
                id="never_and_no_return_success_slot",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | SubclassForm]),
                ((FirstSuccess, SubclassForm), ()),
                id="form_before_its_subclass",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[SubclassForm | FirstSuccess]),
                ((SubclassForm, FirstSuccess), ()),
                id="subclass_before_its_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | OtherForms.FirstSuccess]),
                ((FirstSuccess, OtherForms.FirstSuccess), ()),
                id="different_forms_with_same_name",
            ),
            pytest.param(
                build_request(RequestForm[SuccessForm, ErrorForm]),
                ((SuccessForm,), (ErrorForm,)),
                id="library_base_forms",
            ),
            pytest.param(
                build_request(RequestForm[FirstError, FirstSuccess]),
                ((FirstError,), (FirstSuccess,)),
                id="forms_in_wrong_slots",
            ),
            pytest.param(
                build_request(RequestForm[SuccessAndErrorForm, SuccessAndErrorForm]),
                ((SuccessAndErrorForm,), (SuccessAndErrorForm,)),
                id="form_of_both_kinds_in_both_slots",
            ),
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
                id="two_layers",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess]),
                ((FirstSuccess,), (SharedError,)),
                id="two_layers_without_error_forms",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess | SecondSuccess, FirstError]),
                ((FirstSuccess, SecondSuccess), (FirstError, SharedError)),
                id="two_layers_with_success_union",
            ),
            pytest.param(
                build_request(TwoSharedErrorsRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SecondSharedError, SharedError)),
                id="three_layers",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    AddsThirdErrorRequestForm[FirstSuccess, SharedError | SecondSharedError]
                ),
                (
                    (FirstSuccess,),
                    (SharedError, SecondSharedError, ThirdError, SecondError, FirstError),
                ),
                id="three_layers_with_error_union",
            ),
            pytest.param(
                build_request(FixedSuccessRequestForm[FirstError]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="base_fixing_success_form",
            ),
            pytest.param(
                build_request(AddsSuccessRequestForm[FirstSuccess]),
                ((FirstSuccess, SecondSuccess), (SharedError,)),
                id="base_adding_success_form",
            ),
            pytest.param(
                build_request(ReorderedParametersRequestForm[FirstError, int, FirstSuccess]),
                ((FirstSuccess,), (FirstError,)),
                id="parameters_in_other_order",
            ),
            pytest.param(
                build_request(SameNameParameterRequestForm[FirstError]),
                ((FirstSuccess,), (SharedError,)),
                id="layer_with_parameter_of_same_name_that_it_does_not_use",
            ),
            pytest.param(
                build_request(OtherRequestForms.RequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="base_with_same_name_as_library_base",
            ),
            pytest.param(
                RequestWithFields,
                ((FirstSuccess,), (FirstError, SharedError)),
                id="request_and_base_with_fields",
            ),
            pytest.param(
                SharedErrorRequestForm[FirstSuccess, FirstError],
                ((FirstSuccess,), (FirstError, SharedError)),
                id="filled_base_passed_directly",
            ),
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess, SharedError | FirstError]),
                ((FirstSuccess,), (SharedError, FirstError)),
                id="request_lists_shared_form_first",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedFirstRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (SharedError, FirstError, SecondSharedError)),
                id="middle_layer_lists_shared_form_first",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedFirstRequestForm[FirstSuccess, FirstError | SharedError]),
                ((FirstSuccess,), (SharedError, FirstError, SecondSharedError)),
                id="middle_layer_lists_shared_form_before_request_does",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedBeforeAddedRequestForm[FirstSuccess, FirstError]),
                ((FirstSuccess,), (FirstError, SharedError, SecondSharedError)),
                id="middle_layer_lists_shared_form_before_its_own",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_returns_forms_with_every_layer_filled_in(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsDefaults:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(FixedSuccessRequestForm),
                ((FirstSuccess,), (SharedError,)),
                id="never_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UnionDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), (FirstError, SecondError)),
                id="union_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(AllDefaultsRequestForm),
                ((FirstSuccess,), (SecondError, FirstError, ThirdError)),
                id="every_parameter_defaulted",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(ChainedDefaultsRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
                id="default_naming_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(ChainedDefaultsRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError,)),
                id="earlier_parameter_filled",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(ChainedDefaultsRequestForm[FirstError, ThirdError]),
                ((FirstSuccess,), (FirstError, ThirdError, SecondError)),
                id="both_parameters_filled",
            ),
            pytest.param(
                build_request(UnionNamingParameterRequestForm),
                ((FirstSuccess,), (SecondError, FirstError)),
                id="union_default_naming_earlier_parameter",
            ),
            pytest.param(
                build_request(FourStepChainRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
                id="chain_of_four_defaults",
            ),
            pytest.param(
                build_request(NeverInDefaultRequestForm),
                ((FirstSuccess,), (FirstError,)),
                id="never_in_union_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NoReturnDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), (SharedError,)),
                id="no_return_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(build_request(build_request(FixedSuccessRequestForm))),
                ((FirstSuccess,), (SharedError,)),
                id="several_bases_without_brackets",
            ),
            pytest.param(
                build_request(OuterDefaultsRequestForm),
                ((SecondSuccess,), (SharedError,)),
                id="outer_defaults_instead_of_inner_defaults",
            ),
            pytest.param(
                build_request(UnrelatedParameterRequestForm[int]),
                ((FirstSuccess,), (SharedError,)),
                id="unrelated_parameter_filled",
            ),
            pytest.param(
                build_request(UnionDefaultRequestForm[FirstSuccess, Never]),
                ((FirstSuccess,), ()),
                id="never_instead_of_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedDefaultsRequestForm),
                ((FirstSuccess,), (FirstError, SecondError)),
                id="two_defaults_naming_same_parameter",
            ),
            pytest.param(
                build_request(SelfLoopRequestForm[FirstSuccess]),
                ((FirstSuccess,), ()),
                id="looping_default_not_used",
            ),
            pytest.param(
                build_request(UnusedLoopRequestForm),
                ((FirstSuccess,), ()),
                id="looping_default_of_parameter_no_form_uses",
            ),
            pytest.param(
                build_request(MissingDefaultRequestForm[FirstSuccess]),
                ((FirstSuccess,), ()),
                id="undefined_default_not_used",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(PlaceholderNameDefaultRequestForm),
                ((PydanticRecursiveRef,), ()),
                id="default_form_with_same_name_as_placeholder_of_pydantic",
            ),
        ],
    )
    def test_returns_forms_when_request_base_has_defaults(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsOtherBases:
    @pytest.mark.parametrize(
        "request_class",
        [
            pytest.param(
                build_request(PlainClass, SharedErrorRequestForm[FirstSuccess, FirstError]),
                id="plain_class_first",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedErrorRequestForm[FirstSuccess, FirstError], PlainClass),
                id="plain_class_last",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(PlainClassRequestForm[FirstSuccess, FirstError]),
                id="plain_class_between_layers",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericClass[int], SharedErrorRequestForm[FirstSuccess, FirstError]),
                id="generic_class_first",
            ),
            pytest.param(
                build_request(GenericClassRequestForm[FirstSuccess, FirstError]),
                id="generic_class_between_layers",
            ),
            pytest.param(
                build_request(GenericModel[int], SharedErrorRequestForm[FirstSuccess, FirstError]),
                id="pydantic_generic_class_first",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericModelFirstRequestForm[FirstSuccess, FirstError]),
                id="pydantic_generic_class_between_layers",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericModelLastRequestForm[FirstSuccess, FirstError]),
                id="pydantic_generic_class_after_layers",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedParameterRequestForm[FirstSuccess, FirstError]),
                id="pydantic_generic_class_sharing_type_parameter",
            ),
            pytest.param(
                build_request(GenericModel, SharedErrorRequestForm[FirstSuccess, FirstError]),
                id="pydantic_generic_class_without_brackets",
            ),
            pytest.param(
                build_request(
                    DefaultedGenericModel, SharedErrorRequestForm[FirstSuccess, FirstError]
                ),
                id="pydantic_generic_class_with_default_without_brackets",
            ),
            pytest.param(
                build_request(
                    GenericModel[GenericForm], SharedErrorRequestForm[FirstSuccess, FirstError]
                ),
                id="pydantic_generic_class_holding_unfilled_form",
            ),
            pytest.param(
                build_request(FieldsModelRequestForm[FirstSuccess, FirstError]),
                id="pydantic_class_with_fields",
            ),
            pytest.param(
                build_request(ThirdError, SharedErrorRequestForm[FirstSuccess, FirstError]),
                id="form_as_base",
            ),
            pytest.param(
                build_request(
                    PlainClass,
                    GenericClass[int],
                    SharedErrorRequestForm[FirstSuccess, FirstError],
                    FieldsModel,
                    GenericModel[int],
                ),
                id="several_other_bases_on_each_side",
            ),
            pytest.param(
                build_request(SameNameBareBaseRequestForm[ThirdError]),
                id="pydantic_generic_class_with_parameter_named_like_one_of_bare_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(OuterParameterRequestForm[ThirdError]),
                id="default_does_not_use_value_given_two_layers_earlier",
            ),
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
                id="one_item_shape",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem | SecondItem]),
                ((GenericForm[FirstItem | SecondItem],), (SharedError,)),
                id="union_of_two_item_shapes",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem | SecondItem | int]),
                ((GenericForm[FirstItem | SecondItem | int],), (SharedError,)),
                id="union_of_three_item_shapes",
            ),
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem | Never]),
                ((GenericForm[FirstItem],), (SharedError,)),
                id="never_in_item_union",
            ),
            pytest.param(
                build_request(ThreeParameterFormRequestForm[FirstItem, SecondItem, int]),
                ((ThreeParameterForm[int, FirstItem, SecondItem],), ()),
                id="three_parameters_in_other_order",
            ),
            pytest.param(
                build_request(PartlyFilledFormRequestForm[SecondItem]),
                ((ThreeParameterForm[FirstItem, SecondItem, int],), ()),
                id="partly_filled",
            ),
            pytest.param(
                build_request(OuterGenericFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
                id="through_three_layers",
            ),
            pytest.param(
                build_request(FormOrGenericFormRequestForm[FirstSuccess]),
                ((FirstSuccess, GenericForm[FirstSuccess]), ()),
                id="form_and_generic_form_in_one_slot",
            ),
            pytest.param(
                build_request(TwoGenericFormsRequestForm[FirstItem, SecondItem]),
                ((GenericForm[FirstItem], GenericForm[SecondItem]), ()),
                id="same_generic_form_with_two_parameters",
            ),
            pytest.param(
                build_request(RepeatAfterFillRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
                id="repeat_once_filled",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(PartlyFilledRepeatRequestForm[SecondItem]),
                ((TwoParameterForm[FirstItem, SecondItem],), ()),
                id="repeat_once_partly_filled_form_is_filled",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericErrorFormRequestForm[str]),
                ((FirstSuccess,), (GenericErrorForm[str],)),
                id="generic_error_form",
            ),
            pytest.param(
                build_request(RequestForm[DefaultedGenericForm]),
                ((DefaultedGenericForm[FirstItem],), ()),
                id="bare_generic_form_with_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[ChainedDefaultsForm]),
                ((ChainedDefaultsForm[FirstItem, FirstItem],), ()),
                id="bare_generic_form_with_default_naming_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[GenericForm[DefaultedGenericForm]]),
                ((GenericForm[DefaultedGenericForm[FirstItem]],), ()),
                id="bare_generic_form_with_default_inside_other_generic_form",
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[Never]),
                ((OptionalFieldForm[Never],), ()),
                id="never_where_form_can_use_it",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[GenericForm[FirstItem] | GenericForm[SecondItem]]),
                ((GenericForm[FirstItem], GenericForm[SecondItem]), ()),
                id="already_filled_two_ways",
            ),
            pytest.param(
                build_request(SameParameterTwiceRequestForm[FirstItem]),
                ((TwoParameterForm[FirstItem, FirstItem],), ()),
                id="same_parameter_twice",
            ),
            pytest.param(
                build_request(BothSlotsRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), (GenericErrorForm[FirstItem],)),
                id="same_parameter_in_both_slots",
            ),
            pytest.param(
                build_request(ListItemRequestForm[FirstItem]),
                ((GenericForm[list[FirstItem]],), ()),
                id="parameter_inside_list",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(FormItemRequestForm[FirstItem]),
                ((GenericForm[OptionalFieldForm[FirstItem]],), ()),
                id="parameter_inside_other_generic_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(ItemInUnionRequestForm[FirstItem]),
                ((GenericForm[FirstItem | SecondItem],), ()),
                id="parameter_inside_union",
            ),
            pytest.param(
                build_request(ListValueRequestForm[FirstItem]),
                ((GenericForm[list[FirstItem]],), (SharedError,)),
                id="parameter_inside_list_passed_to_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(ListValueRequestForm[FirstItem | SecondItem]),
                ((GenericForm[list[FirstItem | SecondItem]],), (SharedError,)),
                id="union_value_inside_list_passed_to_request_base",
            ),
            pytest.param(
                build_request(OuterListValueRequestForm[FirstItem]),
                ((GenericForm[list[list[FirstItem]]],), (SharedError,)),
                id="list_added_by_two_layers",
            ),
            pytest.param(
                build_request(NestedValueRequestForm[FirstItem]),
                ((GenericForm[dict[str, list[OptionalFieldForm[FirstItem]]]],), (SharedError,)),
                id="parameter_inside_form_inside_list_passed_to_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericFormRequestForm[list[DefaultedGenericForm]]),
                ((GenericForm[list[DefaultedGenericForm[FirstItem]]],), (SharedError,)),
                id="bare_generic_form_with_default_inside_list_passed_to_request_base",
            ),
            pytest.param(
                build_request(DictValueRequestForm[FirstItem, str]),
                ((GenericForm[dict[str, FirstItem]],), (SharedError,)),
                id="two_parameters_inside_dict_passed_to_request_base",
            ),
            pytest.param(
                build_request(GenericItemValueRequestForm[FirstItem]),
                ((GenericForm[GenericItem[FirstItem]],), (SharedError,)),
                id="parameter_inside_generic_typed_dict_passed_to_request_base",
            ),
            pytest.param(
                build_request(ListDefaultRequestForm),
                ((GenericForm[list[FirstItem]],), ()),
                id="list_default_naming_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(CallableDefaultRequestForm),
                ((OptionalFieldForm[Callable[[FirstItem], int]],), ()),
                id="callable_default",
            ),
            pytest.param(
                build_request(LoopInsideFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
                id="looping_default_not_used",
            ),
            pytest.param(
                build_request(GenericFormRequestForm[list[FirstItem]]),
                ((GenericForm[list[FirstItem]],), (SharedError,)),
                id="list_as_item",
            ),
            pytest.param(
                build_request(SelfContainingFormRequestForm[FirstItem]),
                ((SelfContainingForm[FirstItem],), ()),
                id="form_that_contains_itself",
            ),
            pytest.param(
                build_request(GenericFormSubclassRequestForm[FirstItem]),
                ((GenericFormSubclass[FirstItem],), ()),
                id="subclass_of_generic_form",
            ),
            pytest.param(
                build_request(RequestForm[FilledFormSubclass]),
                ((FilledFormSubclass,), ()),
                id="subclass_of_filled_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[BareFormSubclass]),
                ((BareFormSubclass[FirstItem],), ()),
                id="subclass_of_bare_generic_form_with_default",
            ),
            pytest.param(
                build_request(EarlierDefaultFormRequestForm[FirstItem]),
                ((EarlierDefaultForm[FirstItem, FirstItem],), ()),
                id="form_default_naming_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(DefaultedFormRequestForm[SecondItem]),
                ((DefaultedGenericForm[SecondItem],), ()),
                id="form_default_replaced",
            ),
            pytest.param(
                build_request(DefaultItemRequestForm[SecondItem]),
                ((GenericForm[SecondItem],), ()),
                id="parameter_default_replaced",
            ),
            pytest.param(
                build_request(GenericFormDefaultRequestForm),
                ((GenericForm[FirstItem], SecondSuccess), ()),
                id="generic_form_default",
            ),
            pytest.param(
                build_request(EarlierParameterInFormRequestForm[FirstItem]),
                ((GenericForm[FirstItem],), ()),
                id="generic_form_default_naming_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(BareFormDefaultRequestForm),
                ((DefaultedGenericForm[FirstItem],), ()),
                id="bare_generic_form_default_with_parameter_of_same_name",
            ),
            pytest.param(
                build_request(TwoParameterFormRequestForm[Never, SecondItem]),
                ((TwoParameterForm[Never, SecondItem],), ()),
                id="never_for_first_of_two_parameters",
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[FormEqualToOtherClasses[int]]),
                ((OptionalFieldForm[FormEqualToOtherClasses[int]],), ()),
                id="value_equal_to_none_type",
            ),
            pytest.param(
                build_request(EqualToOtherClassesRequestForm[FirstItem]),
                ((FormEqualToOtherClasses[FirstItem],), ()),
                id="form_equal_to_other_classes",
            ),
        ],
    )
    def test_returns_generic_forms_with_type_parameters_filled(self, request_class, expected):
        assert get_forms(request_class) == expected

    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(
                    TwoParameterFormRequestForm[
                        Annotated[FirstItem, {"x": 1}], Annotated[FirstItem, {"x": 1}] | SecondItem
                    ]
                ),
                (Annotated[FirstItem, {"x": 1}], Annotated[FirstItem, {"x": 1}] | SecondItem),
                id="two_values",
            ),
            pytest.param(
                build_request(
                    GenericFormRequestForm[((Annotated[FirstItem, {"x": 1}], SecondItem),)]
                ),
                ((Annotated[FirstItem, {"x": 1}], SecondItem),),
                id="tuple_value",
            ),
        ],
    )
    def test_returns_generic_form_filled_with_unhashable_values(self, request_class, expected):
        """pydantic builds a new class each time here, so this compares the values instead."""
        form = get_forms(request_class)[0][0]
        assert vars(form)["__pydantic_generic_metadata__"]["args"] == expected


class TestGetFormsNoneInGenericForms:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(OptionalFieldFormRequestForm[None]),
                ((OptionalFieldForm[None],), ()),
                id="none_value",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[NoneType]),
                ((OptionalFieldForm[None],), ()),
                id="none_type_value",
            ),
            pytest.param(
                build_request(NoneDefaultRequestForm),
                ((OptionalFieldForm[None],), ()),
                id="none_default",
            ),
            pytest.param(
                build_request(NoneUnionRequestForm[None]),
                ((OptionalFieldForm[None],), ()),
                id="none_value_in_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NoneUnionInEverySlotRequestForm[None, None]),
                ((TwoParameterForm[None, None],), (GenericErrorForm[None],)),
                id="none_value_in_every_union_with_none_in_both_slots",
            ),
            pytest.param(
                build_request(NoneFixedRequestForm[SecondItem]),
                ((ThreeParameterForm[None, None, SecondItem],), ()),
                id="none_and_none_type_written_in_partly_filled_form",
            ),
            pytest.param(
                build_request(NoneUnionRequestForm[Never]),
                ((OptionalFieldForm[None],), ()),
                id="never_in_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(ListItemRequestForm[None]),
                ((GenericForm[list[None]],), ()),
                id="none_value_inside_list",
            ),
            pytest.param(
                build_request(ListItemRequestForm[NoneType]),
                ((GenericForm[list[NoneType]],), ()),
                id="none_type_value_inside_list",
            ),
            pytest.param(
                build_request(NoneDefaultInsideListRequestForm),
                ((GenericForm[list[None]],), ()),
                id="none_default_inside_list",
            ),
            pytest.param(
                build_request(ListValueRequestForm[None]),
                ((GenericForm[list[None]],), (SharedError,)),
                id="none_value_inside_list_passed_to_request_base",
            ),
            pytest.param(
                build_request(FormItemRequestForm[None]),
                ((GenericForm[OptionalFieldForm[None]],), ()),
                id="none_value_inside_other_generic_form",
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[FirstItem | None]),
                ((OptionalFieldForm[FirstItem | None],), ()),
                id="union_value_with_none_last",
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[None | FirstItem | SecondItem]),
                ((OptionalFieldForm[None | FirstItem | SecondItem],), ()),
                id="union_value_with_none_first",
            ),
            pytest.param(
                build_request(ListItemRequestForm[FirstItem | None]),
                ((GenericForm[list[FirstItem | None]],), ()),
                id="union_value_with_none_inside_list",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NoneUnionRequestForm[FirstItem]),
                ((OptionalFieldForm[FirstItem | None],), ()),
                id="item_in_union_with_none",
            ),
            pytest.param(
                build_request(NestedNoneUnionRequestForm[FirstItem]),
                ((OptionalFieldForm[list[FirstItem | None]],), ()),
                id="item_in_nested_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NestedNoneUnionRequestForm[None]),
                ((OptionalFieldForm[list[NoneType]],), ()),
                id="none_value_in_nested_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NestedNoneUnionRequestForm[Never]),
                ((OptionalFieldForm[list[NoneType]],), ()),
                id="never_in_nested_union_with_none",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NoneUnionInsideFormRequestForm[None]),
                ((GenericForm[OptionalFieldForm[NoneType]],), ()),
                id="none_value_in_union_with_none_inside_other_generic_form",
            ),
            pytest.param(
                build_request(RequestForm[OptionalFieldForm[NoneType]]),
                ((OptionalFieldForm[NoneType],), ()),
                id="none_type_written_in_filled_form",
            ),
            pytest.param(
                build_request(NoneRepeatRequestForm[None]),
                ((OptionalFieldForm[None],), ()),
                id="repeat_once_filled_with_none",
            ),
            pytest.param(
                build_request(NestedNoneRepeatRequestForm[None]),
                ((OptionalFieldForm[list[NoneType]], OptionalFieldForm[list[None]]), ()),
                id="nested_none_and_none_type_kept_separate",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_returns_generic_forms_that_hold_none(self, request_class, expected):
        """A union turns None into NoneType, and pydantic builds a separate class for each."""
        assert get_forms(request_class) == expected


class TestGetFormsAliases:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(RequestForm[PlainAlias, ErrorAlias]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError)),
                id="alias_in_each_slot",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, ThirdError | ErrorAlias | SharedError]),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError, SharedError)),
                id="between_forms_in_union",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, AliasOfAlias]),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError)),
                id="inside_other_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, AliasOfOneAlias]),
                ((FirstSuccess,), (FirstError, SecondError)),
                id="inside_other_alias_on_its_own",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SharedErrorRequestForm[PlainAlias, ErrorAlias]),
                ((FirstSuccess, SecondSuccess), (FirstError, SecondError, SharedError)),
                id="passed_to_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(AliasInBracketsRequestForm[ErrorAlias]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
                id="in_brackets_of_request_base_and_request",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(AliasDefaultRequestForm),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError, SharedError)),
                id="parameter_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, NeverAlias]),
                ((FirstSuccess,), ()),
                id="alias_of_never",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, NoReturnAlias | FirstError]),
                ((FirstSuccess,), (FirstError,)),
                id="alias_of_no_return_in_union",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, NeverAndNoReturnAlias]),
                ((FirstSuccess,), (FirstError,)),
                id="never_and_no_return_in_union_inside_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, RepeatingAlias]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
                id="repeats_inside_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, ErrorAlias | SameNameAliases.ErrorAlias]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError, SharedError)),
                id="two_aliases_with_same_name",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, AliasOfSameNameAlias]),
                (
                    (FirstSuccess,),
                    (ThirdError, FirstError, SecondError, SharedError, SecondSharedError),
                ),
                id="chain_of_four_aliases_with_repeated_name",
            ),
        ],
    )
    def test_returns_forms_in_place_of_type_alias(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsAliasParameters:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(RequestForm[FirstSuccess, OneParameterAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="one_value",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, OneParameterAlias[FirstError | SecondError]]
                ),
                ((FirstSuccess,), (FirstError, SecondError, SharedError)),
                id="union_value",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OneParameterAlias[ErrorAlias]]),
                ((FirstSuccess,), (FirstError, SecondError, SharedError)),
                id="alias_value",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OneParameterAlias[Never]]),
                ((FirstSuccess,), (SharedError,)),
                id="never_value",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OneParameterAlias[NoReturn]]),
                ((FirstSuccess,), (SharedError,)),
                id="no_return_value",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess, ThreeParameterAlias[FirstError, SecondError, ThirdError]
                    ]
                ),
                (
                    (FirstSuccess,),
                    (SharedError, ThirdError, FirstError, SecondError, SecondSharedError),
                ),
                id="three_values_between_other_forms",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, SwappedAlias[FirstError, SecondError]]),
                ((FirstSuccess,), (SecondError, FirstError)),
                id="parameters_swapped_by_outer_alias",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OuterAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
                id="parameter_passed_to_inner_alias",
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess, OneParameterAlias[FirstError] | OneParameterAlias[SecondError]
                    ]
                ),
                ((FirstSuccess,), (FirstError, SharedError, SecondError)),
                id="same_alias_used_twice",
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess, DefaultedAlias[DefaultedAlias[FirstError], ThirdError]
                    ]
                ),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError)),
                id="same_alias_inside_itself",
            ),
            pytest.param(
                build_request(
                    AliasRequestForm[FirstSuccess, FirstError | SecondError | ThirdError]
                ),
                ((FirstSuccess,), (FirstError, SecondError, ThirdError, SharedError)),
                id="parameter_of_request_base",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, DefaultedAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SecondError)),
                id="value_left_out_with_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, DefaultedAlias[FirstError, ThirdError]]),
                ((FirstSuccess,), (FirstError, ThirdError)),
                id="default_replaced",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, DefaultedAlias[FirstError, Never]]),
                ((FirstSuccess,), (FirstError,)),
                id="never_instead_of_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, EarlierDefaultAlias[FirstError]]),
                ((FirstSuccess,), (FirstError, SharedError, ThirdError)),
                id="alias_default_naming_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, NeverDefaultAlias]),
                ((FirstSuccess,), (SharedError,)),
                id="never_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, AllDefaultsAlias]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="every_default_without_brackets",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, AllDefaultsAlias[()]]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="every_default_with_empty_brackets",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, DefaultLoopAlias[SecondError]]),
                ((FirstSuccess,), (SecondError, FirstError)),
                id="looping_default_not_used",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, MissingDefaultAlias[FirstError]]),
                ((FirstSuccess,), (FirstError,)),
                id="undefined_default_not_used",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, UnusedParameterAlias]),
                ((FirstSuccess,), (FirstError,)),
                id="unused_parameter_left_out",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, UnusedMissingDefaultAlias]),
                ((FirstSuccess,), (FirstError,)),
                id="undefined_default_of_unused_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, UnusedParameterAlias[SecondError]]),
                ((FirstSuccess,), (FirstError,)),
                id="unused_parameter_filled",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, UnusedFirstParameterAlias[SecondError, FirstError]]
                ),
                ((FirstSuccess,), (FirstError,)),
                id="unused_parameter_before_used_one",
            ),
            pytest.param(
                build_request(DeclaredInDefaultRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError, SharedError)),
                id="alias_as_default_filled_from_earlier_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                SecondOrderRequest,
                ((FirstSuccess,), (FirstError, SecondError, SharedError)),
                id="union_value_in_other_order_than_earlier_request",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, SecondOrderAlias]),
                ((FirstSuccess,), (SecondError, FirstError, SharedError)),
                id="union_value_in_other_order_with_own_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(SameNameAsAliasParameterRequestForm[ThirdError]),
                ((FirstSuccess,), (ThirdError, FirstError, SharedError)),
                id="default_with_same_parameter_name_in_request_base",
            ),
            pytest.param(
                build_request(AliasParameterRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError, FirstError, SharedError)),
                id="same_parameter_in_request_base_with_other_value",
            ),
            pytest.param(
                build_request(AliasParameterRequestForm[Never]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="same_parameter_in_request_base_with_never",
            ),
            pytest.param(
                build_request(DefaultAliasParameterRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError, FirstError, SharedError)),
                id="same_parameter_in_request_base_with_value_left_out_of_alias",
            ),
            pytest.param(
                build_request(DefaultedAliasParameterRequestForm[ThirdError]),
                ((FirstSuccess,), (ThirdError, FirstError, SecondError)),
                id="same_parameter_in_request_base_with_second_value_left_out_of_alias",
            ),
            pytest.param(
                build_request(SameNameParameterInAliasRequestForm[SecondError]),
                ((FirstSuccess,), (FirstError, SecondError, SharedError)),
                id="undeclared_parameter_with_same_name_as_parameter_of_outer_alias",
            ),
            pytest.param(
                build_request(UndeclaredParameterRequestForm[SecondError]),
                ((FirstSuccess,), (SecondError, FirstError)),
                id="undeclared_parameter_of_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UndeclaredDefaultRequestForm),
                ((FirstSuccess,), (SecondError, SharedError, ThirdError)),
                id="undeclared_parameter_left_to_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UndeclaredDefaultRequestForm[FirstError]),
                ((FirstSuccess,), (FirstError, SharedError, ThirdError)),
                id="undeclared_default_replaced_through_inner_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UndeclaredDefaultRequestForm[Never]),
                ((FirstSuccess,), (SharedError, ThirdError)),
                id="undeclared_default_replaced_with_never",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UndeclaredInOtherBaseRequestForm[FirstError]),
                ((FirstSuccess,), (FirstError, SecondSharedError, SharedError)),
                id="undeclared_parameter_in_alias_passed_to_other_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(InnerAliasDefaultRequestForm[SecondError]),
                ((FirstSuccess,), (FirstError, SharedError)),
                id="undeclared_parameter_in_alias_used_as_default",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_returns_forms_from_type_alias_with_parameters(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsAliasesWithGenericForms:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(
                    RequestForm[GenericFormAlias[FirstItem], GenericErrorFormAlias[SecondItem]]
                ),
                (
                    (GenericForm[FirstItem], SecondSuccess),
                    (GenericErrorForm[SecondItem], SharedError),
                ),
                id="form_inside_alias_in_each_slot",
            ),
            pytest.param(
                build_request(RequestForm[PartlyFilledFormAlias[SecondItem, int]]),
                ((ThreeParameterForm[int, FirstItem, SecondItem],), ()),
                id="partly_filled_form_inside_alias",
            ),
            pytest.param(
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
                id="several_forms_inside_alias",
            ),
            pytest.param(
                build_request(RequestForm[DefaultedGenericFormAlias]),
                ((DefaultedGenericForm[FirstItem],), ()),
                id="alias_of_form_with_default",
            ),
            pytest.param(
                build_request(RequestForm[BareFormBesideParameterAlias[SecondItem]]),
                ((GenericForm[SecondItem], DefaultedGenericForm[FirstItem]), ()),
                id="bare_form_beside_parameter_of_same_name",
            ),
            pytest.param(
                build_request(GenericFormRequestForm[int | ItemsAlias]),
                ((GenericForm[int | FirstItem | SecondItem],), (SharedError,)),
                id="alias_in_item_union",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(TwoParameterFormRequestForm[NeverAlias, SecondItem]),
                ((TwoParameterForm[Never, SecondItem],), ()),
                id="never_alias_for_first_of_two_parameters",
            ),
            pytest.param(
                build_request(AliasDefaultItemRequestForm),
                ((GenericForm[FirstItem | SecondItem],), ()),
                id="alias_as_item_default",
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[NoneAlias[None]]),
                ((OptionalFieldForm[None],), ()),
                id="alias_adding_none_to_none",
            ),
            pytest.param(
                build_request(AliasOfListValueRequestForm[FirstItem]),
                ((GenericForm[list[FirstItem]],), (SharedError,)),
                id="alias_of_list_passed_to_request_base",
            ),
            pytest.param(
                build_request(AliasInListValueRequestForm[FirstItem]),
                ((GenericForm[list[ItemAlias[FirstItem]]],), (SharedError,)),
                id="alias_inside_list_passed_to_request_base",
            ),
            pytest.param(
                build_request(RequestForm[NoneUnionFormAlias[None]]),
                ((OptionalFieldForm[None],), ()),
                id="none_value_in_union_with_none_inside_alias",
            ),
            pytest.param(
                build_request(ListItemRequestForm[TwoParameterAlias[None, None]]),
                ((GenericForm[list[NoneType]],), ()),
                id="none_given_twice_through_alias_inside_list",
            ),
            pytest.param(
                build_request(RequestForm[FormDefaultAlias]),
                ((GenericForm[FirstItem], SecondSuccess), ()),
                id="form_as_alias_default",
            ),
            pytest.param(
                build_request(AliasInFormInAliasRequestForm[FirstItem]),
                ((GenericForm[FirstItem | SecondItem], SecondSuccess), ()),
                id="alias_inside_form_inside_alias",
            ),
            pytest.param(
                build_request(RepeatThroughAliasRequestForm[FirstItem]),
                ((GenericForm[FirstItem], SecondSuccess), ()),
                id="repeat_through_alias",
            ),
            pytest.param(
                build_request(EveryFeatureLayerRequestForm),
                (
                    (GenericForm[FirstItem | SecondItem], SecondSuccess),
                    (ThirdError, SharedError, GenericErrorForm[FirstItem | SecondItem]),
                ),
                id="every_feature_with_defaults",
            ),
            pytest.param(
                build_request(UndeclaredItemRequestForm[FirstItem]),
                ((GenericForm[FirstItem], SecondSuccess), ()),
                id="form_filled_with_undeclared_parameter_of_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(EveryFeatureLayerRequestForm[SecondItem, SharedError]),
                (
                    (GenericForm[SecondItem], SecondSuccess),
                    (SharedError, ThirdError, GenericErrorForm[SecondItem]),
                ),
                id="every_feature_filled",
            ),
            pytest.param(
                build_request(
                    RequestForm[GenericForm[ItemsAlias] | GenericForm[FirstItem | SecondItem]]
                ),
                ((GenericForm[ItemsAlias], GenericForm[FirstItem | SecondItem]), ()),
                id="form_written_with_and_without_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(AliasInFormRequestForm[FirstItem]),
                ((GenericForm[ItemAlias[FirstItem]],), ()),
                id="alias_in_form_brackets_filled_from_request_base",
            ),
            pytest.param(
                build_request(AliasInTwoParameterFormRequestForm[SecondItem]),
                ((TwoParameterForm[ItemsAlias, SecondItem],), ()),
                id="alias_in_form_brackets_beside_parameter",
            ),
            pytest.param(
                build_request(RequestForm[AliasOfFormWithAlias[FirstItem]]),
                ((GenericForm[ItemAlias[FirstItem]],), ()),
                id="alias_in_form_brackets_inside_other_alias",
            ),
            pytest.param(
                build_request(AliasInFormInAliasValueRequestForm[FirstItem]),
                ((GenericForm[ItemAlias[FirstItem]], SecondSuccess), ()),
                id="alias_in_form_brackets_inside_value_of_other_alias",
            ),
            pytest.param(
                build_request(RequestForm[FormInsideItselfAlias]),
                ((FORM_INSIDE_ITSELF,), ()),
                id="alias_that_names_itself_in_form_brackets",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[GenericForm[RecursiveItemAlias]]),
                ((GenericForm[RecursiveItemAlias],), ()),
                id="recursive_alias_written_in_form_brackets",
            ),
            pytest.param(
                build_request(GenericFormRequestForm[RecursiveItemAlias]),
                ((GenericForm[FirstItem | list[RecursiveItemAlias]],), (SharedError,)),
                id="recursive_alias_as_item",
            ),
        ],
    )
    def test_returns_generic_forms_used_with_type_aliases(self, request_class, expected):
        assert get_forms(request_class) == expected


class TestGetFormsFormValidation:
    @pytest.mark.parametrize(
        ("request_class", "data"),
        [
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem]),
                {"total_count": 1, "items": [{"number": 1, "title": "text"}]},
                id="form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(AliasInFormRequestForm[FirstItem]),
                {"total_count": 2, "items": [{"number": 1, "title": "text"}, {"login": "text"}]},
                id="alias_inside_form",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_returns_generic_form_that_accepts_data_of_its_shape(self, request_class, data):
        validate = methodcaller("model_validate", data)
        assert validate(get_forms(request_class)[0][0]).model_dump() == data

    @pytest.mark.parametrize(
        ("request_class", "slot", "data", "message"),
        [
            pytest.param(
                build_request(GenericFormRequestForm[FirstItem]),
                0,
                {"total_count": 1, "items": ["text"]},
                r"items\.0\n.*valid dictionary",
                id="form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericErrorFormRequestForm[FirstItem]),
                1,
                {"detail": "text"},
                r"detail\n.*valid dictionary",
                id="error_form",
            ),
            pytest.param(
                build_request(ListValueRequestForm[FirstItem]),
                0,
                {"total_count": 1, "items": [["text"]]},
                r"items\.0\.0\n.*valid dictionary",
                id="list_passed_to_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(OptionalFieldFormRequestForm[Never]),
                0,
                {"value": "text"},
                r"value\n.*should be None",
                id="never",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(NestedNoneUnionRequestForm[None]),
                0,
                {"value": ["text"]},
                r"value\.0\n.*should be None",
                id="none_inside_list",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(AliasInFormRequestForm[FirstItem]),
                0,
                {"total_count": 1, "items": ["text"]},
                r"items\.0\.FirstItem\n.*valid dictionary",
                id="alias_inside_form",
            ),
            pytest.param(
                build_request(RequestForm[FormInsideItselfAlias]),
                0,
                {"total_count": 1, "items": [{"total_count": 1, "items": ["text"]}]},
                r"items\.0\.items\.0\n.*instance of GenericForm",
                id="alias_that_names_itself_two_levels_down",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_returns_generic_form_that_rejects_data_of_other_shapes(
        self, request_class, slot, data, message
    ):
        """pydantic accepts anything for an unfilled parameter, which comparing classes can miss."""
        validate = methodcaller("model_validate", data)
        form = get_forms(request_class)[slot][0]
        with pytest.raises(ValidationError, match=message):
            validate(form)


class TestGetFormsValuesThatAreNotForms:
    @pytest.mark.parametrize(
        ("request_class", "expected"),
        [
            pytest.param(
                build_request(RequestForm[list[FirstSuccess] | list[SecondSuccess]]),
                ((list[FirstSuccess], list[SecondSuccess]), ()),
                id="two_lists",
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, FirstError | list[SecondError] | ThirdError]
                ),
                ((FirstSuccess,), (FirstError, list[SecondError], ThirdError)),
                id="list_between_forms",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, Annotated[FirstError | SecondError, "x"]]),
                ((FirstSuccess,), (Annotated[FirstError | SecondError, "x"],)),
                id="annotated_union",
            ),
            pytest.param(
                build_request(RequestForm[Annotated[FirstSuccess, {"x": 1}]]),
                ((Annotated[FirstSuccess, {"x": 1}],), ()),
                id="unhashable_annotated",
            ),
            pytest.param(
                build_request(RequestForm[Literal["a"]]), ((Literal["a"],), ()), id="literal"
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess | None]),
                ((FirstSuccess, NoneType), ()),
                id="none_in_union",
            ),
            pytest.param(
                build_request(RequestForm[PlainClass]),
                ((PlainClass,), ()),
                id="plain_class",
            ),
            pytest.param(
                build_request(RequestForm[BaseModel]), ((BaseModel,), ()), id="base_model_itself"
            ),
            pytest.param(
                build_request(RequestForm[FieldsModel]),
                ((FieldsModel,), ()),
                id="pydantic_class",
            ),
            pytest.param(
                build_request(RequestForm["FirstSuccess"]), (("FirstSuccess",), ()), id="string"
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, Union[FirstError, "SecondError"]]),
                ((FirstSuccess,), (FirstError, ForwardRef("SecondError"))),
                id="string_in_union",
            ),
            pytest.param(
                build_request(RequestForm[None]), ((None,), ()), id="none_in_success_slot"
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, None]),
                ((FirstSuccess,), (None,)),
                id="none_in_error_slot",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, Any]), ((FirstSuccess,), (Any,)), id="any"
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, ()]),
                ((FirstSuccess,), ((),)),
                id="empty_tuple",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, FirstError()]),
                ((FirstSuccess,), (FirstError(),)),
                id="form_instance",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OptionalFieldForm()]),
                ((FirstSuccess,), (OptionalFieldForm(),)),
                id="generic_form_instance",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, RequestForm[FirstSuccess]]),
                ((FirstSuccess,), (RequestForm[FirstSuccess],)),
                id="filled_request_form",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, GenericClass[int]]),
                ((FirstSuccess,), (GenericClass[int],)),
                id="plain_generic_class",
            ),
            pytest.param(
                build_request(GenericModelRequestForm[FirstItem]),
                ((GenericModel[FirstItem],), ()),
                id="pydantic_generic_class",
            ),
            pytest.param(
                build_request(RequestForm[GenericModel[FirstItem]]),
                ((GenericModel[FirstItem],), ()),
                id="filled_pydantic_generic_class",
            ),
            pytest.param(
                build_request(ListOfParameterRequestForm[FirstSuccess]),
                ((list[FirstSuccess],), ()),
                id="list_of_type_parameter",
            ),
            pytest.param(
                build_request(AnnotatedParameterRequestForm[FirstError]),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}],)),
                id="unhashable_annotated_type_parameter",
            ),
            pytest.param(
                build_request(
                    SharedErrorRequestForm[FirstSuccess, Annotated[FirstError, {"x": 1}]]
                ),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}], SharedError)),
                id="unhashable_through_request_base",
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, OneParameterAlias[Annotated[FirstError, {"x": 1}]]]
                ),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}], SharedError)),
                id="unhashable_through_alias",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, AliasOfNone]),
                ((FirstSuccess,), (None,)),
                id="alias_of_none",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, StringAlias]),
                ((FirstSuccess,), ("FirstError",)),
                id="alias_of_string",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, UnhashableAlias]),
                ((FirstSuccess,), (list[Annotated[FirstError, {"x": 1}]],)),
                id="alias_of_unhashable_list",
            ),
            pytest.param(
                build_request(RequestForm[GenericForm[WrittenOutAlias] | WrittenOutAlias]),
                ((GenericForm[WrittenOutAlias], WrittenOutAlias.__value__), ()),
                id="alias_left_as_placeholder_by_pydantic",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(StringDefaultRequestForm),
                (("FirstSuccess",), ()),
                id="string_default",
            ),
            pytest.param(
                build_request(UnhashableDefaultRequestForm),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}],)),
                id="unhashable_default",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, (FirstError, SecondError)]),
                ((FirstSuccess,), ((FirstError, SecondError),)),
                id="tuple_of_forms",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, [FirstError, SecondError]]),
                ((FirstSuccess,), ([FirstError, SecondError],)),
                id="list_of_forms",
            ),
            pytest.param(
                build_request(ListRepeatRequestForm[list[FirstError]]),
                ((FirstSuccess,), (list[FirstError],)),
                id="equal_values_once",
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess,
                        OneParameterAlias[Annotated[FirstError, {"x": 1}]]
                        | Annotated[FirstError, {"x": 1}],
                    ]
                ),
                ((FirstSuccess,), (Annotated[FirstError, {"x": 1}], SharedError)),
                id="unhashable_equal_values_once",
            ),
        ],
    )
    def test_returns_values_that_are_not_forms(self, request_class, expected):
        """Checking forms is Contract's job, so get_forms must not drop these or raise."""
        assert get_forms(request_class) == expected


class TestGetFormsErrors:
    @pytest.mark.parametrize(
        ("request_class", "message"),
        [
            pytest.param(
                build_request(SharedErrorRequestForm),
                "Type parameter S is left unfilled",
                id="unfilled_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(TwoSharedErrorsRequestForm),
                "Type parameter S is left unfilled",
                id="unfilled_base_built_on_other_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[GenericForm]),
                "Type parameter T is left unfilled",
                id="unfilled_generic_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[GenericForm[TwoParameterForm]]),
                "Type parameter A is left unfilled",
                id="unfilled_generic_form_inside_generic_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[TwoParameterFormAlias[FirstItem]]),
                "Type parameter B is left unfilled",
                id="unfilled_second_parameter_of_generic_form",
            ),
            pytest.param(
                build_request(GenericFormRequestForm[list[TwoParameterForm]]),
                "Type parameter A is left unfilled",
                id="unfilled_generic_form_inside_list_passed_to_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[UnfilledFormSubclass]),
                "Type parameter T is left unfilled",
                id="unfilled_subclass_of_bare_generic_form",
            ),
            pytest.param(
                build_request(UnfilledDefaultRequestForm),
                "Type parameter A is left unfilled",
                id="unfilled_parameter_named_by_default",
            ),
            pytest.param(
                build_request(EarlierParameterInFormRequestForm),
                "Type parameter T is left unfilled",
                id="unfilled_parameter_named_by_generic_form_default",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, TwoParameterAlias]),
                "Type parameter A is left unfilled",
                id="unfilled_alias_with_two_parameters",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, TwoParameterAlias[FirstError]]),
                "Type parameter B is left unfilled",
                id="unfilled_second_parameter_of_alias",
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, OneParameterAlias[TwoParameterAlias[FirstError]]]
                ),
                "Type parameter B is left unfilled",
                id="unfilled_inside_value_of_alias",
            ),
            pytest.param(
                build_request(RequestForm[BareGenericFormAlias]),
                "Type parameter T is left unfilled",
                id="unfilled_alias_of_bare_generic_form",
            ),
            pytest.param(
                build_request(RequestForm[BareFormWithParameterAlias[FirstItem]]),
                "Type parameter T is left unfilled",
                id="unfilled_generic_form_in_alias_with_parameter_of_same_name",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, UndeclaredParameterAlias]),
                "Type parameter E is left unfilled",
                id="unfilled_parameter_alias_does_not_declare",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UnfilledInnerAliasDefaultRequestForm[FirstError]),
                "Type parameter E is left unfilled",
                id="unfilled_parameter_alias_does_not_declare_when_alias_is_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                RequestForm[FirstSuccess, OneParameterAlias[FirstError] | ALIAS_PARAMETER],
                "Type parameter A is left unfilled",
                id="unfilled_alias_parameter_used_outside_its_alias",
            ),
            pytest.param(
                build_request(AliasParameterLeftOutRequestForm[SecondError]),
                "Type parameter A is left unfilled",
                id="unfilled_alias_parameter_that_request_base_also_lists",
            ),
            pytest.param(
                build_request(SelfLoopRequestForm),
                "type parameter S leads back to itself",
                id="default_loop_self",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(TwoStepLoopRequestForm),
                "type parameter S leads back to itself",
                id="default_loop_two_steps",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                RequestForm[LOOP_PARAMETER],
                "type parameter B leads back to itself",
                id="default_loop_three_steps",
            ),
            pytest.param(
                build_request(LeadsIntoLoopRequestForm),
                "type parameter P leads back to itself",
                id="default_loop_into_loop_of_other_parameter",
            ),
            pytest.param(
                build_request(UnusedLoopRequestForm[FirstSuccess]),
                "type parameter X leads back to itself",
                id="default_loop_parameter_no_form_uses",
            ),
            pytest.param(
                build_request(UnionLoopRequestForm),
                "type parameter S leads back to itself",
                id="default_loop_through_union",
            ),
            pytest.param(
                build_request(ListLoopRequestForm),
                "type parameter S leads back to itself",
                id="default_loop_through_list",
            ),
            pytest.param(
                build_request(GenericFormLoopRequestForm),
                "type parameter S leads back to itself",
                id="default_loop_through_generic_form",
            ),
            pytest.param(
                build_request(LoopInsideFormRequestForm),
                "type parameter T leads back to itself",
                id="default_loop_through_form_the_base_lists",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(LoopInsideUnionRequestForm),
                "type parameter T leads back to itself",
                id="default_loop_through_form_the_base_lists_in_union",
            ),
            pytest.param(
                build_request(LoopInsideListRequestForm),
                "type parameter T leads back to itself",
                id="default_loop_through_form_the_base_lists_in_list",
            ),
            pytest.param(
                build_request(LoopInsideCallableRequestForm),
                "type parameter T leads back to itself",
                id="default_loop_through_form_the_base_lists_in_callable",
            ),
            pytest.param(
                build_request(LoopInsideOtherFormRequestForm),
                "type parameter T leads back to itself",
                id="default_loop_through_form_the_base_lists_in_other_form",
            ),
            pytest.param(
                build_request(LoopInsideAliasBracketsRequestForm),
                "type parameter T leads back to itself",
                id="default_loop_through_form_the_base_lists_in_alias",
            ),
            pytest.param(
                build_request(LoopInsideTwoFormsRequestForm),
                "type parameter B leads back to itself",
                id="default_loop_two_steps_through_form_the_base_lists",
            ),
            pytest.param(
                build_request(LoopThroughAliasRequestForm),
                "type parameter S leads back to itself",
                id="default_loop_through_alias",
            ),
            pytest.param(
                build_request(RequestForm[SelfLoopForm]),
                "type parameter T leads back to itself",
                id="default_loop_of_generic_form_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, SelfLoopDefaultAlias]),
                "type parameter A leads back to itself",
                id="default_loop_of_alias_parameter",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, SelfLoopAlias]),
                "type alias SelfLoopAlias leads back to itself",
                id="alias_loop_self",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, TwoStepLoopAlias]),
                "type alias TwoStepLoopAlias leads back to itself",
                id="alias_loop_two_steps",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, ThreeStepLoopAlias]),
                "type alias ThreeStepLoopAlias leads back to itself",
                id="alias_loop_three_steps_from_first",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, ThirdStepLoopAlias]),
                "type alias ThirdStepLoopAlias leads back to itself",
                id="alias_loop_three_steps_from_third",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, LeadsIntoLoopAlias]),
                "type alias SelfLoopAlias leads back to itself",
                id="alias_loop_into_loop_of_other_alias",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, GrowingLoopAlias[ThirdError]]),
                "type alias GrowingLoopAlias leads back to itself",
                id="alias_loop_values_that_change_each_time",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, DefaultLoopAlias]),
                "type alias DefaultLoopAlias leads back to itself",
                id="alias_loop_through_own_default",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OneParameterAlias[SelfLoopAlias]]),
                "type alias SelfLoopAlias leads back to itself",
                id="alias_loop_inside_value_of_alias",
            ),
            pytest.param(
                build_request(AliasLoopDefaultRequestForm),
                "type alias SelfLoopAlias leads back to itself",
                id="alias_loop_through_default_of_request_base",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, TooManyValuesLoopAlias[SecondError]]),
                "type alias TooManyValuesLoopAlias leads back to itself",
                id="alias_loop_with_too_many_values",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, OneParameterAlias[FirstError, Never]]),
                "OneParameterAlias was given 2 values in square brackets, but takes at most 1",
                id="too_many_values_extra_never",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess,
                        DefaultedAlias[FirstError, SecondError, ThirdError, SharedError],
                    ]
                ),
                "DefaultedAlias was given 4 values in square brackets, but takes at most 2",
                id="too_many_values_two_extra_values_with_default",
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, TooManyValuesInsideAlias[FirstError]]),
                "OneParameterAlias was given 2 values in square brackets, but takes at most 1",
                id="too_many_values_inside_other_alias",
            ),
            pytest.param(
                build_request(
                    RequestForm[
                        FirstSuccess, OneParameterAlias[TwoParameterAlias[FirstError], SecondError]
                    ]
                ),
                "OneParameterAlias was given 2 values",
                id="too_many_values_with_one_unfilled",
            ),
            pytest.param(
                build_request(
                    RequestForm[FirstSuccess, MissingWithParameterAlias[FirstError, SecondError]]
                ),
                "MissingWithParameterAlias was given 2 values",
                id="too_many_values_for_alias_of_undefined_class",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(UnfilledThenLoopRequestForm),
                "Type parameter S is left unfilled",
                id="both_slots_wrong_unfilled_then_loop",
            ),
            pytest.param(
                build_request(LoopThenUnfilledRequestForm),
                "type parameter S leads back to itself",
                id="both_slots_wrong_loop_then_unfilled",
            ),
            pytest.param(
                build_request(RequestForm),
                r"^Request must subclass RequestForm\[\.\.\.\] with its forms filled in",
                id="no_filled_request_form_in_bare_subclass",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                SeveralBareBasesRequestForm,
                r"^SeveralBareBasesRequestForm must subclass RequestForm\[\.\.\.\]",
                id="no_filled_request_form_in_several_bare_bases_and_plain_class",
            ),
            pytest.param(
                RequestForm,
                r"^RequestForm must subclass RequestForm\[\.\.\.\] with its forms filled in",
                id="no_filled_request_form_in_request_form_itself",
            ),
        ],
    )
    def test_raises_contract_error_that_names_the_cause(self, request_class, message):
        with pytest.raises(ContractError, match=message):
            get_forms(request_class)

    @pytest.mark.doc_example
    def test_raises_type_error_for_bare_subclass_of_request_form(self):
        """ContractError subclasses TypeError, so code that catches TypeError still catches it."""
        with pytest.raises(TypeError, match="^Request must subclass RequestForm"):
            get_forms(build_request(RequestForm))

    @pytest.mark.parametrize(
        ("request_class", "error", "message"),
        [
            pytest.param(
                build_request(MissingDefaultRequestForm),
                NameError,
                "TypeCheckingOnlyForm",
                id="undefined_class_in_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[MissingDefaultForm]),
                NameError,
                "TypeCheckingOnlyForm",
                id="undefined_class_in_default_of_generic_form",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[MissingAlias]),
                NameError,
                "TypeCheckingOnlyForm",
                id="undefined_class_in_alias",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[FirstSuccess, MissingDefaultAlias]),
                NameError,
                "TypeCheckingOnlyForm",
                id="undefined_class_in_alias_default",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(GenericFormRequestForm[Never]),
                PydanticSchemaGenerationError,
                "typing.Never",
                id="never_that_does_not_fit_through_request_base",
                marks=pytest.mark.doc_example,
            ),
            pytest.param(
                build_request(RequestForm[GenericFormAlias[Never]]),
                PydanticSchemaGenerationError,
                "typing.Never",
                id="never_that_does_not_fit_through_alias",
            ),
            pytest.param(
                build_request(ListValueRequestForm[Never]),
                PydanticSchemaGenerationError,
                "typing.Never",
                id="never_that_does_not_fit_inside_list_passed_to_request_base",
            ),
        ],
    )
    def test_propagates_error_from_python_or_pydantic(self, request_class, error, message):
        with pytest.raises(error, match=message):
            get_forms(request_class)

    @pytest.mark.parametrize(
        "define_request_form",
        [
            pytest.param(define_request_form_with_looping_field, id="used_by_field"),
            pytest.param(
                define_request_form_with_looping_default_inside_list,
                id="inside_list_in_form",
                marks=pytest.mark.doc_example,
            ),
        ],
    )
    def test_pydantic_raises_recursion_error_for_looping_default(self, define_request_form):
        """pydantic fails before the request form exists, so get_forms never has to handle it."""
        with pytest.raises(RecursionError, match="maximum recursion depth exceeded"):
            define_request_form()
