"""Public interface of `procurement`, the only part other modules may import (ARCHITECTURE §6.2).

- `ordered_for`: what was ordered for another module's record, such as a project: what is still to
  come and what came, for each currency (ACCOUNTING_RULES §6, D-137).
"""

from app.modules.procurement.repositories.source_orders import OrderedFor, ordered_for

__all__ = ["OrderedFor", "ordered_for"]
