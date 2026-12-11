"""Shared setup: one headless Chrome, and clean-up of every note a test adds."""
import os
import shutil
import uuid

import pytest
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://localhost:8082").rstrip("/")


def make_driver():
    options = webdriver.ChromeOptions()
    options.binary_location = shutil.which("google-chrome") or shutil.which("chromium")
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--disable-gpu", "--window-size=1366,900"):
        options.add_argument(arg)
    driver = webdriver.Chrome(service=Service(shutil.which("chromedriver")), options=options)
    driver.set_page_load_timeout(30)
    return driver


class NotesPage:
    """The Notes App page, as a user sees it."""

    def __init__(self, driver):
        self.driver = driver

    def open(self, path="/"):
        self.driver.get(BASE_URL + path)
        return self

    @property
    def box(self):
        return self.driver.find_element(By.NAME, "content")

    @property
    def add_button(self):
        return self.driver.find_element(By.CSS_SELECTOR, "form[action='/add'] button")

    @property
    def texts(self):
        return [e.text for e in self.driver.find_elements(By.CSS_SELECTOR, "li.note .note-text")]

    @property
    def count(self):
        heading = self.driver.find_element(By.TAG_NAME, "h3").text
        return int(heading.split("(")[1].rstrip(")"))

    def _after_reload(self, action):
        """Do something that reloads the page, and wait until the new page is ready.

        The mark is lost when the new page loads. Errors while Chrome is between
        two pages are expected, so they are ignored until the time limit.
        """
        self.driver.execute_script("window.oldPage = true")
        action()
        WebDriverWait(self.driver, 20, ignored_exceptions=[WebDriverException]).until(
            lambda d: d.execute_script(
                "return !window.oldPage && document.readyState === 'complete'"))

    def add(self, text):
        self.box.clear()
        self.box.send_keys(text)
        self._after_reload(self.add_button.click)

    def add_with_enter(self, text):
        self.box.send_keys(text)
        self._after_reload(lambda: self.box.send_keys(Keys.ENTER))

    def item(self, text):
        for li in self.driver.find_elements(By.CSS_SELECTOR, "li.note"):
            if li.find_element(By.CLASS_NAME, "note-text").text == text:
                return li
        raise AssertionError(f"note not found on the page: {text!r}")

    def delete(self, text):
        self._after_reload(self.item(text).find_element(By.CLASS_NAME, "delete").click)


@pytest.fixture(scope="session")
def driver():
    d = make_driver()
    yield d
    d.quit()


@pytest.fixture
def page(driver):
    return NotesPage(driver).open()


@pytest.fixture
def new_driver():
    """A second, completely separate browser."""
    d = make_driver()
    yield d
    d.quit()


@pytest.fixture
def note(driver):
    """Unique note text. Every note containing it is deleted after the test."""
    tag = "test-" + uuid.uuid4().hex[:10]
    yield tag
    page = NotesPage(driver).open()
    while True:
        mine = [t for t in page.texts if tag in t]
        if not mine:
            break
        page.delete(mine[0])


def pytest_terminal_summary(terminalreporter):
    """Write a short plain-text summary that Jenkins puts in the email."""
    if not os.path.isdir("/results"):
        return
    rows = {}
    for status in ("passed", "failed", "error", "skipped"):
        for report in terminalreporter.stats.get(status, []):
            name = report.nodeid.split("::")[-1]
            if rows.get(name) not in ("FAILED", "ERROR"):
                rows[name] = status.upper()
    total, passed = len(rows), sum(s == "PASSED" for s in rows.values())
    lines = [f"Tests run: {total}   Passed: {passed}   Not passed: {total - passed}", ""]
    lines += [f"{status:<8} {name}" for name, status in sorted(rows.items())]
    with open("/results/summary.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
