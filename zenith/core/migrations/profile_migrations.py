"""Profile (parent-engine) migrations.

Each parent business engine can create its own tables and seed structural data.
The runner only applies migrations for the groups the installed profile
requests (``profile.database_migrations``), so a grocery store never gets the
education tables and a school never gets restaurant tables.

Groups that need no extra schema (``retail``, ``repair``) simply have no
migrations here; the setup service still records their modules and version.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from zenith.core.database.base import Base
from zenith.core.migrations.engine import Migration


def _create_food_schema(session: Session) -> None:
    from zenith.modules.restaurant.models import FOOD_TABLES

    Base.metadata.create_all(bind=session.get_bind(), tables=FOOD_TABLES, checkfirst=True)


def _create_education_schema(session: Session) -> None:
    from zenith.modules.education.models import EDUCATION_TABLES

    Base.metadata.create_all(
        bind=session.get_bind(), tables=EDUCATION_TABLES, checkfirst=True
    )


# group_name -> ordered migrations for that group.
PROFILE_MIGRATIONS: dict[str, list[Migration]] = {
    "retail": [],
    "repair": [],
    "food": [
        Migration("food", "001", "create restaurant tables", _create_food_schema),
    ],
    "education": [
        Migration("education", "001", "create education tables", _create_education_schema),
    ],
    # Feature groups referenced by specific profiles; no extra schema needed
    # because IMEI/serial live on stock_transactions and item_attributes.
    "mobile_shop": [],
    "repair_mobile": [],
    "education_school": [],
}


def migrations_for_groups(groups: list[str]) -> list[Migration]:
    """Collect migrations for the given profile migration groups (order kept)."""
    collected: list[Migration] = []
    for group in groups:
        if group == "core":
            continue  # core is applied separately and always.
        collected.extend(PROFILE_MIGRATIONS.get(group, []))
    return collected
