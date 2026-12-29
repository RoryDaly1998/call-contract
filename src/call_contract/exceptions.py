class ContractError(TypeError):
    """
    Raised when a contract is not defined correctly.

    The checks run when the contract's class is defined, so a broken contract fails when its
    module is imported, not on its first call.
    """
