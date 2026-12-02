from __future__ import annotations

from .api_keys import get_api_key
from .config import get_config
from .vendor_exceptions import VendorConfigurationError


def get_macro_news_ecos(
    curr_date: str,
    look_back_days: int = 7,
    limit: int = 10,
    region: str | None = None,
    language: str | None = None,
) -> str:
    """Bank of Korea ECOS macro summary: not implemented yet, and it must not look like it worked.

    A string that reads as a successful answer would stop the vendor chain, so the later Korean macro news
    fallbacks never run and the analysis gets no macro evidence at all. Until real series mappings and a
    dated parser exist, the adapter says it is unavailable and lets the next source answer.
    """
    if not get_api_key("ECOS_API_KEY"):
        raise VendorConfigurationError("ECOS API key is not configured.")
    if not get_config().get("ecos_series", []):
        raise VendorConfigurationError("ECOS series configuration is missing.")
    raise VendorConfigurationError(
        "ECOS macro adapter is not implemented: it has no series-code parser, so it returns no data.")
