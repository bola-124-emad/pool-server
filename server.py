import asyncio
import json
import os
import random
import websockets

ROOMS = {}  # code -> [ws_player1, ws_player2]


def generate_code():
    while True:
        code = "".join(str(random.randint(0, 9)) for _ in range(6))
        if code not in ROOMS:
            return code


async def handler(ws):
    room_code = None
    player_num = None
    try:
        async for raw in ws:
            msg = json.loads(raw)
            action = msg.get("action")

            if action == "create":
                room_code = generate_code()
                ROOMS[room_code] = [ws]
                player_num = 1
                await ws.send(json.dumps({"type": "created", "code": room_code, "player": 1}))

            elif action == "join":
                code = str(msg.get("code", "")).strip()
                if code not in ROOMS:
                    await ws.send(json.dumps({"type": "error", "reason": "not_found"}))
                elif len(ROOMS[code]) >= 2:
                    await ws.send(json.dumps({"type": "error", "reason": "full"}))
                else:
                    room_code = code
                    ROOMS[code].append(ws)
                    player_num = 2
                    await ws.send(json.dumps({"type": "joined", "code": code, "player": 2}))
                    # إبلاغ اللاعبين ببدء المباراة
                    for client in ROOMS[code]:
                        await client.send(json.dumps({"type": "start"}))

            elif action == "shot" and room_code in ROOMS:
                # إرسال الضربة للخصم فقط
                for client in ROOMS[room_code]:
                    if client != ws:
                        await client.send(json.dumps({
                            "type": "opponent_shot",
                            "angle": msg["angle"],
                            "power": msg["power"]
                        }))
    except Exception:
        pass
    finally:
        if room_code and room_code in ROOMS:
            if ws in ROOMS[room_code]:
                ROOMS[room_code].remove(ws)
            for client in ROOMS[room_code]:
                try:
                    await client.send(json.dumps({"type": "opponent_left"}))
                except Exception:
                    pass
            if not ROOMS[room_code]:
                del ROOMS[room_code]


async def main():
    port = int(os.environ.get("PORT", 8765))
    print(f"Pool Server running on port {port}...")
    async with websockets.serve(handler, "0.0.0.0", port):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())