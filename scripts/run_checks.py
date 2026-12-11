"""Run the CRUD acceptance checks in a real browser and write a report with screenshots.

    pip install -e ".[dev,e2e]"
    python -m playwright install chromium
    python scripts/run_checks.py

It starts the app on a throwaway database filled by `seed-demo`, so your own data is never touched.
Results go to checks-output/report.md, with a screenshot for each step. Exits 1 if any check fails.
"""

import sys
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import Page, sync_playwright
from werkzeug.serving import make_server

from album_tracker import create_app

PORT = 5055
BASE = f"http://127.0.0.1:{PORT}"
OUT = Path(__file__).resolve().parent.parent / "checks-output"
PASSWORD = "listen2music!"
LIST_NAME = "My favorite Albums"
PICKS = ["Glass Harbor", "Paper Satellites", "Concrete Garden"]


@dataclass
class Result:
    name: str
    passed: bool = True
    notes: list[str] = field(default_factory=list)
    shots: list[str] = field(default_factory=list)

    def expect(self, condition: bool, what: str) -> None:
        self.notes.append(f"{'✔' if condition else '✘'} {what}")
        self.passed &= bool(condition)


results: list[Result] = []


def run(name):
    """Decorator: run a check, recording a crash as a failure instead of stopping the rest."""
    def wrap(check):
        def go(*args):
            result = Result(name)
            results.append(result)
            try:
                check(result, *args)
            except Exception as problem:  # a missing element or a timeout fails this check only
                result.expect(False, f"crashed: {type(problem).__name__}: {str(problem).splitlines()[0]}")
            print(f"{'PASS' if result.passed else 'FAIL'}  {name}")
        return go
    return wrap


def shot(result: Result, page: Page, filename: str, element=None) -> None:
    path = OUT / filename
    (element or page).screenshot(path=path, **({} if element else {"full_page": True}))
    result.shots.append(filename)


# ---------- page helpers ----------

def sign_up(page: Page, email: str) -> None:
    page.goto(f"{BASE}/signup")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.click("form button[type=submit]")
    page.wait_for_url(f"{BASE}/releases")


def open_project(page: Page, title: str) -> None:
    page.goto(f"{BASE}/releases")
    page.get_by_role("link", name=title, exact=True).click()
    page.wait_for_selector("#project-title")


def save_to_new_list(page: Page, name: str) -> None:
    page.fill("#new_list", name)  # typing a name picks "New list" when there are lists already
    page.locator(".save-panel button[type=submit]").click()
    page.wait_for_load_state()


def save_to_existing(page: Page, name: str) -> None:
    page.locator("label.choice", has_text=name).locator("input").check()
    page.locator(".save-panel button[type=submit]").click()
    page.wait_for_load_state()


def lists_on_page(page: Page) -> dict[str, list[str]]:
    """{list name: [project titles]} as shown on My lists."""
    shown = {}
    for section in page.locator(".saved-list").all():
        name = section.locator(".saved-list-title").inner_text()
        shown[name] = section.locator(".saved-entry .release-title").all_inner_texts()
    return shown


def alert_text(page: Page) -> str:
    alert = page.locator(".alert")
    return alert.first.inner_text() if alert.count() else ""


# ---------- the checks ----------

@run("1 Create: a list with three projects shows on My lists")
def check_create(r: Result, page: Page):
    page.goto(f"{BASE}/lists")
    r.expect("You don't have any lists yet." in page.content(), "starts with no saved lists")

    open_project(page, PICKS[0])
    save_to_new_list(page, LIST_NAME)
    for title in PICKS[1:]:
        open_project(page, title)
        save_to_existing(page, LIST_NAME)

    page.goto(f"{BASE}/lists")
    shown = lists_on_page(page)
    r.notes.append(f"shown: {shown}")
    r.expect(list(shown) == [LIST_NAME], f"exactly one list, named “{LIST_NAME}”")
    r.expect(sorted(shown.get(LIST_NAME, [])) == sorted(PICKS), f"it holds exactly {PICKS}")
    shot(r, page, "1-lists.png")

    page.reload()
    again = lists_on_page(page)
    r.notes.append(f"after reload: {again}")
    r.expect(again == shown, "the same after reloading")
    shot(r, page, "1-lists-reloaded.png")


@run("1 Create (negative): a list with no name is rejected")
def check_create_blank(r: Result, page: Page):
    open_project(page, "Neon Prayer")
    page.check("#list-new")
    page.locator(".save-panel button[type=submit]").click()
    page.wait_for_load_state()
    message = alert_text(page)
    r.notes.append(f"message: “{message}”")
    r.expect(message == "Name your new list.", "a clear message says what to fix")
    shot(r, page, "1-neg-blank.png")
    page.goto(f"{BASE}/lists")
    r.expect(list(lists_on_page(page)) == [LIST_NAME], "no new list was created")


