class MissingValue(Exception):
    pass


class _Strict(dict):
    def __missing__(self, key):
        raise MissingValue(f"the prompt needs '{key}' and the case doesn't have it")


def render(prompt, values):
    return prompt.format_map(_Strict(values))
