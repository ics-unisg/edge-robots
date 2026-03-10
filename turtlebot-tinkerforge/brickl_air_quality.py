# Import base class for all bricklets
from brickl_base import brickl_base

# Import specific bricklet
from tinkerforge.bricklet_air_quality import BrickletAirQuality
from brickl_oled import brickl_oled

class brickl_air_quality(brickl_base):
    """
    This class represents a bricklet that measures various air quality
    indicators.

    Args:
    brickl_UID (str): Unique identifier for the bricklet
    brickl_loc (str): Station where the bricklet is used [left, right, hygiene]
    brickl_mqtt (custom): Custom MQTT connection object
    ipcon (custom): Tinkerforge connection object
    """

    def __init__(self, brickl_UID, brickl_loc, brickl_mqtt, ipcon, pose_bridge):
        # Initializes the specific bricklet together with its type
        brickl_name = "air_quality"
        self.ipcon = ipcon
        self.aq = BrickletAirQuality(brickl_UID, ipcon)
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
        self.aq.register_callback(self.aq.CALLBACK_ALL_VALUES,
                                  self.cb_all_values)
        # Configurates the brickl:
        #    * Period 1s
        self.aq.set_all_values_callback_configuration(1000, False)

    def cb_all_values(self, iaq_index, iaq_index_accuracy, temperature,
                      humidity, air_pressure):
        """
        This function contains all code the bricklet runs upon registering a
        callback.
        """
        # Retrieves all bricklet attributes
        message = self.get_all_attributes()
        # Defines all air quality measurements that are sent
        message["iaq_index"] = iaq_index
        message["iaq_index_accuracy_unreliable"] = 0
        message["iaq_index_accuracy_low"] = 0
        message["iaq_index_accuracy_medium"] = 0
        message["iaq_index_accuracy_high"] = 0
        if iaq_index_accuracy == BrickletAirQuality.ACCURACY_UNRELIABLE:
            message["iaq_index_accuracy"] = "Unreliable"
            message["iaq_index_accuracy_unreliable"] = 1
        elif iaq_index_accuracy == BrickletAirQuality.ACCURACY_LOW:
            message["iaq_index_accuracy"] = "Low"
            message["iaq_index_accuracy_low"] = 1
        elif iaq_index_accuracy == BrickletAirQuality.ACCURACY_MEDIUM:
            message["iaq_index_accuracy"] = "Medium"
            message["iaq_index_accuracy_medium"] = 1
        elif iaq_index_accuracy == BrickletAirQuality.ACCURACY_HIGH:
            message["iaq_index_accuracy"] = "High"
            message["iaq_index_accuracy_high"] = 1
        message["temperature"] = temperature/100.0
        message["humidity"] = humidity/100.0
        message["air_pressure"] = air_pressure/100.0
        # Sends all information through the custom MQTT class
        #self.brickl_mqtt.send(message, self.mqtt_topic)
        self.brickl_mqtt.write_to_file(message)
        oled = brickl_oled("2fmR", "turtlebot0", self.brickl_mqtt, self.ipcon, self.pose_bridge)
        oled.write_text(1,0,"T: " + str(temperature/100.0))
        oled.write_text(2, 0, "H: " + str(humidity/100.0))
        oled.write_text(3, 0, "P: " + str(air_pressure/100.0))
        oled.write_text(7, 0, "Area: " + self.area)

