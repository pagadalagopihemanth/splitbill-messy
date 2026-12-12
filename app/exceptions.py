from functools import wraps

from fastapi import HTTPException


def validate_request(fn):
    @wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    return inner
