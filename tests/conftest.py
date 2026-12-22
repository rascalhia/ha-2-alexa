import custom_components  # noqa: F401 - pin the repo copy before HA looks for it
import pytest


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    return
