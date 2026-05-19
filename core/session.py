import time

from config import FIRST_RUN_WAIT
from config import PROFILE_DIR


class SessionMixin:
    def login(self):
        if self._is_first_run():
            print("\n" + "=" * 50)
            print("\u041f\u0415\u0420\u0412\u042b\u0419 \u0417\u0410\u041f\u0423\u0421\u041a \u2014 \u0432\u043e\u0439\u0434\u0438 \u0432 LinkedIn \u0432\u0440\u0443\u0447\u043d\u0443\u044e!")
            print(
                f"\u0415\u0441\u0442\u044c {FIRST_RUN_WAIT} \u0441\u0435\u043a\u0443\u043d\u0434 \u043d\u0430 \u0430\u0432\u0442\u043e\u0440\u0438\u0437\u0430\u0446\u0438\u044e..."
            )
            print("=" * 50)
            self.page.goto("https://www.linkedin.com/login")
            time.sleep(FIRST_RUN_WAIT)
            print("\u2705 \u0421\u0435\u0441\u0441\u0438\u044f \u0441\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u0430.")
        else:
            print(
                "\n\u2705 \u041f\u0440\u043e\u0444\u0438\u043b\u044c \u043d\u0430\u0439\u0434\u0435\u043d \u2014 \u0432\u0445\u043e\u0434\u0438\u043c \u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\u0438"
            )
            self.page.goto(
                "https://www.linkedin.com/feed/", wait_until="domcontentloaded"
            )
            time.sleep(3)

            if "login" in self.page.url or "authwall" in self.page.url:
                print(
                    "\u274c \u0421\u0435\u0441\u0441\u0438\u044f \u0438\u0441\u0442\u0435\u043a\u043b\u0430! \u0423\u0434\u0430\u043b\u0438 \u043f\u0430\u043f\u043a\u0443 profiles/ \u0438 \u0437\u0430\u043f\u0443\u0441\u0442\u0438 \u0441\u043d\u043e\u0432\u0430."
                )
                self.stop()
                raise SystemExit(1)

    def _is_first_run(self) -> bool:
        return not (PROFILE_DIR / "Default" / "Preferences").exists()
