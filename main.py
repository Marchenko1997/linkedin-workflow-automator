from core import LinkedInBot


def main():
    bot = LinkedInBot()

    print("=" * 50)
    print("LinkedIn Bot")
    print("=" * 50)
    print(
        f"Liked: {len(bot.liked)} | Followed: {len(bot.followed)} | Connected: {len(bot.connected)}"
    )

    bot.start()

    interrupted = False
    try:
        bot.login()
        bot.like()
        bot.follow()
        bot.connect()
    except KeyboardInterrupt:
        print("\n[STOP] Interrupted by user.")
        interrupted = True
    finally:
        try:
            bot.stop()
        except Exception as e:
            print(f"[STOP] cleanup error: {e}")

    if not interrupted:
        print("\n" + "=" * 50)
        print("\u2705 ALL DONE")
        print("=" * 50)


if __name__ == "__main__":
    main()
