def collect_evidence(page):
    viewport = page.viewport_size or {}

    buttons = []

    for button in page.get_by_role("button").all():
        if button.is_visible():
            buttons.append({
                "text": button.inner_text(),
                "label": button.get_attribute("aria-label")
            })

    evidence = {
        "url": page.url,
        "title": page.title(),
        "viewport": {
            "width": viewport.get("width"),
            "height": viewport.get("height")
        },
        "buttons": buttons
    }

    return evidence