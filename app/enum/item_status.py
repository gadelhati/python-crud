from enum import StrEnum


class ItemStatus(StrEnum):
    DRAFT = "draft"
    DONE = "done"
    VERIFIED = "verified"
    REVIEWED = "reviewed"
