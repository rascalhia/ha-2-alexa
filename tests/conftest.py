import pytest

import custom_components  # noqa: F401 - pin the repo copy before HA looks for it


@pytest.fixture(autouse=True)
async def _custom(hass, enable_custom_integrations):
    yield
    # Stop the retries a failed update leaves scheduled
    for entry in hass.config_entries.async_loaded_entries("ha2alexa"):
        await hass.config_entries.async_unload(entry.entry_id)
