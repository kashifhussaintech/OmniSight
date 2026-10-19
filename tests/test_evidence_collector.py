from playwright.sync_api import sync_playwright
from src.evidence_collector import collect_evidence


def test_collect_page_evidence():
    html = """
    <html>
        <head>
            <title>OmniSight Test Page</title>
        </head>
        <body>
            <button aria-label="Submit Order">Submit</button>
            <button style="display:none">Hidden Button</button>
        </body>
    </html>
    """

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        try:
            page = browser.new_page(
                viewport={"width": 1280, "height": 720}
            )

            page.set_content(html)

            evidence = collect_evidence(page)

            assert evidence["title"] == "OmniSight Test Page"
            assert evidence["viewport"]["width"] == 1280
            assert evidence["viewport"]["height"] == 720

            assert len(evidence["buttons"]) == 1
            assert evidence["buttons"][0]["text"] == "Submit"
            assert evidence["buttons"][0]["label"] == "Submit Order"

        finally:
            browser.close()