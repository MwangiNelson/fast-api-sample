from typing import Optional, TypeVar
from ..schemas import ResponseSchema



# def create_response(data: Optional[dict] = None, message: Optional[str] = "Success", status: str = "success", status_code: int = 200) -> ResponseSchema[T]:
#     """
#     THis function creates a response schema with the specified data, message, and status.
#     Args:
#         data (Optional[T], optional): The data to be returned. Defaults to None.
#         message (Optional[str], optional): The message to be returned. Defaults to "Success".
#         status (str, optional): The status of the response. Defaults to "success".
#         status_code (int, optional): The status code of the response. Defaults to 200.
#     Returns:
#         ResponseSchema[T]: The response schema with the specified data, message, status, and status code.
#     """
#     return ResponseSchema(status=status, message=message, data=data)

def create_response(message: str, status: str, status_code: int, data: dict | None = None):
        return ResponseSchema(
            status=status,
            message=message,
            data=data,
            status_code=status_code  # Pass the status_code
        )