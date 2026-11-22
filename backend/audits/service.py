"""Audits service — run technical SEO crawl + PageSpeed audit."""
import uuid
import asyncio
from datetime import datetime
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from database.models.seo_audit import SeoAudit, AuditStatus
from database.models.audit_issue import AuditIssue, IssueSeverity
from database.models.domain import Domain
from database.models.project import Project
from backend.audits.schema import RunAuditRequest


PAGESPEED_API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _assert_domain_access(
        self, domain_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Domain:
        result = await self.db.execute(
            select(Domain)
            .join(Project, Domain.project_id == Project.id)
            .where(Domain.id == domain_id, Project.owner_id == owner_id)
        )
        domain = result.scalar_one_or_none()
        if not domain:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found.")
        return domain

    async def get_audit(self, audit_id: uuid.UUID, owner_id: uuid.UUID) -> SeoAudit:
        result = await self.db.execute(
            select(SeoAudit)
            .join(Domain, SeoAudit.domain_id == Domain.id)
            .join(Project, Domain.project_id == Project.id)
            .where(SeoAudit.id == audit_id, Project.owner_id == owner_id)
        )
        audit = result.scalar_one_or_none()
        if not audit:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit not found.")
        return audit

    async def list_audits(self, domain_id: uuid.UUID, owner_id: uuid.UUID) -> list:
        await self._assert_domain_access(domain_id, owner_id)
        result = await self.db.execute(
            select(SeoAudit)
            .where(SeoAudit.domain_id == domain_id)
            .order_by(SeoAudit.created_at.desc())
            .limit(10)
        )
        return result.scalars().all()

    async def run_audit(
        self, data: RunAuditRequest, owner_id: uuid.UUID
    ) -> SeoAudit:
        domain = await self._assert_domain_access(data.domain_id, owner_id)

        # Create audit record
        audit = SeoAudit(
            domain_id=domain.id,
            status=AuditStatus.running,
            started_at=datetime.utcnow(),
        )
        self.db.add(audit)
        await self.db.commit()
        await self.db.refresh(audit)

        try:
            issues, pagespeed_data, score_breakdown = await self._perform_audit(
                domain.domain, data.include_pagespeed
            )
            overall_score = self._compute_score(score_breakdown)

            # Persist issues
            for issue_data in issues:
                issue = AuditIssue(audit_id=audit.id, **issue_data)
                self.db.add(issue)

            audit.status = AuditStatus.completed
            audit.pages_audited = 1  # Basic homepage audit
            audit.overall_score = overall_score
            audit.score_breakdown = score_breakdown
            audit.pagespeed_data = pagespeed_data
            audit.completed_at = datetime.utcnow()
            # Mark domain as analyzed
            domain.last_analyzed_at = datetime.utcnow()

        except Exception as exc:
            audit.status = AuditStatus.failed
            audit.completed_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(audit)
        return audit

    async def _perform_audit(
        self, domain: str, include_pagespeed: bool
    ):
        """Fetch homepage + optionally PageSpeed, then identify issues."""
        url = f"https://{domain}"
        issues = []
        pagespeed_data = None
        score_breakdown = {
            "https": 0.0,
            "pagespeed": 0.0,
            "meta_tags": 0.0,
            "robots_txt": 0.0,
            "sitemap": 0.0,
        }

        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            # --- Homepage crawl ---
            try:
                resp = await client.get(url, headers={"User-Agent": "RankSleuth-Bot/1.0"})
                html = resp.text

                # HTTPS check
                if url.startswith("https://"):
                    score_breakdown["https"] = 20.0
                else:
                    issues.append({
                        "issue_type": "no_https",
                        "severity": IssueSeverity.critical,
                        "affected_url": url,
                        "title": "Site not served over HTTPS",
                        "description": "The homepage responded over HTTP rather than HTTPS.",
                        "recommendation": "Install an SSL certificate and redirect all HTTP traffic to HTTPS.",
                    })

                # Title tag
                import re
                title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
                if title_match:
                    title = title_match.group(1).strip()
                    if len(title) < 10:
                        issues.append({
                            "issue_type": "title_too_short",
                            "severity": IssueSeverity.warning,
                            "affected_url": url,
                            "title": "Page title is too short",
                            "description": f"Title is only {len(title)} characters. Recommended: 50–60 characters.",
                            "recommendation": "Write a descriptive title between 50 and 60 characters.",
                        })
                    elif len(title) > 70:
                        issues.append({
                            "issue_type": "title_too_long",
                            "severity": IssueSeverity.warning,
                            "affected_url": url,
                            "title": "Page title is too long",
                            "description": f"Title is {len(title)} characters. Google may truncate it in results.",
                            "recommendation": "Shorten the title to under 60 characters.",
                        })
                    score_breakdown["meta_tags"] += 10.0
                else:
                    issues.append({
                        "issue_type": "missing_title",
                        "severity": IssueSeverity.critical,
                        "affected_url": url,
                        "title": "Missing <title> tag",
                        "description": "The homepage has no <title> tag.",
                        "recommendation": "Add a unique, descriptive <title> tag to every page.",
                    })

                # Meta description
                desc_match = re.search(
                    r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']',
                    html, re.IGNORECASE,
                )
                if desc_match:
                    desc = desc_match.group(1).strip()
                    if len(desc) < 50:
                        issues.append({
                            "issue_type": "meta_description_too_short",
                            "severity": IssueSeverity.warning,
                            "affected_url": url,
                            "title": "Meta description is too short",
                            "description": f"Description is {len(desc)} chars. Recommended: 120–160.",
                            "recommendation": "Write a compelling meta description of 120–160 characters.",
                        })
                    score_breakdown["meta_tags"] += 10.0
                else:
                    issues.append({
                        "issue_type": "missing_meta_description",
                        "severity": IssueSeverity.warning,
                        "affected_url": url,
                        "title": "Missing meta description",
                        "description": "No meta description found on the homepage.",
                        "recommendation": "Add a unique meta description of 120–160 characters.",
                    })

                # H1 tag
                h1_matches = re.findall(r"<h1[^>]*>.*?</h1>", html, re.IGNORECASE | re.DOTALL)
                if not h1_matches:
                    issues.append({
                        "issue_type": "missing_h1",
                        "severity": IssueSeverity.warning,
                        "affected_url": url,
                        "title": "Missing H1 heading",
                        "description": "No H1 tag found on the homepage.",
                        "recommendation": "Add exactly one H1 tag that describes the page's main topic.",
                    })
                elif len(h1_matches) > 1:
                    issues.append({
                        "issue_type": "multiple_h1",
                        "severity": IssueSeverity.info,
                        "affected_url": url,
                        "title": f"Multiple H1 tags ({len(h1_matches)} found)",
                        "description": "Multiple H1 tags can dilute topical focus.",
                        "recommendation": "Use a single H1 per page.",
                    })

                # Images without alt text
                img_no_alt = len(re.findall(r"<img(?![^>]*\balt\b)[^>]*>", html, re.IGNORECASE))
                if img_no_alt > 0:
                    issues.append({
                        "issue_type": "images_missing_alt",
                        "severity": IssueSeverity.warning,
                        "affected_url": url,
                        "title": f"{img_no_alt} image(s) missing alt text",
                        "description": "Images without alt text are inaccessible and miss keyword opportunities.",
                        "recommendation": "Add descriptive alt attributes to all images.",
                    })

            except httpx.RequestError:
                issues.append({
                    "issue_type": "homepage_unreachable",
                    "severity": IssueSeverity.critical,
                    "affected_url": url,
                    "title": "Homepage unreachable",
                    "description": "Could not connect to the domain during audit.",
                    "recommendation": "Verify the domain is live and publicly accessible.",
                })

            # --- robots.txt check ---
            try:
                robots_resp = await client.get(f"https://{domain}/robots.txt")
                if robots_resp.status_code == 200:
                    score_breakdown["robots_txt"] = 10.0
                else:
                    issues.append({
                        "issue_type": "missing_robots_txt",
                        "severity": IssueSeverity.info,
                        "affected_url": f"https://{domain}/robots.txt",
                        "title": "No robots.txt found",
                        "description": f"robots.txt returned HTTP {robots_resp.status_code}.",
                        "recommendation": "Create a robots.txt file to guide search engine crawlers.",
                    })
            except Exception:
                pass

            # --- sitemap.xml check ---
            try:
                sitemap_resp = await client.get(f"https://{domain}/sitemap.xml")
                if sitemap_resp.status_code == 200:
                    score_breakdown["sitemap"] = 10.0
                else:
                    issues.append({
                        "issue_type": "missing_sitemap",
                        "severity": IssueSeverity.warning,
                        "affected_url": f"https://{domain}/sitemap.xml",
                        "title": "No sitemap.xml found",
                        "description": f"sitemap.xml returned HTTP {sitemap_resp.status_code}.",
                        "recommendation": "Create and submit a sitemap.xml to Google Search Console.",
                    })
            except Exception:
                pass

            # --- PageSpeed Insights (optional, no key needed for basic) ---
            if include_pagespeed:
                try:
                    ps_resp = await client.get(
                        PAGESPEED_API,
                        params={"url": url, "strategy": "mobile"},
                        timeout=20.0,
                    )
                    if ps_resp.status_code == 200:
                        ps_json = ps_resp.json()
                        cats = ps_json.get("lighthouseResult", {}).get("categories", {})
                        perf_score = cats.get("performance", {}).get("score", None)
                        if perf_score is not None:
                            score_breakdown["pagespeed"] = round(perf_score * 50, 1)  # 0–50 points
                            if perf_score < 0.5:
                                issues.append({
                                    "issue_type": "low_pagespeed_score",
                                    "severity": IssueSeverity.critical,
                                    "affected_url": url,
                                    "title": f"Low PageSpeed score: {round(perf_score * 100)}",
                                    "description": "Mobile PageSpeed score below 50. Core Web Vitals likely failing.",
                                    "recommendation": "Optimize images, reduce JS/CSS, and enable browser caching.",
                                })
                            elif perf_score < 0.7:
                                issues.append({
                                    "issue_type": "moderate_pagespeed_score",
                                    "severity": IssueSeverity.warning,
                                    "affected_url": url,
                                    "title": f"Moderate PageSpeed score: {round(perf_score * 100)}",
                                    "description": "Mobile PageSpeed between 50–70. Some improvement needed.",
                                    "recommendation": "Review PageSpeed recommendations for quick wins.",
                                })
                        pagespeed_data = {
                            "performance_score": perf_score,
                            "source": "Google PageSpeed Insights API v5",
                            "strategy": "mobile",
                            "disclaimer": "Score is from Google PageSpeed Insights, not a Google ranking signal.",
                        }
                except Exception:
                    pass  # PageSpeed is best-effort

        return issues, pagespeed_data, score_breakdown

    def _compute_score(self, breakdown: dict) -> float:
        """Sum score components (max 100). NOT an official Google score."""
        return min(100.0, round(sum(breakdown.values()), 1))
