class ModemError(Exception):
    pass


class ModemNetworkError(ModemError):
    pass


class ModemResponseError(ModemError):
    pass


class ModemAuthError(ModemError):
    pass


class SessionExpiredError(ModemError):
    pass
