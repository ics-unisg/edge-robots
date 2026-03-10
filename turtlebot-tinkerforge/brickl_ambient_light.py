# Import base class for all bricklets
from brickl_base import brickl_base

# Import specific bricklet
from tinkerforge.bricklet_ambient_light_v3 import BrickletAmbientLightV3
from brickl_oled import brickl_oled

class brickl_ambient_light(brickl_base):
    """
    This class represents a bricklet that can measure the ambient light. It
    sends a message every period, unless the illuminance did not change
    since the last message.

    Args:
    brickl_UID (str): Unique identifier for the bricklet
    brickl_loc (str): Station where the bricklet is used [left, right, hygiene]
    brickl_mqtt (custom): Custom MQTT connection object
    ipcon (custom): Tinkerforge connection object
    """

    def __init__(self, brickl_UID, brickl_loc, brickl_mqtt, ipcon, pose_bridge):
        # Initializes the specific bricklet together with its type
        brickl_name = "ambient_light"
        self.al = BrickletAmbientLightV3(brickl_UID, ipcon)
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
        self.al.register_callback(self.al.CALLBACK_ILLUMINANCE,
                                  self.cb_illuminance)
        # Configurates the brickl:
        #    * Period 1s
        self.al.set_illuminance_callback_configuration(1000, False, "x", 0, 0)

    # Change this function
    def cb_illuminance(self, illuminance):
        """
        This function contains all code the bricklet runs upon registering a
        callback.
        """
        # Retrieves all bricklet attributes
        message = self.get_all_attributes()
        # Defines the measured illuminance that is sent
        message["illuminance"] = illuminance/100.0
        # Sends all information through the custom MQTT class
        #self.brickl_mqtt.send(message, self.mqtt_topic)
        self.brickl_mqtt.write_to_file(message)
        oled = brickl_oled("2fmR", "turtlebot0", self.brickl_mqtt, self.ipcon, self.pose_bridge)
        oled.write_text(4, 0, "I: " + str(illuminance/100.0))
        oled.write_text(7, 0, "Area: " + self.area)
