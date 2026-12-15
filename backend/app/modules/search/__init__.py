"""Global search (MODULE_REGISTRY §4, D-094): one query over what every module makes searchable.

It owns no tables and no permissions. Each module registers its sources with the kernel
(`app/shared/services/search.py`), and each source applies its own module's rules.
"""
