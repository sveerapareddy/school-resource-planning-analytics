"""Run against the local Streamlit server. Save responsive screenshots for the README."""

from pathlib import Path
import json
import re
from playwright.sync_api import expect, sync_playwright

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
ROOT = "http://127.0.0.1:8501/"
expect.set_options(timeout=25000)


def click(page, text):
    page.get_by_text(text, exact=True).first.click()


def snapshot(page, name):
    page.locator('[data-testid="stMain"]').evaluate("el => el.scrollTop = 0")
    page.evaluate("document.fonts.ready")
    page.wait_for_function("""() => [...document.querySelectorAll('main img')].every(
        el => el.complete && el.naturalWidth > 0)""")
    page.mouse.move(1, 1)
    page.screenshot(path=OUT / f"{name}.png", animations="disabled")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    assert page.evaluate("""() => {
        const region = document.querySelector('[data-testid="stMain"]');
        return region && region.scrollWidth <= region.clientWidth + 2;
    }"""), "Horizontal overflow"


def download(page, caption):
    with page.expect_download(timeout=15000) as result:
        click(page, caption)
    return result.value.path().read_text(encoding="utf-8-sig")


def visible(page, text):
    expect(page.get_by_text(text, exact=False).first).to_be_visible()


def charts(page):
    expect(page.locator(".js-plotly-plot .main-svg").first).to_be_visible()


def select(page, index, name):
    page.locator('[data-testid="stSelectbox"]').nth(index).locator('[data-baseweb="select"]').click()
    page.get_by_role("option", name=name).first.click()


def preview(page):
    expect(page.locator("#miss")).to_have_text("20")
    page.locator("#money").press("End")
    expect(page.locator("#miss")).to_have_text("0")
    page.locator("#reset").click()
    expect(page.locator("#cost")).to_have_text("₹50.80 L")


def check(page, mobile):
    visible(page,"Enrollment over time")
    charts(page)
    snapshot(page, "mobile" if mobile else "overview")
    if mobile:
        return
    click(page, "Forecast")
    visible(page, "Can the model generalize?")
    charts(page)
    snapshot(page, "forecast")
    assert "Last value" in download(page, "Download validation metrics")
    click(page, "Budget")
    visible(page, "Compare the three scenarios")
    charts(page)
    snapshot(page, "budget")
    click(page, "High growth")
    visible(page, "High growth · The model can cover")
    assert "Andhra Pradesh" in download(page, "Download planning brief")
    click(page, "Methods")
    visible(page, "What the numbers represent")
    for region, total in [("Andhra Pradesh", 3643083), ("India", 121589911)]:
        if region == "India":
            select(page, 0, region)
        label = f"Download regional analysis · {region}"
        visible(page, label)
        report = json.loads(download(page, label))
        assert report["region"] == region and len(report["history"]) == 10
        assert report["history"][-1]["enrollment"] == total


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for size, mobile in [((1400,1140),False), ((390,844),True)]:
                page = browser.new_page(viewport=dict(width=size[0],height=size[1]), reduced_motion="reduce")
                page.set_default_timeout(22000)
                try:
                    page.goto((Path(__file__).parent / "docs" / "index.html").resolve().as_uri())
                    preview(page)
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
                    page.goto(ROOT)
                    check(page, mobile)
                except Exception:
                    page.screenshot(path=OUT/"diagnostic.png")
                    print(page.locator("body").inner_text()[:2500])
                    raise
                finally:
                    page.close()
        finally:
            browser.close()
