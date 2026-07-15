"""PyQt6 user interface.

UI modules import PyQt6 at module load, so they are imported lazily by
``zenith.app.main`` (inside a try/except) to keep the core importable on
headless systems. Nothing in the UI layer contains business logic — every
action calls into an application service.
"""
