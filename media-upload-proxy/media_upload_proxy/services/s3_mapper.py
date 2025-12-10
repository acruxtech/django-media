import base64
import json

from media_upload_proxy.settings import settings


class S3MetaMapper:

    def __init__(self, upload_meta, inverted_mode=False):
        self.upload_meta = upload_meta
        self.inverted_mode = inverted_mode

    @staticmethod
    def _get_mapping_keys(mapping_dict):
        flat_dict = {}

        def _flatten(current_dict):
            if not isinstance(current_dict, dict):
                return

            for key, value in current_dict.items():
                if isinstance(value, dict):
                    _flatten(value)
                else:
                    flat_dict[key] = value

        _flatten(mapping_dict)

        return flat_dict

    def _get_mapping(self):
        mapping = settings.get_mapping()
        if mapping:
            assert type(mapping) is dict, (
                f"{self.__class__.__name__}: MAPPING MUST BE A DICT"
            )
            self._get_mapping_keys(mapping)
            if self.inverted_mode:
                return {v: k for k, v in mapping.items()}
            return mapping.copy()
        return {}

    def process(self):
        self.upload_meta = self._recursive_process(self.upload_meta)
        return self.upload_meta

    def _recursive_process(self, data):
        if isinstance(data, dict):
            return {k: self._recursive_process(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._recursive_process(item) for item in data]
        elif isinstance(data, str):
            return self._process_string(data)
        return data

    def _process_string(self, s):
        processed = self._try_process_base64(s)
        return self._replace_partial_matches(processed)

    def _try_process_base64(self, s):
        try:
            decoded = base64.b64decode(s).decode('utf-8')
            parsed = json.loads(decoded)
            processed = self._recursive_process(parsed)
            reencoded = base64.b64encode(json.dumps(processed).encode()).decode()
            return reencoded
        except Exception:
            return s

    def _replace_partial_matches(self, s):
        mapping = self._get_mapping()
        for key in sorted(mapping.keys(), key=len, reverse=True):
            s = s.replace(key, mapping[key])
        return s
