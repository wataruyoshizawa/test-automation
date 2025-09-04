from typing import Any, Dict


REQUIRED_ROOT_KEYS = ["meta", "screens"]
REQUIRED_SCREEN_KEYS = ["id", "name", "url", "elements"]


class SchemaError(Exception):
    pass


def validate(data: Dict[str, Any]) -> None:
   for k in REQUIRED_ROOT_KEYS:
    if k not in data:
     raise SchemaError(f"Missing root key: {k}")
    for sc in data["screens"]:
      for k in REQUIRED_SCREEN_KEYS:
       if k not in sc:
        raise SchemaError(f"Missing screen key: {k} in {sc.get('id')}")