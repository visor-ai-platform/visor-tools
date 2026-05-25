"""Dataset catalog: thin async client over the cerevi-server registry.

Exposes list/get/search of specimens (KB-scale metadata only; this is a
control-plane tool, never a vector for image bytes). Backend defaults to
the LAN cerevi instance and tolerates self-signed TLS in dev mode — see
`VISOR_CATALOG_TLS_VERIFY`.
"""
