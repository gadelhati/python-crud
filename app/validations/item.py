class ItemValidation:
    NAME_MIN_LENGTH = 1
    NAME_MAX_LENGTH = 255

    @staticmethod
    def validate_name(value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Item name is required")
        return normalized
