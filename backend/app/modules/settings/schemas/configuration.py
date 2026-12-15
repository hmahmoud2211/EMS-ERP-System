"""Feature flags and module switches: `/feature-flags` and `/module-settings` (D-074)."""

from pydantic import Field

from app.shared.schemas.base import RequestSchema, ResponseSchema


class FeatureFlagRead(ResponseSchema):
    key: str
    default: bool = Field(description="The value declared in code")
    deployment: bool | None = Field(description="The deployment's choice, if it made one")
    organization: bool | None = Field(description="The active organization's choice, if any")
    enabled: bool = Field(description="The value in effect for the active organization")


class FeatureFlagChoice(RequestSchema):
    """`null` withdraws the choice: the flag falls back to the deployment's, then its default."""

    enabled: bool | None = Field(examples=[False])


class ModuleSettingRead(ResponseSchema):
    module_id: str
    switchable: bool = Field(description="False for platform modules, which are always on")
    flag_enabled: bool = Field(description="Whether its `module.<id>` flag is on")
    switched_off: bool = Field(description="Whether the organization switched it off")
    enabled: bool = Field(description="Whether the module is available in the organization")


class ModuleSwitch(RequestSchema):
    enabled: bool = Field(examples=[False])
