from owrx.config.core import CoreConfig
from owrx.files import writeSafely
from owrx.config.migration import Migrator
from owrx.property import PropertyLayer, PropertyDeleted
from owrx.jsons import Encoder
import json


class DynamicConfig(PropertyLayer):
    def __init__(self):
        super().__init__()
        try:
            with open(DynamicConfig._getSettingsFile()) as f:
                for k, v in json.load(f).items():
                    if isinstance(v, dict):
                        self[k] = DynamicConfig._toLayer(v)
                    else:
                        self[k] = v
        except FileNotFoundError:
            pass
        Migrator.migrate(self)

    @staticmethod
    def _toLayer(dictionary: dict):
        layer = PropertyLayer()
        for k, v in dictionary.items():
            if isinstance(v, dict):
                layer[k] = DynamicConfig._toLayer(v)
            else:
                layer[k] = v
        return layer

    @staticmethod
    def _getSettingsFile():
        coreConfig = CoreConfig()
        return f"{coreConfig.get_data_directory()}/settings.json"

    def store(self):
        # has passwords and access keys of other sites
        writeSafely(DynamicConfig._getSettingsFile(), json.dumps(self.__dict__(), indent=4, cls=Encoder), private=True)

    def __delitem__(self, key):
        self.__setitem__(key, PropertyDeleted)

    def __contains__(self, item):
        if not super().__contains__(item):
            return False
        return super().__getitem__(item) is not PropertyDeleted

    def __getitem__(self, item):
        if self.__contains__(item):
            return super().__getitem__(item)
        raise KeyError(f'Key "{item}" does not exist')

    def __dict__(self):
        return {k: v for k, v in super().__dict__().items() if v is not PropertyDeleted}

    def keys(self):
        return [k for k in super().keys() if self.__contains__(k)]
