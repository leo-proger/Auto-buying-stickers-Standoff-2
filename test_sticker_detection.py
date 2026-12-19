import cv2
import numpy as np
from PIL import ImageGrab

import Config


def test_sticker_detection(sticker_count: int) -> None:
	bbox = Config.STICKER_BBOX[sticker_count]
	window_name = f'{sticker_count} стикер(а)'

	while True:
		screen = np.array(ImageGrab.grab(bbox=bbox))
		edges = cv2.Canny(screen, 500, 200)
		cv2.imshow(window_name, edges)

		key = cv2.waitKey(30)
		if key == 27 or cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1:
			break

	cv2.destroyAllWindows()


if __name__ == '__main__':
	sticker_count = int(input("Введите количество наклеек >>> "))
	test_sticker_detection(sticker_count)
