def detect_changes(before, after):
    changes = {}

    if before.get("title") != after.get("title"):
        changes["title"] = {
            "before": before.get("title"),
            "after": after.get("title")
        }

    if before.get("viewport") != after.get("viewport"):
        changes["viewport"] = {
            "before": before.get("viewport"),
            "after": after.get("viewport")
        }

    before_buttons = {
        (button.get("text"), button.get("label"))
        for button in before.get("buttons", [])
    }

    after_buttons = {
        (button.get("text"), button.get("label"))
        for button in after.get("buttons", [])
    }

    removed = before_buttons - after_buttons
    added = after_buttons - before_buttons

    if removed:
        changes["removed_buttons"] = [
            {"text": text, "label": label}
            for text, label in sorted(removed, key=str)
        ]

    if added:
        changes["added_buttons"] = [
            {"text": text, "label": label}
            for text, label in sorted(added, key=str)
        ]

    return changes