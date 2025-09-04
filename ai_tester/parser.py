from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any
import os
import re


@dataclass
class Step:
    action: str
    params: Dict[str, Any]


@dataclass
class Flow:
    id: str
    priority: str
    steps: List[Step]


@dataclass
class Screen:
    id: str
    name: str
    url: str
    elements: List[Dict[str, Any]]
    flows: List[Flow]


@dataclass
class Spec:
    base_url: str
    screens: List[Screen]


VAR_PATTERN = re.compile(r"\$\{env\.([A-Z0-9_]+)\}")


def _subst_env(val: Any) -> Any:
    if isinstance(val, str):
        def repl(m: re.Match[str]) -> str:
            return os.getenv(m.group(1), "***")
        return VAR_PATTERN.sub(repl, val)
    if isinstance(val, list):
        return [_subst_env(v) for v in val]
    if isinstance(val, dict):
        return {k: _subst_env(v) for k, v in val.items()}
    return val


def parse(raw: Dict[str, Any]) -> Spec:
    base_url = raw["meta"]["base_url"].rstrip("/")
    screens: List[Screen] = []
    for sc in raw["screens"]:
        flows: List[Flow] = []
        for fl in sc.get("flows", []):
            steps: List[Step] = [
                Step(action=st["action"], params={k: v for k, v in st.items() if k != "action"})
                for st in fl.get("steps", [])
            ]
            flows.append(Flow(id=fl["id"], priority=fl.get("priority", "Medium"), steps=steps))
        screens.append(
            Screen(
                id=sc["id"],
                name=sc["name"],
                url=sc["url"],
                elements=sc.get("elements", []),
                flows=flows,
            )
        )
    return Spec(base_url=base_url, screens=screens)
