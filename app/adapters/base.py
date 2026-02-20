from abc import ABC, abstractmethod

from app.schemas.settlement import SettlementItemSchema


class BasePSPAdapter(ABC):
    """Base class for all PSP adapters."""

    @abstractmethod
    def parse_json_row(self, row: dict) -> SettlementItemSchema:
        """Parse a single row from JSON report into a normalized SettlementItemSchema."""
        ...

    @abstractmethod
    def parse_csv_row(self, row: dict) -> SettlementItemSchema:
        """Parse a single row from CSV report (as dict from DictReader) into a normalized SettlementItemSchema."""
        ...
