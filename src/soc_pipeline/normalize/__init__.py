"""Event normalization for SOC pipeline."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from soc_pipeline.schemas import NormalizedEvent
from soc_pipeline.utils import get_logger, safe_get

logger = get_logger(__name__)


class EventNormalizer(ABC):
    """Base class for event normalizers."""

    @abstractmethod
    def normalize(self, raw_event: dict[str, Any]) -> NormalizedEvent:
        """Normalize a raw event to NormalizedEvent schema.

        Args:
            raw_event: Raw event dictionary

        Returns:
            Normalized event

        Raises:
            ValueError: If required fields are missing
        """
        pass

    @property
    @abstractmethod
    def source(self) -> str:
        """Return the data source identifier."""
        pass


class SyntheticWindowsNormalizer(EventNormalizer):
    """Normalizer for synthetic Windows events."""

    def normalize(self, raw_event: dict[str, Any]) -> NormalizedEvent:
        """Normalize a synthetic Windows event.

        Expected fields:
        - event_id: str or int
        - event_time: ISO datetime string
        - host: str (optional)
        - user: str (optional)
        - event_type: str
        - process_name: str (optional)
        - process_id: int (optional)
        - parent_process_name: str (optional)
        - parent_process_id: int (optional)
        - command_line: str (optional)

        Args:
            raw_event: Raw event dictionary

        Returns:
            Normalized event
        """
        try:
            # Parse event_time
            event_time_str = safe_get(raw_event, "event_time")
            if event_time_str:
                if isinstance(event_time_str, str):
                    # Remove 'Z' suffix if present for parsing
                    event_time_str = event_time_str.rstrip("Z")
                    try:
                        event_time = datetime.fromisoformat(event_time_str)
                    except ValueError:
                        event_time = datetime.utcnow()
                elif isinstance(event_time_str, datetime):
                    event_time = event_time_str
                else:
                    event_time = datetime.utcnow()
            else:
                event_time = datetime.utcnow()

            # Extract fields
            event = NormalizedEvent(
                event_id=str(safe_get(raw_event, "event_id", "")),
                event_time=event_time,
                host=safe_get(raw_event, "host"),
                user=safe_get(raw_event, "user"),
                source=self.source,
                event_type=safe_get(raw_event, "event_type", "unknown"),
                process_name=safe_get(raw_event, "process_name"),
                process_id=safe_get(raw_event, "process_id"),
                parent_process_name=safe_get(raw_event, "parent_process_name"),
                parent_process_id=safe_get(raw_event, "parent_process_id"),
                command_line=safe_get(raw_event, "command_line"),
                raw=raw_event,
            )
            return event
        except Exception as e:
            logger.warning(f"Error normalizing event: {e}. Using fallback.")
            # Return minimal event rather than crashing
            return NormalizedEvent(
                event_id=str(safe_get(raw_event, "event_id", "unknown")),
                event_time=datetime.utcnow(),
                source=self.source,
                event_type=safe_get(raw_event, "event_type", "unknown"),
                raw=raw_event,
            )

    @property
    def source(self) -> str:
        """Return source identifier."""
        return "synthetic_windows"


class SyntheticNetworkNormalizer(EventNormalizer):
    """Normalizer for synthetic network events."""

    def normalize(self, raw_event: dict[str, Any]) -> NormalizedEvent:
        """Normalize a synthetic network event.

        Expected fields:
        - event_id: str or int
        - event_time: ISO datetime string
        - host: str (optional)
        - event_type: str
        - src_ip: str (optional)
        - dest_ip: str (optional)
        - src_port: int (optional)
        - dest_port: int (optional)
        - protocol: str (optional)

        Args:
            raw_event: Raw event dictionary

        Returns:
            Normalized event
        """
        try:
            # Parse event_time
            event_time_str = safe_get(raw_event, "event_time")
            if event_time_str:
                if isinstance(event_time_str, str):
                    event_time_str = event_time_str.rstrip("Z")
                    try:
                        event_time = datetime.fromisoformat(event_time_str)
                    except ValueError:
                        event_time = datetime.utcnow()
                elif isinstance(event_time_str, datetime):
                    event_time = event_time_str
                else:
                    event_time = datetime.utcnow()
            else:
                event_time = datetime.utcnow()

            # Extract fields
            event = NormalizedEvent(
                event_id=str(safe_get(raw_event, "event_id", "")),
                event_time=event_time,
                host=safe_get(raw_event, "host"),
                user=safe_get(raw_event, "user"),
                source=self.source,
                event_type=safe_get(raw_event, "event_type", "network"),
                src_ip=safe_get(raw_event, "src_ip"),
                dest_ip=safe_get(raw_event, "dest_ip"),
                src_port=safe_get(raw_event, "src_port"),
                dest_port=safe_get(raw_event, "dest_port"),
                protocol=safe_get(raw_event, "protocol"),
                raw=raw_event,
            )
            return event
        except Exception as e:
            logger.warning(f"Error normalizing network event: {e}. Using fallback.")
            return NormalizedEvent(
                event_id=str(safe_get(raw_event, "event_id", "unknown")),
                event_time=datetime.utcnow(),
                source=self.source,
                event_type=safe_get(raw_event, "event_type", "network"),
                raw=raw_event,
            )

    @property
    def source(self) -> str:
        """Return source identifier."""
        return "synthetic_network"


class NormalizationEngine:
    """Manages event normalization."""

    def __init__(self):
        """Initialize normalization engine with built-in normalizers."""
        self._normalizers: dict[str, EventNormalizer] = {}
        self.register_normalizer(SyntheticWindowsNormalizer())
        self.register_normalizer(SyntheticNetworkNormalizer())

    def register_normalizer(self, normalizer: EventNormalizer) -> None:
        """Register a normalizer.

        Args:
            normalizer: EventNormalizer instance
        """
        self._normalizers[normalizer.source] = normalizer
        logger.debug(f"Registered normalizer for source: {normalizer.source}")

    def normalize(
        self, raw_event: dict[str, Any], source: Optional[str] = None
    ) -> NormalizedEvent:
        """Normalize a raw event.

        Args:
            raw_event: Raw event dictionary
            source: Data source name. If None, attempts to detect from event.

        Returns:
            Normalized event

        Raises:
            ValueError: If source is unknown and cannot be detected
        """
        # Try to detect source if not provided
        if source is None:
            source = safe_get(raw_event, "source")

        # Use appropriate normalizer
        if source and source in self._normalizers:
            return self._normalizers[source].normalize(raw_event)

        # Fallback: use generic synthetic Windows normalizer
        logger.warning(f"Unknown source '{source}', using synthetic_windows normalizer")
        return self._normalizers["synthetic_windows"].normalize(raw_event)

    def normalize_batch(
        self, raw_events: list[dict[str, Any]], source: Optional[str] = None
    ) -> list[NormalizedEvent]:
        """Normalize a batch of raw events.

        Args:
            raw_events: List of raw event dictionaries
            source: Data source name (applies to all events)

        Returns:
            List of normalized events
        """
        normalized = []
        for raw_event in raw_events:
            try:
                event = self.normalize(raw_event, source=source)
                normalized.append(event)
            except Exception as e:
                logger.error(f"Error normalizing event: {e}")
                continue

        logger.info(f"Normalized {len(normalized)}/{len(raw_events)} events")
        return normalized

    def available_sources(self) -> list[str]:
        """Get list of available source normalizers.

        Returns:
            List of source identifiers
        """
        return list(self._normalizers.keys())


__all__ = [
    "EventNormalizer",
    "SyntheticWindowsNormalizer",
    "SyntheticNetworkNormalizer",
    "NormalizationEngine",
]

