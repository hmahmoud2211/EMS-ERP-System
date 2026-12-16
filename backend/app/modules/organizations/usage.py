"""Usage-check targets of the organization structure (ARCHITECTURE §6.3).

Modules above `organizations` register checks under these names, such as `employees` checking
that a department has no current employees. A record isn't deactivated while any check finds a user.
"""

from typing import Final

ORGANIZATION: Final = "organizations.organization"
BRANCH: Final = "organizations.branch"
DEPARTMENT: Final = "organizations.department"
TEAM: Final = "organizations.team"
JOB_POSITION: Final = "organizations.job_position"
COST_CENTER: Final = "organizations.cost_center"
BUSINESS_LOCATION: Final = "organizations.business_location"
