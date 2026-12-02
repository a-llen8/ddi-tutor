TAB_ALIASES = {}


def open_tab(at, name):
    """Opens one of the app's views by name. Tests call this, never main_tabs directly."""
    at.session_state["main_tabs"] = TAB_ALIASES.get(name, name)