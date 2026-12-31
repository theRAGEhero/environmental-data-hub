from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .geography import normalize_vintage


def public_url(value: str) -> str:
    url = urlsplit(value)
    if url.scheme not in {"https", "http"} or not url.hostname or url.username or url.password:
        raise ValueError("expected an HTTP(S) URL without embedded credentials")
    return value


class CatalogueModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CsvProfileOptions(CatalogueModel):
    skip_rows: int = Field(default=0, ge=0)
    delimiter: str | None = Field(default=None, min_length=1, max_length=1)


class FilteredExport(CatalogueModel):
    summary_url: str
    parameters: dict[str, list[str] | str | int | bool]
    max_bytes: int = Field(gt=0)

    _validate_url = field_validator("summary_url")(public_url)


class Distribution(CatalogueModel):
    url: str
    filename: str
    version: str | None = None
    format: Literal["zip", "csv", "parquet", "json", "geojson", "xlsx", "xls", "ods", "sqlite", "gpkg"]
    size_bytes: int | None = Field(default=None, gt=0)
    publisher_md5: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    authentication: Literal["none", "required", "unknown"] = "unknown"
    etag_policy: Literal["strict", "allow_change"] = "strict"
    preflight_mode: Literal["head", "range_get"] = "head"
    subset: str | None = None
    crs: str | None = None
    csv_profile: CsvProfileOptions | None = None
    filtered_export: FilteredExport | None = None

    @field_validator("filename")
    @classmethod
    def safe_filename(cls, value: str) -> str:
        if not value or value in {".", "..", "manifest.json", "transfer.json"} or any(
            character in value for character in ("/", "\\", "\0")
        ):
            raise ValueError("filename must be a plain, non-reserved basename")
        return value

    _validate_url = field_validator("url")(public_url)


class Dataset(CatalogueModel):
    id: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str
    publisher: str | None = None
    landing_page: str | None = None
    documentation_url: str | None = None
    domain: Literal["air", "water", "soil", "food", "industrial", "cross-domain", "health"]
    matrix: str | None = None
    dataset_type: str | None = None
    geographic_coverage: str | None = None
    spatial_resolution: str | None = None
    boundary_vintage: str | None = None
    temporal_coverage: str | None = None
    temporal_resolution: str | None = None
    update_frequency: str | None = None
    formats: list[str] = Field(default_factory=list)
    license: str | None = None
    attribution: str | None = None
    access_restrictions: str | None = None
    limitations: list[str] = Field(default_factory=list)
    last_verified: date | None = None
    access_status: Literal["discovered", "documented", "verified_headers", "verified_api",
                           "verified_wfs", "restricted"] = "discovered"
    access_notes: str | None = None
    distribution: Distribution | None = None
    integration_status: Literal["not_started", "mapping_proposed", "awaiting_review"] = "not_started"
    human_review_required: bool | None = None

    @field_validator("boundary_vintage", mode="before")
    @classmethod
    def valid_boundary_vintage(cls, value):
        if value is None:
            return None
        return normalize_vintage(value)

    @property
    def eligible(self) -> bool:
        return (
            self.access_status in {"verified_headers", "verified_api", "verified_wfs"}
            and self.distribution is not None
            and self.distribution.authentication == "none"
            and self.license is not None
        )


def load_catalogue(directory: Path) -> dict[str, Dataset]:
    catalogue = {}
    if not directory.is_dir():
        raise ValueError(f"catalogue directory not found: {directory}")
    for path in sorted(directory.glob("*.yaml")):
        entries = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise ValueError(f"{path}: expected a list of datasets")
        for entry in entries:
            dataset = Dataset.model_validate(entry)
            if dataset.id in catalogue:
                raise ValueError(f"{path}: duplicate dataset ID {dataset.id}")
            catalogue[dataset.id] = dataset
    return catalogue
