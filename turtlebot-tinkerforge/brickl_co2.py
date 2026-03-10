# Import base class for all bricklets
from tinkerforge.bricklet_co2_v2 import BrickletCO2V2

from brickl_base import brickl_base
from brickl_oled import brickl_oled

# Import specific bricklet
class brickl_co2(brickl_base):
    """
    This class represents a bricklet that can measure the distance with
    infrared. When something is closer than 150cm it detects (it works
    up to 20cm).

    Args:
    brickl_UID (str): Unique identifier for the bricklet
    brickl_loc (str): Station where the bricklet is used [left, right, hygiene]
    brickl_mqtt (custom): Custom MQTT connection object
    ipcon (custom): Tinkerforge connection object
    """

    def __init__(self, brickl_UID, brickl_loc, brickl_mqtt, ipcon, pose_bridge):
        # Initializes the specific bricklet together with its type
        brickl_name = "co02"
        self.c02 = BrickletCO2V2(brickl_UID, ipcon)
        self.ipcon = ipcon
        # Initializes the base bricklet:
        #    * Stores all attributes
        #    * Exposes all attributes via a method
        super().__init__(brickl_name, brickl_UID, brickl_loc, brickl_mqtt, pose_bridge)
        # Activates the bricklet and its callback register
        self.run()

    def run(self):
        """
        This function contains all code the bricklet runs after its activation.
        It also contains the callback register (i.e., the bricklet continuously
        listening to any state changes).
        """
        # Listens to any state changes to then execute the method below
        self.c02.register_callback(self.c02.CALLBACK_ALL_VALUES,
                self.cb_all_values)
        # Configurates the brickl:
        self.c02.set_all_values_callback_configuration(1000, False)

    def cb_all_values(self, co2_concentration, temperature, humidity):
        # Retrieves all bricklet attributes
        message = self.get_all_attributes()
        # Defines the measured distance that is sent (in cm)
        message["co2"] = co2_concentration
        message["temp"] = temperature / 100.0
        message["humidity"] = humidity / 100.0
        # Sends all information through the custom MQTT class
        # self.brickl_mqtt.send(message, self.mqtt_topic)
        self.brickl_mqtt.write_to_file(message)
        oled = brickl_oled("2fmR", "turtlebot0", self.brickl_mqtt, self.ipcon, self.pose_bridge)
        oled.write_text(5, 0, "CO2: " + str(co2_concentration))
        oled.write_text(7, 0, "Area: " + self.area)
