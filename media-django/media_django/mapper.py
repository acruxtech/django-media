import re
import base64
import json
from django.conf import settings


class S3MetaMapper:
    def __init__(self, upload_meta, inverted_mode=False):
        self.upload_meta = upload_meta
        self.inverted_mode = inverted_mode

    def _get_framework_settings(self) -> dict:
        f_settings = settings.ADVANTAGE.get('SIMPLE_MEDIA')
        assert f_settings is not None, (
            f"You must configure ADVANTAGE SIMPLE_MEDIA in django settings.py "
            f"or set all cls attr in {self.__class__.__name__}"
        )
        return f_settings

    def _get_mapping_keys(self, mapping_dict):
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
        s = self._get_framework_settings()
        MAPPING = s.get("MAPPING")
        if MAPPING:
            assert isinstance(MAPPING, dict), (
                f"{self.__class__.__name__}: MAPPING MUST BE A DICT"
            )
            flat_mapping = self._get_mapping_keys(MAPPING)
            if self.inverted_mode:
                inverted = {}
                for k, v in flat_mapping.items():
                    if isinstance(k, str) and isinstance(v, str):
                        inverted[v] = k
                return inverted
            return flat_mapping.copy()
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
        regex_mappings = []
        string_mappings = []

        for pattern, replacement in mapping.items():
            if isinstance(pattern, str) and pattern.startswith('regex::'):
                regex_pattern = pattern[len('regex::'):]
                try:
                    compiled = re.compile(regex_pattern)
                    regex_mappings.append((compiled, replacement))
                except re.error:
                    continue
            else:
                string_mappings.append((pattern, replacement))

        string_mappings.sort(key=lambda x: len(x[0]), reverse=True)
        for pattern, repl in string_mappings:
            if isinstance(pattern, str) and isinstance(repl, str):
                s = s.replace(pattern, repl)

        for compiled, repl in regex_mappings:
            s = compiled.sub(repl, s)

        return s