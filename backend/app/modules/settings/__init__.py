"""`settings`: feature flags, module switches, security policies, branding, and the bootstrap.

Module-specific settings live in typed tables owned by the modules that use them (D-034). This
module owns the platform's own configuration (DATABASE_SCHEMA §7, D-074) and `GET /me/bootstrap`,
which gives the app everything it needs to build its navigation (MODULE_REGISTRY §1).
"""
