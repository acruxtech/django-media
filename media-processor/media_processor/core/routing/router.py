class Router:

    def __init__(self, key: str, routes_map: dict):
        self.key = key
        self.routes_map = routes_map

    def get_key(self):
        assert self.key is not None
        assert isinstance(self.key, str)
        return self.key

    def get_routes_map(self):
        assert self.routes_map is not None
        assert isinstance(self.routes_map, dict)
        return self.routes_map

    def __call__(self, media_meta_obj):
        key_data = getattr(media_meta_obj, self.get_key())
        route = self.get_routes_map().get(key_data)
        if not route:
            raise KeyError(f'Cannot find route for key: {self.key} '
                           f'in media meta: {media_meta_obj}')
        return route(media_meta_obj)
