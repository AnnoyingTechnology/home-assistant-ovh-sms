# ============================
# File: custom_components/ovh_sms/notify.py  (hard-fix path version)
# ============================
from __future__ import annotations

import logging
from typing import Any, Final
from functools import partial

import voluptuous as vol

from homeassistant.components.notify import (
    PLATFORM_SCHEMA,
    BaseNotificationService,
)
from homeassistant.const import CONF_NAME
import homeassistant.helpers.config_validation as cv

_LOGGER = logging.getLogger(__name__)

OVH_IMPORT_OK = True
try:
    import ovh  # type: ignore
    from ovh.exceptions import APIError  # type: ignore
except Exception:
    OVH_IMPORT_OK = False
    ovh = None  # type: ignore
    APIError = Exception  # type: ignore

CONF_ENDPOINT: Final = "endpoint"
CONF_AK: Final = "application_key"
CONF_AS: Final = "application_secret"
CONF_CK: Final = "consumer_key"
CONF_SERVICE_NAME: Final = "service_name"
CONF_SENDER: Final = "sender"
CONF_DEFAULT_RECIPIENTS: Final = "default_recipients"
CONF_NOSTOP: Final = "nostop"
CONF_VALIDITY: Final = "validity_period"

DEFAULT_NAME = "ovh_sms"
DEFAULT_VALIDITY = 2880

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): cv.string,
        vol.Required(CONF_ENDPOINT): vol.In(
            [
                "ovh-eu",
                "ovh-us",
                "ovh-ca",
                "soyoustart-eu",
                "soyoustart-ca",
                "kimsufi-eu",
                "kimsufi-ca",
            ]
        ),
        vol.Required(CONF_AK): cv.string,
        vol.Required(CONF_AS): cv.string,
        vol.Required(CONF_CK): cv.string,
        vol.Required(CONF_SERVICE_NAME): cv.string,
        vol.Optional(CONF_SENDER): cv.string,
        vol.Optional(CONF_DEFAULT_RECIPIENTS, default=[]): vol.All(
            cv.ensure_list, [cv.string]
        ),
        vol.Optional(CONF_NOSTOP, default=False): cv.boolean,
        vol.Optional(CONF_VALIDITY, default=DEFAULT_VALIDITY): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=2880)
        ),
    }
)


async def async_get_service(hass, config, discovery_info=None):
    if not OVH_IMPORT_OK:
        _LOGGER.error("python-ovh is not available; check manifest and installation")
        return None

    # Build client off the loop; disable config file loading
    client = await hass.async_add_executor_job(
        lambda: ovh.Client(
            endpoint=config[CONF_ENDPOINT],
            application_key=config[CONF_AK],
            application_secret=config[CONF_AS],
            consumer_key=config[CONF_CK],
            config_file=None,
        )
    )

    cfg_service = (config[CONF_SERVICE_NAME] or "").strip()
    effective_service = cfg_service

    try:
        services = await hass.async_add_executor_job(partial(client.get, "/sms"))
        _LOGGER.warning(
            "ovh_sms: configured service_name=%r; visible services=%s",
            cfg_service,
            ", ".join(services) or "(none)",
        )
        if cfg_service not in services:
            if len(services) == 1:
                effective_service = services[0]
                _LOGGER.warning(
                    "ovh_sms: configured service_name %r not found; auto-using %r",
                    cfg_service,
                    effective_service,
                )
            else:
                _LOGGER.error(
                    "OVH SMS service %r not found for endpoint %s. Visible services: %s",
                    cfg_service,
                    config[CONF_ENDPOINT],
                    ", ".join(services) or "(none)",
                )
    except Exception as err:
        _LOGGER.warning("Could not list /sms to verify service: %s", err)

    _LOGGER.warning("ovh_sms: using service_name=%r", effective_service)

    return OvhSmsNotificationService(
        client=client,
        service_name=effective_service,  # <- store permanently
        sender=config.get(CONF_SENDER),
        default_recipients=config.get(CONF_DEFAULT_RECIPIENTS, []),
        nostop=config.get(CONF_NOSTOP, False),
        validity=config.get(CONF_VALIDITY, DEFAULT_VALIDITY),
        name=config.get(CONF_NAME, DEFAULT_NAME),
    )


class OvhSmsNotificationService(BaseNotificationService):
    def __init__(
        self,
        *,
        client: "ovh.Client",
        service_name: str,
        sender: str | None,
        default_recipients: list[str],
        nostop: bool,
        validity: int,
        name: str,
    ) -> None:
        self._client = client
        self._service_name = service_name
        self._effective_service = service_name  # hard-fix: immutable id for path
        self._sender = sender
        self._default_recipients = default_recipients
        self._nostop = nostop
        self._validity = validity
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def send_message(self, message: str = "", **kwargs: Any) -> None:
        # Loud log about names and ids
        _LOGGER.warning(
            "ovh_sms: entity=%r service_name=%r effective_service=%r",
            self._name,
            self._service_name,
            self._effective_service,
        )

        if not message:
            _LOGGER.debug("Ignoring empty message")
            return

        targets = kwargs.get("target") or kwargs.get("targets") or self._default_recipients
        if isinstance(targets, str):
            targets = [targets]
        if not targets:
            _LOGGER.error("No recipients provided (target) and no default_recipients configured")
            return

        payload: dict[str, Any] = {
            "message": message,
            "receivers": targets,
            "validityPeriod": self._validity,
            "noStopClause": bool(self._nostop),
        }
        if self._sender:
            payload["sender"] = self._sender

        # Hard-fix: always use the immutable effective service id for the path
        path_service = self._effective_service
        path = f"/sms/{path_service}/jobs"
        try:
            _LOGGER.debug("POST %s payload=%s", path, payload)
            self._client.post(path, **payload)
            _LOGGER.info("OVH SMS sent to %s", ",".join(targets))
        except APIError as api_err:
            _LOGGER.error(
                "OVH API error while sending SMS: %s | endpoint=%s path=%s",
                getattr(api_err, "msg", api_err),
                getattr(self._client, "_endpoint", "?"),
                path,
            )
        except Exception as err:
            _LOGGER.exception("Unexpected error while sending OVH SMS: %s", err)