@run("2 Read: opening Glass Harbor shows its details")
def check_read(r: Result, page: Page):
    page.goto(f"{BASE}/releases")
    page.get_by_role("link", name="Glass Harbor", exact=True).click()
    page.wait_for_selector("#project-title")
    title = page.inner_text("#project-title")
    artist = page.inner_text(".project-artist")
    facts = dict(zip(page.locator(".project-facts dt").all_inner_texts(),
                     page.locator(".project-facts dd").all_inner_texts()))
    about = page.inner_text(".about-text")
    r.notes.append(f"opened: a project page at {page.url.removeprefix(BASE)}")
    r.notes.append(f"fields: title “{title}”, artist “{artist}”, date “{page.inner_text('.project-date')}”, "
                   f"{facts}, about “{about}”")
    r.notes.append("tracks: not shown, by design (docs/design/gaps.md: no story asks for tracks)")
    r.expect(title == "Glass Harbor", "the title is Glass Harbor")
    r.expect(artist == "The Low Tides", "the artist is shown")
    r.expect(bool(about) and "description" not in about, "the artist's description is shown")
    shot(r, page, "2-detail.png")
    page.get_by_role("link", name="This week's releases").click()
    page.wait_for_url(f"{BASE}/releases")
    r.expect(page.url == f"{BASE}/releases", "the back link returns to this week's releases")


@run("2 Read (negative): a project with missing data still opens")
def check_read_missing(r: Result, page: Page):
    open_project(page, "Concrete Garden")
    r.expect(page.locator(".project-cover.release-cover--blank").is_visible(), "no cover: the placeholder is shown")
    missing = page.inner_text(".about-text")
    r.notes.append(f"about: “{missing}”")
    r.expect(missing == "We don't have a description of Block Theory yet.", "no description: a fallback is shown")
    shot(r, page, "2-neg-detail.png")

    page.get_by_role("link", name="More about Block Theory").click()
    page.wait_for_selector("#artist-name")
    content = page.content()
    r.expect("We don't have a description of Block Theory yet." in content, "the artist page shows the same fallback")
    r.expect("This is their debut release." in content, "no earlier releases: the debut message is shown")
    shot(r, page, "2-neg-artist.png")


@run("3 Name: a new list's name is shown exactly as typed")
def check_name(r: Result, page: Page):
    open_project(page, "Glass Harbor")
    r.expect(page.input_value("#new_list") == "", "the name box starts empty")
    page.locator("#new_list").press_sequentially(LIST_NAME)
    typed = page.input_value("#new_list")
    shot(r, page, "3-typed.png", page.locator(".save-panel"))
    page.locator(".save-panel button[type=submit]").click()
    page.wait_for_load_state()

    page.goto(f"{BASE}/lists")
    shown = page.locator(".saved-list-title").first.inner_text()
    r.notes.append(f"typed: “{typed}”, shown: “{shown}”")
    r.expect(shown == typed == LIST_NAME, "same spelling, capitals and spacing")
    shot(r, page, "3-shown.png")


@run("3 Name (negative): blank and too-long names are refused")
def check_name_bad(r: Result, page: Page):
    open_project(page, "Paper Satellites")
    save_to_new_list(page, "     ")
    message = alert_text(page)
    r.notes.append(f"spaces only: “{message}”")
    r.expect(message == "Name your new list.", "spaces only: a clear message")
    shot(r, page, "3-neg-spaces.png")

    page.fill("#new_list", "")
    page.locator("#new_list").press_sequentially("x" * 61)
    kept = len(page.input_value("#new_list"))
    r.notes.append(f"typing 61 characters keeps {kept}, hint: “{page.inner_text('#new-list-hint')}”")
    r.expect(kept == 60 and page.is_visible("#new-list-hint"), "the box stops at 60 and says so")

    page.eval_on_selector("#new_list", "input => input.removeAttribute('maxlength')")
    save_to_new_list(page, "x" * 61)
    message = alert_text(page)
    r.notes.append(f"61 characters sent anyway: “{message}”")
    r.expect(message == "Keep list names to 60 characters or fewer.", "61 characters: a clear message")
    shot(r, page, "3-neg-long.png")

    page.goto(f"{BASE}/lists")
    page.locator(".rename summary").first.click()
    page.locator(".rename[open] input[name=name]").fill("   ")
    page.get_by_role("button", name="Save name").click()
    page.wait_for_load_state()
    r.expect(alert_text(page) == "Give the list a name.", "renaming to spaces: a clear message")
    page.eval_on_selector(".rename[open] input[name=name]", "input => input.removeAttribute('maxlength')")
    page.locator(".rename[open] input[name=name]").fill("y" * 61)
    page.get_by_role("button", name="Save name").click()
    page.wait_for_load_state()
    r.expect(alert_text(page) == "Keep list names to 60 characters or fewer.", "renaming to 61 characters: a clear message")
    page.goto(f"{BASE}/lists")
    r.expect(list(lists_on_page(page)) == [LIST_NAME], "nothing was created or renamed")


