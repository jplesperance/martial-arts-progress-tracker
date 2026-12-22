import os
import time

import pytest
from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait

pytestmark = pytest.mark.e2e


def test_ready_shell(candidate_url: str) -> None:
    firefox = os.environ.get("R001_FIREFOX_BINARY")
    driver_path = os.environ.get("R001_GECKODRIVER")
    profile = os.environ.get("R001_FIREFOX_PROFILE")
    assert firefox and driver_path and profile, (
        "verified browser, driver and trusted profile required"
    )
    options = Options()
    options.binary_location = firefox
    options.profile = profile
    options.accept_insecure_certs = False
    options.add_argument("-headless")
    for trial in range(1, 6):
        with webdriver.Firefox(options=options, service=Service(driver_path)) as driver:
            started = time.monotonic()
            driver.get(candidate_url)
            WebDriverWait(driver, 5, ignored_exceptions=(StaleElementReferenceException,)).until(
                lambda browser: (
                    browser.find_element("css selector", "[role=status]").text == "Ready"
                )
            )
            elapsed = time.monotonic() - started
            print(f"Firefox {driver.capabilities['browserVersion']} trial {trial}: {elapsed:.3f}s")
            assert elapsed <= 5
            body = driver.find_element("tag name", "body").text
            assert "Black Tiger Martial Arts Tracker" in body
            assert "No training records have been initialized." in body
            assert "Version " + os.environ["R001_EXPECTED_BUILD_VERSION"] in body
