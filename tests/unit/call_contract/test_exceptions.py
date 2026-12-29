import pytest

from call_contract.exceptions import ContractError

pytestmark = pytest.mark.unit


class TestContractError:
    @pytest.mark.doc_example
    def test_is_caught_as_type_error(self):
        with pytest.raises(TypeError, match="left unfilled"):
            raise ContractError("left unfilled")
