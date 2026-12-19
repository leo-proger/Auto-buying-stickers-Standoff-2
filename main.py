import asyncio
from typing import Tuple, Optional

import cv2
import mss
import numpy as np
import pyautogui
import win32api
import win32con

import Config


class ImageProcessor:
    """Управляет обработкой изображения"""

    @staticmethod
    def process_edges(image: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
        return cv2.Canny(gray, 500, 200)


class MouseController:
    """Управляет всеми операциями, связанными с мышью"""

    def __init__(self):
        self.mouse_lock = asyncio.Lock()

    async def buy_lot(self, buy_lot_y: int) -> None:
        """Покупает лот"""
        async with self.mouse_lock:
            win32api.SetCursorPos((Config.LOT_BUY_BUTTON_X, buy_lot_y))
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN | win32con.MOUSEEVENTF_LEFTUP, 0, 0)
            win32api.SetCursorPos(Config.BUY_BUTTON_COORDINATES)
            await asyncio.sleep(0.04)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN | win32con.MOUSEEVENTF_LEFTUP, 0, 0)

    async def periodic_double_click(self) -> None:
        """Периодически обновляет список лотов"""
        while True:
            await asyncio.sleep(Config.UPDATE_LOTS_BUTTON_INTERVAL)

            async with self.mouse_lock:
                pyautogui.doubleClick(*Config.UPDATE_LOTS_BUTTON_COORDINATES, interval=0.03)


class ScreenCapture:
    """Управляет захватом изображения"""

    def __init__(self):
        self.sct = mss.MSS()

    async def capture_screen(self, bbox: Tuple[int, int, int, int]) -> np.ndarray:
        """Захватывает часть экрана по координатам в bbox"""
        monitor = {
            "left": bbox[0],
            "top": bbox[1],
            "width": bbox[2] - bbox[0],
            "height": bbox[3] - bbox[1]
        }
        return np.array(self.sct.grab(monitor))


class StickerBot:
    """Основной класс, запускающий все процессы"""

    def __init__(self, sticker_count: Optional[int] = None):
        self.sticker_count = sticker_count

        self.stop_event = asyncio.Event()
        self.buy_lock = asyncio.Lock()

        self.image_processor = ImageProcessor()
        self.mouse_controller = MouseController()
        self.screen_capture = ScreenCapture()

    async def buy_lot(self, buy_sticker_lot_y: int) -> None:
        async with self.buy_lock:
            await self.mouse_controller.buy_lot(buy_sticker_lot_y)
            self.stop_event.set()
            print("Куплено!")

    async def check_lot_edges(self, screen: np.ndarray, sticker_y_pos: int, buy_button_y_pos: int) -> None:
        """Если в области screen имеется определенное количество точек, то, вероятно, это наклейка"""
        sticker_top = sticker_y_pos + Config.STICKER_ROW_OFFSET
        sticker_bottom = sticker_top + Config.STICKER_ROW_HEIGHT
        borders = screen[sticker_top:sticker_bottom, 0:-1]
        edges = self.image_processor.process_edges(borders)

        if np.count_nonzero(edges) > Config.BUY_STICKER_THRESHOLD:
            await self.buy_lot(buy_button_y_pos)

    async def process_stickers(self) -> None:
        """Обрабатывает стикеры"""
        bbox = Config.STICKER_BBOX[self.sticker_count]
        buy_offset = Config.LOT_BUY_BUTTON_Y_OFFSET
        first_buy_y = 340 if buy_offset is None else bbox[1] + buy_offset
        sticker_bottom = Config.STICKER_ROW_OFFSET + Config.STICKER_ROW_HEIGHT

        while not self.stop_event.is_set():
            screen = await self.screen_capture.capture_screen(bbox)
            tasks = [
                self.check_lot_edges(screen, row_y, first_buy_y + row_y)
                for row_y in range(0, screen.shape[0] - sticker_bottom + 1, Config.LOT_ROW_HEIGHT)
            ]
            await asyncio.gather(*tasks)

    async def run(self) -> None:
        """Основной метод запускающий вызывающий все остальные методы в классе"""
        if self.sticker_count:
            print("Работаем...")
            periodic_task = asyncio.create_task(self.mouse_controller.periodic_double_click())
            await self.process_stickers()
            periodic_task.cancel()


async def main():
    try:
        sticker_count = int(input("Введите количество наклеек и нажмите Enter >>> "))
        if sticker_count not in Config.STICKER_BBOX:
            raise ValueError
    except ValueError:
        print("Некорректное количество наклеек")
        return

    bot = StickerBot(sticker_count)
    for remaining in range(3, 0, -1):
        print(f"Поиск наклеек начнётся через {remaining}…", flush=True)
        await asyncio.sleep(1)
    await bot.run()


if __name__ == "__main__":
    asyncio.run(main())
