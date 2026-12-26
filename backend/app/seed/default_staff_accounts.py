"""Staff accounts that exist only with the mock repositories, so everything can be tried without a first admin.
A real database gets its first admin created by hand."""
from __future__ import annotations

from ..models.entities import Account, Admin, Analyst, Desk
from ..repositories.abstract import Repositories
from .sample_data import localized


def add_default_accounts(repositories: Repositories) -> None:
    staff: list[Account] = [Admin(id="acc-admin", name=localized("نور خليل", "Nour Khalil"), email="admin@heritage.example"),
                            Desk(id="acc-desk", name=localized("رامي عودة", "Rami Odeh"), email="desk@heritage.example"),
                            Analyst(id="acc-analyst", name=localized("سلمى داود", "Salma Daoud"), email="analyst@heritage.example")]
    for account in staff:
        repositories.accounts.insert_or_replace(account)
