import json
from fileinput import filename

# Imports a MQTT client
import paho.mqtt.client as mqtt

class base_mqtt:
    """
    This class is used to set up (and in the end exit) the base MQTT
    connection together with the method to send the actual payload.
    """

    def __init__(self):
        """
        Initializes the MQTT connection and starts the client.
        """
        # MQTT connection and client
        broker_address = "192.168.0.21"
        port = 1883
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_publish = self.on_publish
        self.client.on_message = self.on_message
        self.client.username_pw_set("user", "pwd")
        self.client.connect(broker_address, port)

    def on_connect(self, client, userdata, flags, rc):
        """
        Runs when connecting to MQTT and returns a status.
        """
        if rc == 0:
            self.client.subscribe("Turtlebot0/#")
          #  print("Connected to MQTT Broker!")
        else:
            pass
          #  print("Failed to connect, return code %d\n", rc)

    def on_publish(self, client, userdata, mid):
        """
        Runs after successful publishing.
        """
        #print("Data Published")

    def on_message(self, client, userdata, msg):
        """
        Runs after successful receival.
        """
       # print("Data Received")

    def mqtt_exit(self):
        """
        Stops the MQTT client and closes the MQTT connection.
        """
        self.client.loop_stop()
        self.client.disconnect()


class brickl_mqtt(base_mqtt):
    """
    This class is used to set up the custom brickl MQTT connection
    and actually send payload with the corresponding method.
    """

    def __init__(self,file):
        super().__init__()
        self.client.loop_start()
        self.file = file+".jsonl"

    def send(self, payload, topic):
        """
        Sends the payload to the MQTT server's indicated topic. If the store
        flag is set accordingly, it also sends the data to InfluxDB.
        """
        self.write_to_file(json.dumps(payload))
        # Defines the MQTT topic
        topic = "Turtlebot0/" + topic
        # Sends the payload as JSON to the MQTT topic
        result = self.client.publish(topic, json.dumps(payload))
        # If sending was unsuccessful
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            pass
            # print(f"Publish failed with error code: {result.rc}")
        # If sending was successful
        else:
            pass
          #  print(f"Data published to topic: {topic}")

    def write_to_file(self, message):
        f = open(self.file,"a")
        f.write(str(message) + "\n")