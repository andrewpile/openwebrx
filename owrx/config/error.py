class ConfigError(Exception):
    def __init__(self, key, message):
        super().__init__(f"Configuration Error (key: {key}): {message}")
