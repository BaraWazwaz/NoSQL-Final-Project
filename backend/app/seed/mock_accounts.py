"""Staff accounts that exist only with the mock repositories, so everything can be tried without a first admin.
A real database gets its first admin created by hand."""
from __future__ import annotations

from ..models.entities import Account, Admin, Analyst, Desk
from ..repositories.abstract import Repositories
from .data import L


def add_default_accounts(repos: Repositories) -> None:
    staff: list[Account] = [Admin(id="acc-admin", name=L("نور خليل", "Nour Khalil"), email="admin@heritage.example"),
                            Desk(id="acc-desk", name=L("رامي عودة", "Rami Odeh"), email="desk@heritage.example"),
                            Analyst(id="acc-analyst", name=L("سلمى داود", "Salma Daoud"), email="analyst@heritage.example")]
    for account in staff:
        repos.accounts.save(account)
