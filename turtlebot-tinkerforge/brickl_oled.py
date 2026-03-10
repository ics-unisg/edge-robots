# Import base class for all bricklets
from tinkerforge.bricklet_oled_128x64_v2 import BrickletOLED128x64V2

from brickl_base import brickl_base

class brickl_oled(brickl_base):
    """
    This class represents a bricklet that measures various air quality
    indicators.

    Args:
    brickl_UID (str): Unique identifier for the bricklet
    brickl_loc (str): Station where the bricklet is used [left, right, hygiene]
    brickl_mqtt (custom): Custom MQTT connection object
    ipcon (custom): Tinkerforge connection object
    """

    _instance = None  # Class-level reference to the single instance
    _initialized = False

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, brickl_UID, brickl_loc, brickl_mqtt, ipcon, pose_bridge):
        if not self._initialized:
            # Initializes the specific bricklet together with its type
            brickl_name = "oled"
            self.oled = BrickletOLED128x64V2(brickl_UID, ipcon)
            # Initializes the base bricklet:
            #    * Stores all attributes
            #    * Exposes all attributes via a method
            super().__init__(brickl_name, brickl_UID, brickl_loc, brickl_mqtt, pose_bridge)
            # Activates the bricklet and its callback register
            self.run()
            self._initialized = True

    def run(self):
        """
        This function contains all code the bricklet runs after its activation.
        It also contains the callback register (i.e., the bricklet continuously
        listening to any state changes).
        """
        # Listens to any state changes to then execute the method below

    def write_text(self, line, position, text):
        self.oled.write_line(line, position, text)

    def clear(self):
        self.oled.clear_display()
