from importlib import import_module


def require_hpi() -> None:
    """Explain a missing HPI installation before importing its providers."""
    try:
        import_module('my')
    except ModuleNotFoundError as error:
        if error.name == 'my':
            error.add_note('This Orger module requires HPI. Install it with `pip install hpi`.')
        raise
