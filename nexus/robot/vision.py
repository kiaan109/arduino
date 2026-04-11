"""
Vision System — Camera + Object Detection for the NEXUS robot.

Uses OpenCV for capture and optionally YOLO/MobileNet for object detection.
Also supports Pi Camera Module 3 natively.
"""

import asyncio
import base64
from typing import Optional, List, Dict


class VisionSystem:
    """
    Camera-based perception system.
    Captures frames, detects objects, and describes scenes.
    """

    def __init__(self, camera_index: int = 0, width: int = 640, height: int = 480):
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self._cap = None
        self._detector = None
        self.is_running = False
        self._last_frame = None

    async def start(self):
        """Initialize camera capture."""
        try:
            import cv2
            self._cap = cv2.VideoCapture(self.camera_index)
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            if not self._cap.isOpened():
                raise RuntimeError("Camera not accessible")

            self.is_running = True
            # Start capture loop
            asyncio.create_task(self._capture_loop())

            # Try to load YOLO detector
            await self._init_detector()
        except ImportError:
            raise RuntimeError("OpenCV not installed: pip install opencv-python")

    async def _init_detector(self):
        """Try to initialize YOLO object detector."""
        try:
            import cv2
            # Use OpenCV's built-in DNN with MobileNet SSD (lightweight)
            # Download: https://github.com/chuanqi305/MobileNet-SSD
            model_path = "./data/models/MobileNetSSD_deploy.caffemodel"
            proto_path = "./data/models/MobileNetSSD_deploy.prototxt"
            import os
            if os.path.exists(model_path) and os.path.exists(proto_path):
                self._detector = cv2.dnn.readNetFromCaffe(proto_path, model_path)
        except Exception:
            self._detector = None

    async def _capture_loop(self):
        """Continuously capture frames."""
        import cv2
        while self.is_running and self._cap:
            try:
                ret, frame = self._cap.read()
                if ret:
                    self._last_frame = frame
                await asyncio.sleep(0.033)  # ~30fps
            except Exception:
                await asyncio.sleep(0.1)

    async def describe_scene(self) -> Optional[str]:
        """Return a text description of what the camera sees."""
        if self._last_frame is None:
            return None

        objects = await self._detect_objects()
        if objects:
            return f"I can see: {', '.join(objects)}"
        return "Camera active, no specific objects detected"

    async def _detect_objects(self) -> List[str]:
        """Run object detection on current frame."""
        if self._detector is None or self._last_frame is None:
            return []

        try:
            import cv2
            import numpy as np

            CLASSES = [
                "background", "aeroplane", "bicycle", "bird", "boat",
                "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
                "dog", "horse", "motorbike", "person", "pottedplant",
                "sheep", "sofa", "train", "tvmonitor",
            ]

            frame = self._last_frame
            blob = cv2.dnn.blobFromImage(
                cv2.resize(frame, (300, 300)), 0.007843, (300, 300), 127.5
            )
            self._detector.setInput(blob)
            detections = self._detector.forward()

            detected = []
            for i in range(detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                if confidence > 0.5:
                    idx = int(detections[0, 0, i, 1])
                    if idx < len(CLASSES):
                        detected.append(f"{CLASSES[idx]} ({confidence:.0%})")
            return detected
        except Exception:
            return []

    async def capture_image_b64(self) -> Optional[str]:
        """Capture current frame as base64 JPEG."""
        if self._last_frame is None:
            return None
        try:
            import cv2
            _, buf = cv2.imencode(".jpg", self._last_frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            return base64.b64encode(buf.tobytes()).decode()
        except Exception:
            return None

    async def stop(self):
        self.is_running = False
        if self._cap:
            try:
                self._cap.release()
            except Exception:
                pass
