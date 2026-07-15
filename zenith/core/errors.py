"""Typed exception hierarchy for the whole application.

Services raise these instead of bare ``Exception`` so the UI and tests can
distinguish an authorization failure from a validation error from a genuine
bug.
"""

from __future__ import annotations


class ZenithError(Exception):
    """Base class for every expected, handled application error."""


class ConfigurationError(ZenithError):
    """Invalid or missing configuration / profile definition."""


class ValidationError(ZenithError):
    """User-supplied data failed a business rule."""


class NotFoundError(ZenithError):
    """A requested entity does not exist."""


class AuthenticationError(ZenithError):
    """Login failed (bad credentials, inactive account, locked out)."""


class AuthorizationError(ZenithError):
    """The current user lacks a required permission."""


class MigrationError(ZenithError):
    """A schema migration could not be applied."""


class BackupError(ZenithError):
    """Backup or restore failed / was rejected as incompatible."""


class LicenseError(ZenithError):
    """Licensing check failed."""


class DomainRuleError(ZenithError):
    """A domain invariant was violated (e.g. deleting an approved document)."""
