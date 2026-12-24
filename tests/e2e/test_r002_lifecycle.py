"""Actual packaged browser password change and current-session revocation."""

import secrets

import pytest
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.support.ui import WebDriverWait

pytestmark = pytest.mark.e2e


def test_packaged_password_change_and_prior_session(
    browser, candidate_url, synthetic_credential
) -> None:
    role, username, password = synthetic_credential
    temporary_password = secrets.token_urlsafe(24)
    wait = WebDriverWait(browser, 5, ignored_exceptions=(StaleElementReferenceException,))
    browser.get(candidate_url)

    def submit_login(value: str) -> None:
        wait.until(lambda d: d.find_elements("name", "username"))
        browser.find_element("name", "username").send_keys(username)
        browser.find_element("name", "password").send_keys(value)
        browser.find_element("css selector", "form button").click()

    def replace_password(old: str, new: str) -> None:
        wait.until(
            lambda d: f"Signed in as {username} ({role})" in d.find_element("tag name", "body").text
        )
        browser.find_element("name", "current").send_keys(old)
        browser.find_element("name", "new").send_keys(new)
        browser.find_element("xpath", "//button[normalize-space()='Change password']").click()
        wait.until(lambda d: d.find_elements("name", "username"))

    submit_login(password)
    replace_password(password, temporary_password)
    submit_login(password)
    wait.until(
        lambda d: any(
            "Sign-in failed" in e.text for e in d.find_elements("css selector", "[role=alert]")
        )
    )
    submit_login(temporary_password)
    replace_password(temporary_password, password)
    submit_login(password)
    wait.until(
        lambda d: f"Signed in as {username} ({role})" in d.find_element("tag name", "body").text
    )
    browser.find_element("xpath", "//button[normalize-space()='Sign out']").click()
    wait.until(lambda d: d.find_elements("name", "username"))
