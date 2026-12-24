class SchedulerError(Exception):
    pass


class UnknownJob(SchedulerError):
    pass


class UnknownHandler(SchedulerError):
    pass
