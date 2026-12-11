from workstation_sdk import active_settings


def current_index():
    return active_settings()["search_index"]
