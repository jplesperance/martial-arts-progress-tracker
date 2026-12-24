"""Protected fixture inputs and existing isolated Firefox profile."""

import json
import os
import stat
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service


@pytest.fixture
def browser():
    settings = {
        name: os.environ.get(name)
        for name in ("R001_FIREFOX_BINARY", "R001_GECKODRIVER", "R001_FIREFOX_PROFILE")
    }
    assert all(settings.values()), "verified browser, driver and trusted profile required"
    options = Options()
    options.binary_location = settings["R001_FIREFOX_BINARY"]
    options.profile = settings["R001_FIREFOX_PROFILE"]
    options.accept_insecure_certs = False
    options.add_argument("-headless")
    with webdriver.Firefox(
        options=options, service=Service(settings["R001_GECKODRIVER"])
    ) as driver:
        yield driver


@pytest.fixture
def synthetic_credential() -> tuple[str, str, str]:
    """Read one test-client role from an operator-created protected disposable file."""
    assert os.environ.get("R002_CONFIRM_SYNTHETIC") == "yes", "disposable test fixture required"
    role = os.environ["R002_TEST_ROLE"]
    assert role in {"student", "instructor"}
    path = Path(os.environ["R002_TEST_CREDENTIAL_FILE"])
    assert path.is_absolute(), "protected fixture path required"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as file:
        metadata = os.fstat(file.fileno())
        assert (
            stat.S_ISREG(metadata.st_mode)
            and metadata.st_uid == os.geteuid()
            and stat.S_IMODE(metadata.st_mode) == 0o600
            and metadata.st_nlink == 1
            and 0 < metadata.st_size <= 2048
        ), "unsafe test credential fixture"
        contents = file.read(2049)
    try:
        data = json.loads(contents)
    except (ValueError, RecursionError):
        pytest.fail("invalid synthetic fixture")
    assert (
        isinstance(data, dict)
        and data.keys() == {"username", "password"}
        and all(isinstance(value, str) for value in data.values())
    ), "invalid synthetic fixture"
    return role, data["username"], data["password"]
