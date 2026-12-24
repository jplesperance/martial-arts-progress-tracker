"""Packaged Firefox sign-in trials on the authorized trusted test clients."""

import os
import time

import pytest
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.support.ui import WebDriverWait

pytestmark = pytest.mark.e2e


def test_packaged_login_trials(browser, candidate_url: str, synthetic_credential) -> None:
    role, username, password = synthetic_credential
    condition = os.environ["R002_TEST_WAN"]
    assert condition in {"enabled", "disabled"}
    wait = WebDriverWait(browser, 5, ignored_exceptions=(StaleElementReferenceException,))
    browser.get(candidate_url)
    wait.until(
        lambda d: (
            "Version " + os.environ["R001_EXPECTED_BUILD_VERSION"]
            in d.find_element("tag name", "body").text
        )
    )
    for trial in range(1, 6):
        wait.until(lambda d: d.find_elements("name", "username"))
        browser.find_element("name", "username").send_keys(username)
        browser.find_element("name", "password").send_keys(password)
        started = time.monotonic()
        browser.find_element("css selector", "form button").click()
        wait.until(
            lambda d: f"Signed in as {username} ({role})" in d.find_element("tag name", "body").text
        )
        print(
            f"R002 sign-in role={role} wan={condition} trial={trial} elapsed={time.monotonic() - started:.6f}s"
        )
        browser.find_element("xpath", "//button[normalize-space()='Sign out']").click()
        wait.until(lambda d: d.find_elements("name", "username"))
    browser.refresh()
    wait.until(lambda d: d.find_elements("name", "username"))
    assert "Signed in as" not in browser.find_element("tag name", "body").text
