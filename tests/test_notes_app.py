"""Selenium test cases for the Notes App (headless Chrome)."""
import json
import re

from conftest import NotesPage
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait


# ---------- Page content ----------

def test_01_page_title(page):
    assert page.driver.title == "Notes App"


def test_02_main_heading(page):
    assert page.driver.find_element(By.TAG_NAME, "h1").text == "Notes App"


def test_03_student_details_shown(page):
    body = page.driver.find_element(By.TAG_NAME, "body").text
    assert "Sakina Abbas" in body
    assert "FA23-BDS-055" in body


def test_04_environment_label_shown(page):
    body = page.driver.find_element(By.TAG_NAME, "body").text
    assert re.search(r"Environment: \S+", body)


def test_05_note_box_has_placeholder(page):
    assert page.box.is_displayed()
    assert page.box.get_attribute("placeholder") == "Write a note"


def test_06_add_button_ready(page):
    assert page.add_button.is_displayed() and page.add_button.is_enabled()
    assert page.add_button.text == "Add"


# ---------- Adding notes ----------

def test_07_add_note_appears_in_list(page, note):
    page.add(note)
    assert note in page.texts


def test_08_add_note_with_enter_key(page, note):
    page.box.send_keys(note, Keys.ENTER)
    WebDriverWait(page.driver, 15).until(lambda d: note in d.page_source)
    assert note in page.texts


def test_09_counter_goes_up_by_one(page, note):
    before = page.count
    page.add(note)
    assert page.count == before + 1


def test_10_newest_note_is_first(page, note):
    page.add(note + " first")
    page.add(note + " second")
    assert page.texts[:2] == [note + " second", note + " first"]


def test_11_note_shows_date_and_time(page, note):
    page.add(note)
    stamp = page.item(note).find_element(By.TAG_NAME, "small").text
    assert re.fullmatch(r"\(\d{4}-\d{2}-\d{2} \d{2}:\d{2}\)", stamp)


def test_12_box_is_empty_after_adding(page, note):
    page.add(note)
    assert page.box.get_attribute("value") == ""


def test_13_same_note_twice_is_saved_twice(page, note):
    page.add(note)
    page.add(note)
    assert page.texts.count(note) == 2


# ---------- Bad or unusual input ----------

def test_14_empty_note_is_blocked(page):
    before = page.count
    page.add_button.click()
    assert page.driver.execute_script("return arguments[0].validity.valueMissing", page.box)
    assert page.open().count == before


def test_15_spaces_only_is_not_saved(page):
    before = page.count
    page.add("     ")
    assert page.count == before


def test_16_extra_spaces_are_trimmed(page, note):
    page.add(f"   {note}   ")
    raw = page.item(note).find_element(By.CLASS_NAME, "note-text").get_attribute("textContent")
    assert raw == note


def test_17_html_is_shown_as_text_not_run(page, note):
    text = f"<script>window.hacked=1</script>{note}"
    page.add(text)
    assert text in page.texts
    assert page.driver.execute_script("return window.hacked === undefined")


def test_18_sql_injection_is_harmless(page, note):
    text = f"{note}'); DROP TABLE notes; --"
    page.add(text)
    assert text in page.open().texts


def test_19_urdu_text_is_saved(page, note):
    text = f"{note} یہ ایک نوٹ ہے"
    page.add(text)
    assert text in page.texts


def test_20_long_note_is_saved(page, note):
    text = note + "x" * 500
    page.add(text)
    assert text in page.texts


# ---------- Database ----------

def test_21_note_is_still_there_after_refresh(page, note):
    page.add(note)
    page.driver.refresh()
    assert note in page.texts


def test_22_note_is_visible_in_another_browser(page, note, new_driver):
    page.add(note)
    assert note in NotesPage(new_driver).open().texts


def test_23_health_page_matches_database(page, note):
    page.add(note)
    count = page.count
    page.open("/health")
    health = json.loads(page.driver.find_element(By.TAG_NAME, "pre").text)
    assert health == {"status": "ok", "database": "connected", "notes": count}


# ---------- Deleting notes ----------

def test_24_delete_removes_only_that_note(page, note):
    page.add(note + " keep")
    page.add(note + " remove")
    before = page.count
    page.delete(note + " remove")
    assert note + " remove" not in page.texts
    assert note + " keep" in page.texts
    assert page.count == before - 1


def test_25_unknown_page_gives_not_found(page):
    page.open("/no-such-page")
    assert "Not Found" in page.driver.find_element(By.TAG_NAME, "h1").text
