"""Which customer is sending. The tenant always comes from the key, never from the body."""


class Unauthorized(Exception):
    pass


class Keys:
    def __init__(self, api_keys):
        self._tenants = dict(api_keys)

    def tenant_for(self, headers):
        tenant = self._tenants.get(headers.get("x-api-key", ""))
        if tenant is None:
            raise Unauthorized("unknown API key")
        return tenant
