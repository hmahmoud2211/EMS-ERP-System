"""`notifications`: in-app notifications, their email and push deliveries, and live updates.

Modules declare notification types for their outbox events (`registry.add_notification_types`).
This module records one notification per recipient and event, delivers it by email and push as the
organization's settings and the user's preferences allow, and signals the app over its WebSocket
(ARCHITECTURE §15, D-033, D-091).
"""
