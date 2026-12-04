from appium import webdriver
from appium.options.android import UiAutomator2Options

from config import (
    APPIUM_SERVER,
    WHATSAPP_PACKAGE,
    WHATSAPP_ACTIVITY,
    APPIUM_NEW_COMMAND_TIMEOUT,
)


class DeviceSession:

    def __init__(
        self,
        device_id,
        system_port
    ):
        self.device_id = device_id
        self.system_port = system_port
        self.driver = None

    @property
    def conectado(self):
        return self.driver is not None

    def conectar(self):

        if self.driver is not None:
            return True

        options = UiAutomator2Options()

        options.platform_name = "Android"
        options.automation_name = "uiautomator2"

        options.app_package = WHATSAPP_PACKAGE
        options.app_activity = WHATSAPP_ACTIVITY

        options.no_reset = True
        options.full_reset = False

        options.device_name = self.device_id
        options.udid = self.device_id

        options.new_command_timeout = (
            APPIUM_NEW_COMMAND_TIMEOUT
        )

        options.set_capability(
            "appium:ignoreHiddenApiPolicyError",
            True
        )

        options.set_capability(
            "appium:systemPort",
            self.system_port
        )

        options.set_capability(
            "appium:uiautomator2ServerInstallTimeout",
            120000
        )

        self.driver = webdriver.Remote(
            APPIUM_SERVER,
            options=options
        )

        return True

    def asegurar_conexion(self):

        if self.driver is None:
            return self.conectar()

        try:
            self.driver.current_package
            return True

        except Exception:

            self.driver = None

            return False

    def cerrar(self):

        if self.driver is None:
            return

        try:
            self.driver.quit()

        except Exception:
            pass

        finally:
            self.driver = None