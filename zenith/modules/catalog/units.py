"""Unit-of-measure conversion (building materials, wholesale, grocery).

Units may reference a base unit with a conversion factor (e.g. carton = 12
piece). Conversions are computed in :class:`~decimal.Decimal` so quantities stay
exact.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from zenith.core.database.base import money
from zenith.core.errors import ValidationError
from zenith.core.models.catalog import Unit


class UnitConversionService:
    def to_base(self, session: Session, unit_id: int, quantity: Decimal | int | str) -> Decimal:
        unit = session.get(Unit, unit_id)
        if unit is None:
            raise ValidationError(f"Unit {unit_id} not found.")
        factor = money(unit.factor) if unit.base_unit_id else money(1)
        return money(money(quantity) * factor)

    def convert(
        self, session: Session, quantity: Decimal | int | str,
        from_unit_id: int, to_unit_id: int,
    ) -> Decimal:
        """Convert ``quantity`` from one unit to another via their base unit."""
        from_unit = session.get(Unit, from_unit_id)
        to_unit = session.get(Unit, to_unit_id)
        if from_unit is None or to_unit is None:
            raise ValidationError("Unknown unit in conversion.")

        from_base = from_unit.base_unit_id or from_unit.id
        to_base = to_unit.base_unit_id or to_unit.id
        if from_base != to_base:
            raise ValidationError("Units do not share a common base unit.")

        in_base = self.to_base(session, from_unit_id, quantity)
        to_factor = money(to_unit.factor) if to_unit.base_unit_id else money(1)
        if to_factor == 0:
            raise ValidationError("Invalid conversion factor.")
        return money(in_base / to_factor)
