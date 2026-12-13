from enum import StrEnum


class UserRole(StrEnum):
    CUSTOMER = "customer"
    PROVIDER = "provider"
    ADMIN = "admin"


class PreferredLanguage(StrEnum):
    ENGLISH = "en"
    HINDI = "hi"
    MARATHI = "mr"
    URDU = "ur"
    HINGLISH = "hl"

class AssistantIntent(StrEnum):
    CREATE_TASK = "create_task"
    ASK_SERVICES = "ask_services"
    ASK_HOW_IT_WORKS = "ask_how_it_works"
    CANCEL_OR_MODIFY_BOOKING = "cancel_or_modify_booking"
    GENERAL_CONVERSATION = "general_conversation"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


class ProviderVerificationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class DataSource(StrEnum):
    LIVE = "live"
    SYNTHETIC = "synthetic"
