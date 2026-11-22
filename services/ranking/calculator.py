"""Ranking calculator — finds where a domain appears in SERP results."""
from typing import Optional

from services.serp.base import SerpResponse


def find_domain_ranking(
    serp_response: SerpResponse,
    target_domain: str,
    check_subdomains: bool = True,
) -> dict:
    """
    Finds all ranking URLs for target_domain in the SERP results.

    Domain matching rules:
    - Strip www. prefix before comparing
    - If check_subdomains: match if target_domain is a suffix of result domain
      e.g. target=urbancompany.com matches pro.urbancompany.com
    - NOT FOUND in this depth ≠ globally not ranked

    Returns:
        {
            "found": bool,
            "best_position": Optional[int],
            "ranking_urls": List[dict],  # [{position, url, type, is_subdomain}]
            "is_subdomain_match": bool,
            "result_depth_checked": int,
        }
    """
    target_clean = target_domain.lower().lstrip("www.").strip("/")
    matches = []

    all_results = serp_response.organic_results + serp_response.paid_results
    for result in all_results:
        result_domain_clean = result.domain.lower().lstrip("www.")
        if result_domain_clean == target_clean:
            matches.append(
                {
                    "position": result.position,
                    "url": result.url,
                    "type": result.result_type,
                    "is_subdomain": False,
                }
            )
        elif check_subdomains and result_domain_clean.endswith("." + target_clean):
            matches.append(
                {
                    "position": result.position,
                    "url": result.url,
                    "type": result.result_type,
                    "is_subdomain": True,
                }
            )

    matches.sort(key=lambda x: x["position"])

    return {
        "found": len(matches) > 0,
        "best_position": matches[0]["position"] if matches else None,
        "ranking_urls": matches,
        "is_subdomain_match": any(m["is_subdomain"] for m in matches),
        "result_depth_checked": len(all_results),
    }
