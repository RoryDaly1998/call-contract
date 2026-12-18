from call_contract.forms import ErrorForm, SuccessForm


class Ok(SuccessForm):
    pass


class Pending(SuccessForm):
    pass


class Accepted(SuccessForm):
    pass


class NotFound(ErrorForm):
    pass


class TimeOut(ErrorForm):
    pass


class RateLimited(ErrorForm):
    pass


def build_request(base):
    class Request(base):
        pass

    return Request
