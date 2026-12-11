"""The registrant's own details, used to fill webinar sign-up forms.

The repository is public, so nothing here is ever committed: the details come
from environment variables / a GitHub Secret (``REGISTRANT_PROFILE_YAML``, the
whole YAML text) / a file outside the checkout (``WEBINAR_PROFILE_FILE``) / the
git-ignored ``config/profile.yaml``. Values are never logged — only field names.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Optional

import yaml

from .config import PROFILE_YAML

FIELDS = ("name", "email", "phone", "company", "department", "title",
          "zip", "address", "address2", "memo", "industry", "company_size")


@dataclass(frozen=True)
class Profile:
    name: str = ""
    email: str = ""
    phone: str = ""
    company: str = ""
    department: str = ""
    title: str = ""
    zip: str = ""
    address: str = ""
    address2: str = ""
    memo: str = ""
    industry: str = ""      # a drop-down value as the site spells it (e.g. "제조업")
    company_size: str = ""  # e.g. "5,000명 이상"

    def __repr__(self) -> str:  # never print the values (logs are public)
        filled = [f.name for f in fields(self) if getattr(self, f.name)]
        return f"Profile(filled={filled})"

    __str__ = __repr__

    def missing(self, needed) -> list[str]:
        """Names of the `needed` fields that are empty."""
        return [n for n in needed if not getattr(self, n, "")]


def _from_mapping(data: dict) -> dict[str, str]:
    return {k: str(data[k]).strip() for k in FIELDS if data.get(k) not in (None, "")}


def _read_yaml(text: str) -> dict[str, str]:
    data = yaml.safe_load(text) or {}
    return _from_mapping(data) if isinstance(data, dict) else {}


def load_profile() -> Optional[Profile]:
    """The profile from the first source that has one, with env-var overrides; None if empty."""
    values: dict[str, str] = {}
    text = os.getenv("REGISTRANT_PROFILE_YAML", "").strip()
    path = os.getenv("WEBINAR_PROFILE_FILE", "").strip()
    if text:
        values = _read_yaml(text)
    elif path and Path(path).expanduser().is_file():
        values = _read_yaml(Path(path).expanduser().read_text(encoding="utf-8"))
    elif PROFILE_YAML.is_file():
        values = _read_yaml(PROFILE_YAML.read_text(encoding="utf-8"))
    for name in FIELDS:  # a single field can be overridden by REGISTRANT_<FIELD>
        v = os.getenv(f"REGISTRANT_{name.upper()}", "").strip()
        if v:
            values[name] = v
    return Profile(**values) if values else None
