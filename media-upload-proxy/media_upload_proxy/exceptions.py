class RedisInitializationError(Exception):
    pass


class KafkaInitializationError(Exception):
    pass


class PolicyExpiredError(Exception):
    pass


class FileAlreadyUploadedError(Exception):
    pass
