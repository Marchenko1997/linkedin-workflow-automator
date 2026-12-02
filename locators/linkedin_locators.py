"""LinkedIn DOM selectors.

We prefer language-independent hooks: LinkedIn's own CSS classes
(`artdeco-modal__dismiss`), ARIA attributes (`role`), and structural
anchors (`[data-urn]`, `[role='dialog']`). Localized aria-label substrings
appear only where no stable hook is available.

LIKE_BUTTON_SELECTOR   — unreacted only, for harvest loop.
LIKE_BUTTON_IN_MAIN    — any like button, for page-ready check in _goto_variant.
"""

# Harvest selector: only buttons currently in the unreacted state.
# After a click the aria-label changes away from this text, so the button
# disappears from the next query automatically — no separate is-reacted check.
LIKE_BUTTON_SELECTOR = (
    "xpath=//main//button[contains(@aria-label,'нет реакции') "
    "or contains(@aria-label,'No reaction') "
    "or contains(@aria-label,'no reaction') "
    "or contains(@aria-label,'React Like')]"
)

# Readiness selector: any like button (reacted or not), used by _goto_variant
# to confirm the search-results page has rendered before harvesting begins.
LIKE_BUTTON_IN_MAIN = (
    "xpath=//main//button[contains(@aria-label,'Состояние кнопки реакции') "
    "or contains(@aria-label,'Reaction button state') "
    "or contains(@aria-label,'React Like')]"
)

FOLLOW_BUTTON_SELECTOR = (
    "button.follow, "
    "button[aria-label*='Follow'], "
    "button[aria-label*='Отслеживать']"
)

OPEN_DIALOG_SELECTOR = "[role='dialog']"

OVERLAY_CLOSE_BUTTON_SELECTOR = (
    "button.artdeco-modal__dismiss, "
    "button.artdeco-toast-item__dismiss, "
    "button[aria-label='Close'], "
    "button[aria-label='Dismiss'], "
    "button[aria-label='Закрыть']"
)

PEOPLE_PROFILE_SELECTOR = "main a[href*='/in/']"

CONNECT_INVITE_SELECTOR = (
    "xpath=//main//button[contains(@aria-label,' to connect')"
    " or contains(@aria-label,'Invite')"
    " or contains(@aria-label,'\u041f\u0440\u0438\u0433\u043b\u0430\u0441\u0438\u0442\u044c')"  # Пригласить
    " or contains(@aria-label,'\u0432 \u0441\u0432\u043e\u044e \u0441\u0435\u0442\u044c')"  # в свою сеть
    " or contains(@aria-label,'\u0423\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u043a\u043e\u043d\u0442\u0430\u043a\u0442')]"  # Установить контакт
)

CONNECT_INVITE_FOR_PROFILE_SELECTOR = (
    "xpath=//main//button[@aria-label='{profile_key}']"
)

DIALOG_SELECTOR = "div[role='dialog']"

SEND_BUTTON_SELECTOR = (
    "button[aria-label*='Send'], "
    "button[aria-label*='Отправить']"
)
