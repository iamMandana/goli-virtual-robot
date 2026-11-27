import cv2
import numpy as np
import threading
import time
from collections import deque
from PyQt6.QtCore import QObject, pyqtSignal

class FaceTracker(QObject):
    face_detected = pyqtSignal(bool)
    frame_processed = pyqtSignal(np.ndarray, bool)
    
    def __init__(self):
        super().__init__()
        self.initialized = False
        self.last_face_state = False
        self.running = False
        
        # FPS tracking
        self.frame_count = 0
        self.last_fps_time = time.time()
        self.fps = 0
        
        # Use deque for better performance
        self.frame_queue = deque(maxlen=2)
        self.result_queue = deque(maxlen=2)
        
        # Try multiple initialization methods
        self._initialize_face_detection()

    def _initialize_face_detection(self):
        """Try multiple face detection methods in order of preference"""
        methods = [
            self._try_mediapipe,
            self._try_haar_cascade,
            self._try_dnn
        ]
        
        for method in methods:
            if method():
                print(f"✓ FaceTracker initialized using {method.__name__}")
                self._start_detection_thread()
                return
        
        print("✗ No face detection method available")
        self.initialized = False

    def _try_mediapipe(self):
        """Try to initialize MediaPipe"""
        try:
            import mediapipe as mp
            
            # Suppress MediaPipe warnings
            import os
            os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
            
            self.mp_face_detection = mp.solutions.face_detection
            self.face_detection = self.mp_face_detection.FaceDetection(
                model_selection=0,
                min_detection_confidence=0.5
            )
            self.detection_method = "mediapipe"
            self.initialized = True
            return True
            
        except Exception as e:
            print(f"MediaPipe failed: {e}")
            return False

    def _try_haar_cascade(self):
        """Fallback to Haar Cascade"""
        try:
            self.face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
            if self.face_cascade.empty():
                raise RuntimeError("Haar cascade file could not be loaded")
            self.detection_method = "haar"
            self.initialized = True
            return True
        except Exception as e:
            print(f"Haar Cascade failed: {e}")
            return False

    def _try_dnn(self):
        """Fallback to DNN-based face detection"""
        try:
            # Download these files if needed:
            # https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/opencv_face_detector_uint8.pb
            # https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/opencv_face_detector.pbtxt
            prototxt_path = "opencv_face_detector.pbtxt"
            model_path = "opencv_face_detector_uint8.pb"
            
            self.net = cv2.dnn.readNetFromTensorflow(model_path, prototxt_path)
            self.detection_method = "dnn"
            self.initialized = True
            return True
        except Exception as e:
            print(f"DNN failed: {e}")
            return False

    def _start_detection_thread(self):
        self.running = True
        self.detection_thread = threading.Thread(target=self._detection_worker, daemon=True)
        self.detection_thread.start()

    def _detection_worker(self):
        """Detection worker - processes only latest frame"""
        last_id = None
        while self.running:
            try:
                if self.frame_queue:
                    frame, frame_id = self.frame_queue[-1]
                    if frame_id == last_id:      # already processed this frame
                        time.sleep(0.005)
                        continue
                    last_id = frame_id
                    
                    # Process frame with current detection method
                    if self.detection_method == "mediapipe":
                        faces_detected, processed_frame = self._detect_mediapipe(frame)
                    elif self.detection_method == "haar":
                        faces_detected, processed_frame = self._detect_haar(frame)
                    else:  # dnn
                        faces_detected, processed_frame = self._detect_dnn(frame)
                    
                    # Store result
                    self.result_queue.append((processed_frame, faces_detected, frame_id))
                    
                    # Emit signals
                    self.frame_processed.emit(processed_frame, faces_detected)
                    
                    if faces_detected != self.last_face_state:
                        self.last_face_state = faces_detected
                        self.face_detected.emit(faces_detected)
                        
                    self._update_fps()
                
                time.sleep(0.005)
                    
            except Exception as e:
                print(f"Face detection error: {e}")
                time.sleep(0.05)
                continue

    def _detect_mediapipe(self, frame_bgr):
        """Face detection using MediaPipe"""
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        results = self.face_detection.process(frame_rgb)
        
        faces_detected = False
        detection_count = 0
        
        if results.detections:
            faces_detected = True
            detection_count = len(results.detections)
            
            for detection in results.detections:
                bboxC = detection.location_data.relative_bounding_box
                ih, iw, _ = frame_bgr.shape
                
                x = int(bboxC.xmin * iw)
                y = int(bboxC.ymin * ih)
                w = int(bboxC.width * iw)
                h = int(bboxC.height * ih)
                
                color = (0, 255, 0)
                cv2.rectangle(frame_rgb, (x, y), (x + w, y + h), color, 2)
                
                confidence = detection.score[0]
                cv2.putText(frame_rgb, f'{confidence:.2f}', (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Draw info
        cv2.putText(frame_rgb, f'FPS: {self.fps}', (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame_rgb, f'Faces: {detection_count} (MediaPipe)', (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return faces_detected, frame_rgb

    def _detect_haar(self, frame_bgr):
        """Fallback to Haar Cascade"""
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        
        # Downscale for speed
        small_frame = cv2.resize(frame_bgr, (0, 0), fx=0.5, fy=0.5)
        gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
        
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )

        faces_detected = len(faces) > 0
        
        # Scale coordinates back up
        for (x, y, w, h) in faces:
            x, y, w, h = x*2, y*2, w*2, h*2
            color = (0, 255, 0)
            cv2.rectangle(frame_rgb, (x, y), (x+w, y+h), color, 2)
        
        # Draw info
        cv2.putText(frame_rgb, f'FPS: {self.fps}', (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame_rgb, f'Faces: {len(faces)} (Haar)', (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return faces_detected, frame_rgb

    def _detect_dnn(self, frame_bgr):
        """Fallback to DNN"""
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        h, w = frame_bgr.shape[:2]
        
        blob = cv2.dnn.blobFromImage(frame_bgr, 1.0, (300, 300), [104, 117, 123])
        self.net.setInput(blob)
        detections = self.net.forward()
        
        faces_detected = False
        
        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > 0.5:
                faces_detected = True
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                x1, y1, x2, y2 = box.astype("int")
                
                color = (0, 255, 0)
                cv2.rectangle(frame_rgb, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame_rgb, f'{confidence:.2f}', (x1, y1 - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Draw info
        cv2.putText(frame_rgb, f'FPS: {self.fps}', (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame_rgb, f'Faces: DNN', (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return faces_detected, frame_rgb

    def _update_fps(self):
        self.frame_count += 1
        current_time = time.time()
        if current_time - self.last_fps_time >= 1.0:
            self.fps = self.frame_count
            self.frame_count = 0
            self.last_fps_time = current_time

    def process_frame(self, frame_bgr):
        if not self.initialized or not self.running:
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            return frame_rgb, self.last_face_state
            
        frame_id = time.time()
        self.frame_queue.append((frame_bgr, frame_id))
            
        if self.result_queue:
            processed_frame, faces_detected, _ = self.result_queue[-1]
            return processed_frame, faces_detected
        else:
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            return frame_rgb, self.last_face_state

    def stop(self):
        self.running = False
        thread = getattr(self, 'detection_thread', None)
        if thread and thread.is_alive():
            thread.join(timeout=1.0)
        if hasattr(self, 'face_detection'):
            try:
                self.face_detection.close()
            except Exception:
                pass
