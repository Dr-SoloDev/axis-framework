from .daily_brief import DailyBriefLoop
from .subscription_audit import SubscriptionAuditLoop
from .brain_auto_commit import BrainAutoCommitLoop
from .brain_merge import BrainMergeLoop
from .pipeline_executor import PipelineExecutorLoop
from .media_daily import MediaDailyLoop
from .news_daily import NewsDailyLoop
from .creator_daily import CreatorDailyLoop
from .evidence_retention import EvidenceRetentionLoop
from .ops_monitor import OpsMonitorLoop

ALL_LOOPS = [
    DailyBriefLoop(),
    SubscriptionAuditLoop(),
    BrainAutoCommitLoop(),
    BrainMergeLoop(),
    PipelineExecutorLoop(),
    MediaDailyLoop(),
    NewsDailyLoop(),
    CreatorDailyLoop(),
    EvidenceRetentionLoop(),
    OpsMonitorLoop(),
]
