"""list / get / search specimens against the cerevi registry."""
from __future__ import annotations

from typing import Iterable

from ..client import CatalogClient
from ..models import Specimen, SpecimenCandidate


DEFAULT_MAX_RESULTS = 5


async def list_specimens(client: CatalogClient | None = None) -> list[Specimen]:
    return await (client or CatalogClient()).list_specimens()


async def get_specimen(specimen_id: str, client: CatalogClient | None = None) -> Specimen:
    return await (client or CatalogClient()).get_specimen(specimen_id)


async def search_specimens(
    query: str,
    *,
    species: str | None = None,
    max_results: int = DEFAULT_MAX_RESULTS,
    client: CatalogClient | None = None,
) -> list[SpecimenCandidate]:
    """Return top-N candidates ranked by a simple keyword score.

    Real ranking lives in the LLM; this is a deterministic prefilter so the
    agent only feeds a handful of records into the prompt.
    """
    if max_results < 1:
        raise ValueError("max_results must be >= 1")
    if not isinstance(query, str):
        raise TypeError("query must be a string")

    specimens = await list_specimens(client)
    scored: list[tuple[float, Specimen, str]] = []
    for sp in specimens:
        if species and sp.species and sp.species.lower() != species.lower():
            continue
        score, reason = score_specimen(sp, query)
        if score > 0 or not query.strip():
            scored.append((score, sp, reason))

    scored.sort(key=lambda item: item[0], reverse=True)
    out: list[SpecimenCandidate] = []
    for score, sp, reason in scored[:max_results]:
        out.append(
            SpecimenCandidate(
                id=sp.id,
                name=sp.name,
                species=sp.species,
                description=sp.description,
                image_variants=list(sp.image_variants),
                score=score,
                reason=reason or None,
            )
        )
    return out


def score_specimen(specimen: Specimen, query: str) -> tuple[float, str]:
    """Tiny keyword scorer; reasoning is left to the LLM."""
    q = (query or "").lower().strip()
    if not q:
        return 0.0, ""
    tokens = [tok for tok in _tokenize(q) if tok]
    if not tokens:
        return 0.0, ""

    haystacks: list[tuple[str, float, str]] = [
        (specimen.id.lower(), 3.0, "id"),
        (specimen.name.lower(), 2.0, "name"),
        ((specimen.species or "").lower(), 2.0, "species"),
        ((specimen.description or "").lower(), 1.0, "description"),
    ]

    score = 0.0
    matched_fields: list[str] = []
    for token in tokens:
        for text, weight, field in haystacks:
            if token and token in text:
                score += weight
                if field not in matched_fields:
                    matched_fields.append(field)
                break
    reason = f"matched on {', '.join(matched_fields)}" if matched_fields else ""
    return score, reason


def _tokenize(value: str) -> Iterable[str]:
    buf: list[str] = []
    for ch in value:
        if ch.isalnum():
            buf.append(ch)
        else:
            if buf:
                yield "".join(buf)
                buf = []
    if buf:
        yield "".join(buf)
