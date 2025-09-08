import asyncio
import websockets
import json

# Словарь для хранения подключенных устройств и их WebSocket-соединений
connected_devices = {}

async def handle_device(websocket, path):
    """
    Обрабатывает подключение Android-приложения.
    """
    try:
        # Приложение при подключении первым делом отправляет свой TG ID
        message = await websocket.recv()
        data = json.loads(message)
        tg_id = data.get("tg_id")
        
        if tg_id:
            # Сохраняем соединение по ID пользователя Telegram
            connected_devices[tg_id] = websocket
            print(f"[УСТРОЙСТВО] Подключено для пользователя {tg_id}")
            
            # Ждем дальнейших сообщений от устройства (можно использовать для статусов)
            async for message in websocket:
                print(f"[УСТРОЙСТВО {tg_id}] -> {message}")
    except websockets.exceptions.ConnectionClosed:
        print(f"[УСТРОЙСТВО] Соединение для {tg_id} разорвано")
        connected_devices.pop(tg_id, None)

async def handle_bot(websocket, path):
    """
    Обрабатывает подключение Telegram-бота.
    Бот будет отправлять команды для устройства.
    """
    try:
        # Бот тоже должен представиться (например, отправить {"type": "bot"})
        auth_message = await websocket.recv()
        auth_data = json.loads(auth_message)
        
        if auth_data.get("type") == "bot":
            tg_id = auth_data.get("tg_id")
            print(f"[БОТ] Подключен для управления пользователем {tg_id}")
            
            # Ждем команд от бота и пересылаем их на устройство
            async for message in websocket:
                print(f"[БОТ] Получена команда: {message}")
                # Находим устройство по ID и пересылаем команду
                device_socket = connected_devices.get(tg_id)
                if device_socket:
                    await device_socket.send(message)
                    print(f"[БОТ] Команда отправлена на устройство {tg_id}")
                else:
                    print(f"[БОТ] Устройство пользователя {tg_id} не найдено!")
                    # Можно отправить сообщение обратно боту об ошибке
                    error_msg = json.dumps({"error": "device_offline"})
                    await websocket.send(error_msg)
    except websockets.exceptions.ConnectionClosed:
        print("[БОТ] Соединение разорвано")

# Запускаем сервер на двух портах (для примера)
# Устройства подключаются к порту 8765
start_server_devices = websockets.serve(handle_device, "0.0.0.0", 8765)
# Боты подключаются к порту 8766
start_server_bots = websockets.serve(handle_bot, "0.0.0.0", 8766)

print("WebSocket сервер запущен...")
asyncio.get_event_loop().run_until_complete(start_server_devices)
asyncio.get_event_loop().run_until_complete(start_server_bots)
asyncio.get_event_loop().run_forever()
