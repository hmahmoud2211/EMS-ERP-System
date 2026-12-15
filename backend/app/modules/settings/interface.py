"""Public interface of `settings`, the only part other modules may import (ARCHITECTURE §6.2).

- `allocate_number`: the next number of a document, in the caller's transaction (D-088). The
  module declares the document type on `registry.numbering` (`app.shared.services.numbering`).

The flags, module switches, and security policies reach other modules through the kernel's
registry slots instead.
"""

from app.modules.settings.services.numbering import allocate_number

__all__ = ["allocate_number"]
