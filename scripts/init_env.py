from getpass import getpass
from pathlib import Path
from secrets import token_hex

from pwdlib import PasswordHash


def main() -> None:
    path = Path(".env")
    if path.exists():
        raise SystemExit("Файл .env уже существует. Настройки сохранены без изменений.")

    password = getpass("Придумай пароль администратора: ")
    if not password or password != getpass("Повтори пароль: "):
        raise SystemExit("Пароли пустые или не совпадают.")

    hashed = PasswordHash.recommended().hash(password)
    path.touch(mode=0o600, exist_ok=False)
    path.write_text(
        f"JWT_SECRET={token_hex(32)}\n"
        "JWT_EXPIRE_MINUTES=30\n"
        "ADMIN_USER=admin\n"
        f"ADMIN_PASSWORD_HASH='{hashed}'\n"
        "DATABASE_URL=sqlite+aiosqlite:///reviews.db\n"
        f"POSTGRES_PASSWORD={token_hex(24)}\n",
        encoding="utf-8",
    )
    print("Готово. Логин для Swagger — admin.")


if __name__ == "__main__":
    main()