@run("U Update: renaming a list sticks after a reload")
def check_rename(r: Result, page: Page):
    page.goto(f"{BASE}/lists")
    before = list(lists_on_page(page))
    r.notes.append(f"lists before: {before}")
    page.locator(".rename summary").first.click()
    page.locator(".rename[open] input[name=name]").fill("Late-night jazz")
    shot(r, page, "U-typed.png")
    page.get_by_role("button", name="Save name").click()
    page.wait_for_load_state()
    saved = list(lists_on_page(page))
    r.notes.append(f"lists after saving: {saved}, message: “{page.inner_text('.lists-notice')}”")
    shot(r, page, "U-saved.png")
    page.reload()
    shown = list(lists_on_page(page))
    r.notes.append(f"lists after reload: {shown}")
    r.expect(before == [LIST_NAME], f"it started as “{LIST_NAME}”")
    r.expect(saved == shown == ["Late-night jazz"], "the new name is shown, and still after reloading")
    shot(r, page, "U-renamed.png")


@run("4 Delete: removing Paper Satellites keeps the rest")
def check_remove(r: Result, page: Page):
    page.goto(f"{BASE}/lists")
    before = lists_on_page(page)
    r.notes.append(f"before removing: {before}")
    remove = page.get_by_role("button", name=f"Remove Paper Satellites from {LIST_NAME}")
    row = page.locator(".saved-entry", has_text="Paper Satellites")
    remove.hover()
    row.evaluate("li => li.style.outline = '3px solid #ff6fa8'")  # marks the row for the screenshot only
    shot(r, page, "4-before-remove.png")
    row.evaluate("li => li.style.outline = ''")
    remove.click()
    page.wait_for_load_state()
    after = lists_on_page(page)
    r.notes.append(f"after removing: {after}")
    shot(r, page, "4-removed.png")
    page.reload()
    reloaded = lists_on_page(page)
    r.notes.append(f"after reload: {reloaded}")
    shot(r, page, "4-reloaded.png")
    expected = {LIST_NAME: ["Glass Harbor", "Concrete Garden"]}
    r.expect({k: sorted(v) for k, v in after.items()} == {k: sorted(v) for k, v in expected.items()},
             "Glass Harbor and Concrete Garden are left, and the list still exists")
    r.expect(reloaded == after, "the removal is still there after reloading")
    page.goto(f"{BASE}/releases")
    r.expect(page.get_by_role("link", name="Paper Satellites", exact=True).is_visible(),
             "Paper Satellites is still on this week's releases")


@run("4 Delete (negative): emptying a list shows an empty state, then it can be deleted")
def check_empty(r: Result, page: Page):
    page.goto(f"{BASE}/lists")
    for title in ("Glass Harbor", "Concrete Garden"):
        page.get_by_role("button", name=f"Remove {title} from {LIST_NAME}").click()
        page.wait_for_load_state()
    content = page.content()
    r.expect("This list is empty now." in content, "a clear empty-state message")
    r.expect(page.get_by_role("button", name="Delete this list").is_visible(), "an offer to delete the list")
    shot(r, page, "4-neg-empty.png")

    page.once("dialog", lambda dialog: (r.notes.append(f"asked: “{dialog.message}”"), dialog.accept()))
    page.get_by_role("button", name="Delete this list").click()
    page.wait_for_load_state()
    r.expect("You don't have any lists yet." in page.content(), "after confirming, the list is gone")
    shot(r, page, "4-neg-deleted.png")


# ---------- running ----------

def write_report() -> None:
    lines = ["# CRUD checks", "", "| Check | Result |", "|---|---|"]
    lines += [f"| {r.name} | {'PASS' if r.passed else '**FAIL**'} |" for r in results]
    for r in results:
        lines += ["", f"## {r.name}: {'PASS' if r.passed else 'FAIL'}", ""]
        lines += [f"- {note}" for note in r.notes]
        lines += [""] + [f"![{shot}]({shot})" for shot in r.shots]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    with tempfile.TemporaryDirectory() as folder:
        app = create_app({"DATABASE": str(Path(folder) / "checks.sqlite"), "SECRET_KEY": "checks"})
        app.test_cli_runner().invoke(args=["seed-demo"])
        server = make_server("127.0.0.1", PORT, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                viewport = {"width": 1280, "height": 900}
                # One listener for create, read and delete; a second, with no lists yet, for naming and renaming.
                first = browser.new_context(viewport=viewport).new_page()
                second = browser.new_context(viewport=viewport).new_page()
                sign_up(first, "checks@example.com")
                sign_up(second, "naming@example.com")

                check_create(first)
                check_create_blank(first)
                check_read(first)
                check_read_missing(first)
                check_name(second)
                check_name_bad(second)
                check_rename(second)
                check_remove(first)
                check_empty(first)
                browser.close()
        finally:
            server.shutdown()
    write_report()
    print(f"\nReport: {OUT / 'report.md'}")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
