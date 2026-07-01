class MoadianError(Exception):
    pass


class AuthenticationError(MoadianError):
    pass


class InvoiceError(MoadianError):
    pass


class SendInvoiceError(MoadianError):
    pass