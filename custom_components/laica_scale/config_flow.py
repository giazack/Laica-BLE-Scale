"""Config flow for Laica BLE Scale."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback

from .const import DOMAIN


class LaicaScaleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Laica BLE Scale."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Handle initial step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(
                title=user_input.get("name", "Laica Scale"),
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional("name", default="Laica Scale"): str,
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return LaicaScaleOptionsFlow()


class LaicaScaleOptionsFlow(config_entries.OptionsFlow):
    """Handle options."""

    async def async_step_init(self, user_input=None):
        """No options to configure - profiles are in configuration.yaml."""
        return self.async_abort(reason="no_options")
