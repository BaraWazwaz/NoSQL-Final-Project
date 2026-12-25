"""Staff accounts that exist only with the mock repositories, so everything can be tried without a first admin.
A real database gets its first admin created by hand."""
from __future__ import annotations

from ..models.entities import Account
from ..models.enums import Role
from ..repositories.abstract import Repositories
from .data import L

STAFF = [("acc-admin", Role.ADMIN, L("نور خليل", "Nour Khalil"), "admin@heritage.example"),
         ("acc-desk", Role.DESK, L("رامي عودة", "Rami Odeh"), "desk@heritage.example"),
         ("acc-analytic", Role.ANALYTIC, L("سلمى داود", "Salma Daoud"), "analytic@heritage.example")]


def add_default_accounts(repos: Repositories) -> None:
    for id_, role, name, email in STAFF:
        repos.accounts.save(Account(id=id_, role=role, name=name, email=email, languages=["ar", "en"]))
