import json
import time
from pathlib import Path

import win32api
import win32con
import win32gui


CONFIG_PATH = Path("config.json")
STICKER_COUNTS = range(1, 5)
STICKER_KEY = "STICKER_BBOX"
SETTINGS = {
    "1": (STICKER_KEY, "Область поиска наклеек"),
    "2": ("BUY_BUTTON_COORDINATES", "Кнопка подтверждения покупки лота"),
    "3": ("UPDATE_LOTS_BUTTON_COORDINATES", "Кнопка обновления лотов"),
}


def read_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def has_coordinates(value, size: int) -> bool:
    return (
        isinstance(value, list)
        and len(value) == size
        and all(type(coordinate) is int for coordinate in value)
    )


def has_area(value) -> bool:
    return has_coordinates(value, 4) and value[0] < value[2] and value[1] < value[3]


def status(configured: bool) -> str:
    return "(Настроено) " if configured else ""


def get_window_rect() -> tuple[int, int, int, int]:
    hwnd = win32gui.FindWindow(None, "LDPlayer")
    if not hwnd:
        raise RuntimeError("Окно LDPlayer не найдено!")
    return win32gui.GetWindowRect(hwnd)


def get_click(rect: tuple[int, int, int, int]) -> tuple[int, int]:
    input("Нажмите Enter, когда будете готовы >>> ")
    left, top, right, bottom = rect
    while True:
        if win32api.GetAsyncKeyState(win32con.VK_LBUTTON) < 0:
            x, y = win32api.GetCursorPos()
            if left <= x <= right and top <= y <= bottom:
                return x, y
            print("Клик должен быть в окне LDPlayer!")
            time.sleep(0.3)
        time.sleep(0.01)


def setup_sticker_area(config: dict) -> bool:
    areas = config.get(STICKER_KEY, {})
    if not isinstance(areas, dict):
        areas = {}

    while True:
        print("\nВыберите количество наклеек")
        for count in STICKER_COUNTS:
            print(f"{count}. {status(has_area(areas.get(str(count))))}Наклеек — {count}")
        print("0. Назад")

        choice = input("Ваш выбор >>> ").strip().lower()
        if choice in {"0", "q"}:
            return False
        if choice not in {"1", "2", "3", "4"}:
            print("Введите число от 1 до 4 или 0 для возврата.")
            continue

        rect = get_window_rect()
        print("Кликните в левый верхний угол области.")
        x1, y1 = get_click(rect)
        print(f"Первая точка зафиксирована: ({x1}, {y1}).")
        print("Кликните в правый нижний угол области.")
        x2, y2 = get_click(rect)
        area = [x1, y1, x2, y2]
        if not has_area(area):
            print("Правый нижний угол должен находиться правее и ниже первой точки.")
            continue
        areas[choice] = area
        config[STICKER_KEY] = areas
        return True


def main() -> None:
    try:
        while True:
            config = read_config()
            areas = config.get(STICKER_KEY)
            all_areas_set = isinstance(areas, dict) and all(
                has_area(areas.get(str(count))) for count in STICKER_COUNTS
            )

            print("\nВыберите, что настроить")
            for number, (key, title) in SETTINGS.items():
                configured = all_areas_set if key == STICKER_KEY else has_coordinates(config.get(key), 2)
                print(f"{number}. {status(configured)}{title}")
            print("0. Выход")

            choice = input("Ваш выбор >>> ").strip().lower()
            if choice in {"0", "q"}:
                return
            if choice not in SETTINGS:
                print("Введите номер пункта меню.")
                continue

            key, title = SETTINGS[choice]
            try:
                if key == STICKER_KEY:
                    if not setup_sticker_area(config):
                        continue
                else:
                    rect = get_window_rect()
                    print(f"Кликните по нужной кнопке в LDPlayer. {title}.")
                    if choice == "2":
                        print("Клик может подтвердить покупку скина, если хватает голды.")
                    config[key] = list(get_click(rect))

                CONFIG_PATH.write_text(
                    json.dumps(config, indent=4, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                print("Координаты сохранены в config.json.")
            except (OSError, RuntimeError, win32gui.error) as error:
                print(f"Ошибка: {error}")
    except (KeyboardInterrupt, EOFError):
        print("\nПрограмма завершена.")
    except (OSError, json.JSONDecodeError) as error:
        print(f"Не удалось прочитать config.json: {error}")


if __name__ == "__main__":
    main()
