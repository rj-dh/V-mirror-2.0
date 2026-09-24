import cv2
import numpy as np
from pathlib import Path

class TryOnEngine:
    def __init__(self):
        self.shirts_folder = Path(__file__).parent / 'static' / 'shirts'
        self.cloth_defs = {
            'shirt1': {'label': 'Blue Shirt', 'filename': 'shirt1.png'},
            'shirt2': {'label': 'White Shirt', 'filename': 'shirt2.png'},
            'hoodie': {'label': 'Hoodie', 'filename': 'hoodie.png'},
            'jacket': {'label': 'Jacket', 'filename': 'jacket.png'},
            'kurti': {'label': 'Kurti', 'filename': 'kurti.png'},
        }
        self.images = self._load_clothes()

    def _load_clothes(self):
        images = {}
        for key, info in self.cloth_defs.items():
            path = self.shirts_folder / info['filename']
            image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
            if image is None:
                raise FileNotFoundError(f'Cloth image not found: {path}')
            images[key] = image
        return images

    def list_clothes(self):
        return [
            {
                'id': key,
                'label': info['label'],
                'filename': info['filename'],
            }
            for key, info in self.cloth_defs.items()
        ]

    def apply_tryon(self, frame, cloth_key, pose):
        if cloth_key not in self.images or 'left_shoulder' not in pose or 'right_shoulder' not in pose:
            return frame

        cloth = self.images[cloth_key]
        left = np.array(pose['left_shoulder'], dtype=np.float32)
        right = np.array(pose['right_shoulder'], dtype=np.float32)
        shoulder_center = ((left + right) / 2).astype(int)
        shoulder_dist = np.linalg.norm(right - left)
        shoulder_angle = np.degrees(np.arctan2(right[1] - left[1], right[0] - left[0]))

        cloth_h, cloth_w = cloth.shape[:2]
        scale = max(0.5, min(2.2, (shoulder_dist / max(cloth_w, 1)) * 1.6))
        target_w = int(cloth_w * scale)
        target_h = int(cloth_h * scale)

        resized = cv2.resize(cloth, (target_w, target_h), interpolation=cv2.INTER_AREA)
        transformation = cv2.getRotationMatrix2D((target_w / 2, target_h / 2), shoulder_angle, 1.0)
        rotated = cv2.warpAffine(resized, transformation, (target_w, target_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0,0,0,0))

        top_left_x = int(shoulder_center[0] - target_w / 2)
        top_left_y = int(shoulder_center[1] - target_h * 0.28)

        return self._blend_image(frame, rotated, top_left_x, top_left_y)

    def _blend_image(self, background, overlay, x, y):
        b_h, b_w = background.shape[:2]
        o_h, o_w = overlay.shape[:2]

        if x >= b_w or y >= b_h or x + o_w <= 0 or y + o_h <= 0:
            return background

        overlay_rgb = overlay[..., :3].astype(np.uint8)
        alpha_mask = overlay[..., 3:].astype(np.float32) / 255.0

        x_start = max(x, 0)
        y_start = max(y, 0)
        x_end = min(x + o_w, b_w)
        y_end = min(y + o_h, b_h)

        overlay_x_start = x_start - x
        overlay_y_start = y_start - y
        overlay_x_end = overlay_x_start + (x_end - x_start)
        overlay_y_end = overlay_y_start + (y_end - y_start)

        background_section = background[y_start:y_end, x_start:x_end].astype(np.float32)
        overlay_section = overlay_rgb[overlay_y_start:overlay_y_end, overlay_x_start:overlay_x_end].astype(np.float32)
        alpha_section = alpha_mask[overlay_y_start:overlay_y_end, overlay_x_start:overlay_x_end]

        combined = background_section * (1 - alpha_section) + overlay_section * alpha_section
        background[y_start:y_end, x_start:x_end] = combined.astype(np.uint8)
        return background
