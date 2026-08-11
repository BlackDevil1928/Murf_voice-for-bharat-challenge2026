import asyncio
import json
import os
import sys

from dotenv import load_dotenv
from livekit import api

load_dotenv(".env.local")


async def main():
    if len(sys.argv) < 3:
        print("Usage: python src/outbound.py <phone_number_to_call> <sip_trunk_id>")
        print("Example: python src/outbound.py +919876543210 ST_xxxxxxx")
        sys.exit(1)

    phone_number = sys.argv[1]
    sip_trunk_id = sys.argv[2]

    # Generate a random room name for the call
    room_name = f"outbound-call-{os.urandom(4).hex()}"

    lkapi = api.LiveKitAPI()
    try:
        print(
            f"Initiating outbound call to {phone_number} using trunk {sip_trunk_id}..."
        )

        # 1. Create a dedicated room for this call
        await lkapi.room.create_room(api.CreateRoomRequest(name=room_name))

        # 2. Dispatch the agent to the room, passing the phone number in metadata
        metadata = json.dumps(
            {"phone_number": phone_number, "sip_trunk_id": sip_trunk_id}
        )
        await lkapi.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name="my-agent", room=room_name, metadata=metadata
            )
        )
        print(
            f"Agent dispatched to room '{room_name}'. The agent will now initiate the SIP call."
        )
    except Exception as e:
        print(f"Failed to initiate call dispatch: {e}")
    finally:
        await lkapi.aclose()


if __name__ == "__main__":
    asyncio.run(main())
