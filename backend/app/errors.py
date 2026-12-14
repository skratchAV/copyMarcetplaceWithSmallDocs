"""Ошибки API в том виде, который ждёт фронт: {"message": ...} и для 422 ещё {"errors": {поле: [...]}}."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException

type ErrorsByField = dict[str, list[str]]


class InvalidInput(Exception):
    def __init__(self, errors: ErrorsByField) -> None:
        super().__init__("The given data was invalid.")
        self.errors = errors


class ErrorBag:
    """Собирает все ошибки проверки, чтобы фронт получил их одним ответом, а не по одной."""

    def __init__(self) -> None:
        self.errors: ErrorsByField = {}

    def add(self, field: str, message: str) -> None:
        self.errors.setdefault(field, []).append(message)

    def has(self, field: str) -> bool:
        return field in self.errors

    def raise_if_any(self) -> None:
        if self.errors:
            raise InvalidInput(self.errors)

    def parse[Model: BaseModel](self, model: type[Model], data: dict[str, Any]) -> Model | None:
        """Пустые значения считаются отсутствующими: на них ответ «поле обязательно», а не «неверный тип»."""
        present = {key: value for key, value in data.items() if value is not None}
        try:
            return model.model_validate(present)
        except ValidationError as error:
            for problem in error.errors():
                self.add(field_path(problem["loc"]), problem["msg"])
            return None


def field_path(location: tuple[int | str, ...]) -> str:
    return ".".join(str(part) for part in location)


def validation_response(errors: ErrorsByField) -> JSONResponse:
    messages = [message for field_messages in errors.values() for message in field_messages]
    summary = messages[0]
    if len(messages) > 1:
        others = len(messages) - 1
        summary += f" (and {others} more error{'s' if others > 1 else ''})"
    return JSONResponse({"message": summary, "errors": errors}, status_code=422)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(InvalidInput)
    async def invalid_input(_: Request, error: InvalidInput) -> JSONResponse:
        return validation_response(error.errors)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        bag = ErrorBag()
        for problem in error.errors():
            bag.add(field_path(tuple(problem["loc"])[1:]), problem["msg"])
        return validation_response(bag.errors)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, error: HTTPException) -> JSONResponse:
        return JSONResponse({"message": error.detail}, status_code=error.status_code, headers=error.headers)
