#!/usr/bin/python

from lennoxs30api.s30exception import S30Exception
from lennoxs30api import LennoxCloudApiVersion, lennox_system, lennox_zone, s30api_async

import time
import logging
import os
import sys
import asyncio
import getpass

###### ENIVRONMENT SETUP #####################
# Directory to stash the log file in. It is git ignored as the log holds account data.
LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".log")
os.makedirs(LOG_PATH, mode=0o700, exist_ok=True)


logFormatter = logging.Formatter("%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s")
rootLogger = logging.getLogger()
rootLogger.setLevel(level=logging.DEBUG)

fileHandler = logging.FileHandler("{0}/{1}.txt".format(LOG_PATH, "log"))
fileHandler.setFormatter(logFormatter)
fileHandler.setLevel(logging.DEBUG)
rootLogger.addHandler(fileHandler)
consoleHandler = logging.StreamHandler()
consoleHandler.setFormatter(logFormatter)
consoleHandler.setLevel(logging.DEBUG)
rootLogger.addHandler(consoleHandler)


# This task gets messages from Cloud and processes them
async def cloud_message_pump_task(s30api: s30api_async) -> None:
    try:
        # Login and establish connection
        await s30api.serverConnect()
        # For each S30 found, initiate the data subscriptions.
        for lsystem in s30api.system_list:
            await s30api.subscribe(lsystem)
    # Catch errors and exit this task.
    except S30Exception as e:
        print("Failed to connect error " + str(e))
        return
    while True:
        # Checks for new messages and processes them which may update the state of zones, etc.
        try:
            print("Message Pump Awake")
            await s30api.messagePump()
        # Intermittent errors due to Lennox servers, etc, may occur, log and keep pumping.
        except S30Exception as e:
            print("Message pump error " + str(e))
        await asyncio.sleep(15)


# This task periodically polls the API for data and prints it.  These calls are just accessing local state, that
# may get updated by the message pump task.  You could also set up a callback on a Zone or System and get notified when the
# entity changes - perhaps in another example!
async def api_poller_task(s30api):
    while True:
        print("Poller Awake")
        try:
            for lsystem in s30api.system_list:
                print(f"Outdoor - Temp [{lsystem.outdoorTemperature}]")
                for zone in lsystem.zone_list:
                    if zone.getTemperature() != None:
                        message = f"[{zone.name}] Temp [{zone.getTemperature()}] Humidity [{zone.getHumidity()}]"
                        message += (
                            f" SystemMode [{zone.getSystemMode()}] FanMode [{zone.getFanMode()}] HumidityMode [{zone.getHumidityMode()}] "
                        )
                        message += f"Cool Setpoint [z{zone.getCoolSP()}] Heat Setpoint [{zone.getHeatSP()}]"
                        print(message)
        except Exception as e:
            print("Exception " + str(e))
        await asyncio.sleep(15)


# I found this example of how to read from the command prompt async.
# https://stackoverflow.com/questions/35223896/listen-to-keypress-with-asyncio
import functools


class Prompt:
    def __init__(self, loop=None):
        self.loop = loop or asyncio.get_running_loop()
        self.q = asyncio.Queue()
        self.loop.add_reader(sys.stdin, self.got_input)

    def got_input(self):
        self.q.put_nowait(sys.stdin.readline())

    async def __call__(self, msg, end="\n", flush=False):
        print(msg, end=end, flush=flush)
        return (await self.q.get()).rstrip("\n")


# This task gets input from the command prompt and executes task.
async def command_reader_task(s30api):
    # Created here, inside the running event loop, rather than at import time
    prompt = Prompt()
    raw_input = functools.partial(prompt, end="", flush=True)
    while True:
        try:
            input = await raw_input("enter cmd:")
            splits = input.split(" ")
            res = splits[0]
            print("Result [" + res + "]")
            # By default we'll use Zone_1 on the first S30 found
            zone: lennox_zone = None
            if s30api.system_list:
                system: lennox_system = s30api.system_list[0]
                zone = system.getZone(0)
            # Zone configuration usually arrives within 5-10 seconds.  In a real program you may wait for it to come in
            # before really starting up.
            if zone is None:
                print("zone configuration not received, command ignored")
                continue
            if res in ("cool", "off", "heat"):
                print("Set HVAC Mode [" + res + "]")
                cmdres = await zone.setHVACMode(res)
                print("Command Result [" + str(cmdres) + "]")
            elif res in ("circulate", "auto", "on"):
                print("Set Fan Mode [" + res + "]")
                cmdres = await zone.setFanMode(res)
                print("Command Result [" + str(cmdres) + "]")
            elif res == "csp":
                par = splits[1]
                print("Cool Setpoint [" + par + "]")
                cmdres = await zone.perform_setpoint(r_csp=int(par))
                print("Command Result [" + str(cmdres) + "]")
            elif res == "hsp":
                par = splits[1]
                print("Heat Setpoint [" + par + "]")
                cmdres = await zone.perform_setpoint(r_hsp=int(par))
                print("Command Result [" + str(cmdres) + "]")
            else:
                print("Unknown command [" + res + "]")
        except Exception as e:
            print("Exception " + str(e))


async def multiple_tasks(s30api):
    input_coroutines = [
        cloud_message_pump_task(s30api),
        api_poller_task(s30api),
        command_reader_task(s30api),
    ]
    res = await asyncio.gather(*input_coroutines, return_exceptions=True)
    return res


def main():
    email_address = input("Lennox account email: ").strip()
    password = getpass.getpass("Lennox account password: ")
    app_id = input("Application id (blank to use the library default): ").strip() or None
    s30api = s30api_async.cloud(
        email_address,
        password,
        cloud_api_version=LennoxCloudApiVersion.V2,
        app_id=app_id,
        pii_message_logs=False,
    )
    asyncio.run(multiple_tasks(s30api))


if __name__ == "__main__":
    main()
