"""
database/models/__init__.py
Import every ORM model so SQLAlchemy registers all table metadata
in a single import and Alembic can discover them all.
"""

from database.models.user import User
from database.models.project import Project
from database.models.domain import Domain
from database.models.competitor import Competitor
from database.models.crawl_job import CrawlJob, CrawlStatus
from database.models.crawled_page import CrawledPage
from database.models.keyword import Keyword
from database.models.keyword_metric import KeywordMetric
from database.models.keyword_source import KeywordSource, KeywordSourceType, KeywordClassification
from database.models.serp_snapshot import SerpSnapshot, DeviceType
from database.models.serp_result import SerpResult, SerpResultType
from database.models.ranking_position import RankingPosition, PositionType
from database.models.ranking_history import RankingHistory, ChangeType
from database.models.backlink import Backlink
from database.models.backlink_history import BacklinkHistory
from database.models.traffic_estimate import TrafficEstimate
from database.models.seo_audit import SeoAudit, AuditStatus
from database.models.audit_issue import AuditIssue, IssueSeverity
from database.models.scheduled_job import ScheduledJob, JobType, JobFrequency
from database.models.api_usage_log import ApiUsageLog

__all__ = [
    "User",
    "Project",
    "Domain",
    "Competitor",
    "CrawlJob", "CrawlStatus",
    "CrawledPage",
    "Keyword",
    "KeywordMetric",
    "KeywordSource", "KeywordSourceType", "KeywordClassification",
    "SerpSnapshot", "DeviceType",
    "SerpResult", "SerpResultType",
    "RankingPosition", "PositionType",
    "RankingHistory", "ChangeType",
    "Backlink",
    "BacklinkHistory",
    "TrafficEstimate",
    "SeoAudit", "AuditStatus",
    "AuditIssue", "IssueSeverity",
    "ScheduledJob", "JobType", "JobFrequency",
    "ApiUsageLog",
]
