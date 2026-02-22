# =======================
# Board: ESP32-C6 Zero
# Manufacturer: Waveshare
# Role: Publisher
# =======================

# =======================
# IMPORTS
# =======================

from machine import Pin, UART
from umqtt.simple import MQTTClient
import time
import network
import secrets

# =======================
# GENERAL CONFIG
# =======================
WIFI_SSID = secrets.WIFI_SSID
WIFI_PASSWORD = secrets.WIFI_PASSWORD

MQTT_BROKER = secrets.MQTT_BROKER
MQTT_CLIENT_ID = secrets.MQTT_CLIENT_ID
MQTT_TOPIC_SUB = secrets.MQTT_TOPIC_SUB
MQTT_TOPIC_PUB = secrets.MQTT_TOPIC_PUB
MQTT_TOPIC_TARGET = secrets.MQTT_TOPIC_TARGET
MQTT_PORT = 1883
MQTT_KEEPALIVE = 60

UART_TX = 16
UART_RX = 17
UART_BAUDRATE = 115200

# =======================
# INIT
# =======================
class UARTLogger:

    LEVELS = {
        "DEBUG": 0,
        "INFO": 1,
        "WARN": 2,
        "ERROR": 3
    }

    def __init__(self, uart, level="DEBUG"):
        self.uart = uart
        self.level = self.LEVELS[level]

    def _log(self, level_name, message):
        if self.LEVELS[level_name] >= self.level:
            timestamp = time.ticks_ms()
            formatted = "[{}] [{}] {}\r\n".format(
                timestamp, level_name, message)
            self.uart.write(formatted)

    def debug(self, msg): self._log("DEBUG", msg)
    def info(self, msg): self._log("INFO", msg)
    def warn(self, msg): self._log("WARN", msg)
    def error(self, msg): self._log("ERROR", msg)

def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)
    
    timeout = 15
    while not wlan.isconnected() and timeout > 0:
        time.sleep(1)
        timeout -= 1
        logger.debug("Waiting for WiFi...")

    if wlan.isconnected():
        ip = wlan.ifconfig()[0]
        logger.debug("IP: {}".format(wlan.ifconfig()))
        logger.info("WiFi connected. IP: {}".format(ip))
        return True
    else:
        logger.error("WiFi connection failed")
        return False

def mqtt_callback(topic, msg):
    logger.info("RX [{}]: {}".format(topic.decode(), msg.decode()))
    
def mqtt_connect():
    logger.info("Connecting to MQTT...")
    client = MQTTClient(MQTT_CLIENT_ID, MQTT_BROKER, port=MQTT_PORT, keepalive=MQTT_KEEPALIVE)
    client.set_callback(mqtt_callback)

    try:
        client.connect()
        logger.info("MQTT connected")
        client.subscribe(MQTT_TOPIC_SUB)
        logger.info("Subscribed to {}".format(MQTT_TOPIC_SUB))
        return client
    except Exception as e:
        logger.error("MQTT connect failed: {}".format(e))
        return None
    
uart = UART(1, baudrate=UART_BAUDRATE, tx=Pin(UART_TX), rx=Pin(UART_RX))
logger = UARTLogger(uart, level="DEBUG")

# =======================
# MAIN
# =======================

logger.info("System booting...")

if not wifi_connect():
    logger.error("Stopping due to WiFi failure")
    while True:
        time.sleep(5)

client = mqtt_connect()

if client is None:
    logger.error("Stopping due to MQTT failure")
    while True:
        time.sleep(5)
        
counter = 0

while True:
    try:
        client.check_msg()

        if counter % 5 == 0:
            msg = "Alive {}".format(counter)
            client.publish(MQTT_TOPIC_PUB, msg)
            logger.info("TX [{}]: {}".format(MQTT_TOPIC_PUB.decode(),msg))
            client.publish(MQTT_TOPIC_TARGET, "Check Check Check")
            logger.info("TX [{}]: Check Check Check".format(MQTT_TOPIC_TARGET.decode()))

        counter += 1
        time.sleep(1)

    except OSError:
        logger.warn("MQTT lost. Reconnecting...")
        try:
            client.connect()
            client.subscribe(MQTT_TOPIC_SUB)
            logger.info("Reconnected")
        except Exception as e:
            logger.error("Reconnect failed: {}".format(e))
            time.sleep(5)

    except Exception as e:
        logger.error("Unexpected error: {}".format(e))
        time.sleep(2)
