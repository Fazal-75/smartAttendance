from fastapi import FastAPI, WebSocket, Request, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import cv2
import os
import json
import asyncio
import datetime
import database
import register
import attendance
import numpy as np
from typing import Dict, Any

app = FastAPI()

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global camera state for streaming
class CameraManager:
    def __init__(self):
        self.cap = None
        self.is_running = False
        self.is_capturing = False
        self.capture_count = 0
        self.capture_id = None
        self.recognizer = None
        self.face_cascade = None
        self.current_session = {"teacher": "", "subject": ""}
        self.load_model()

    def load_model(self):
        if os.path.exists('trainer/trainer.yml'):
            self.recognizer = cv2.face.LBPHFaceRecognizer_create()
            self.recognizer.read('trainer/trainer.yml')
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    def start(self):
        if not self.is_running:
            self.cap = attendance.get_camera()
            if self.cap:
                self.is_running = True
                return True
        return self.is_running

    def stop(self):
        if self.cap:
            self.cap.release()
            self.cap = None
        self.is_running = False

    def generate_frames(self):
        while self.is_running:
            success, frame = self.cap.read()
            if not success:
                break
            
            # Recognition/Capture Logic
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.2, 5)
            
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                if self.is_capturing and self.capture_id:
                    self.capture_count += 1
                    if not os.path.exists('dataset'): os.makedirs('dataset')
                    cv2.imwrite(f"dataset/User.{self.capture_id}.{self.capture_count}.jpg", gray[y:y+h, x:x+w])
                    cv2.putText(frame, f"Capturing: {self.capture_count}/30", (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)
                    if self.capture_count >= 30:
                        self.is_capturing = False
                        self.capture_count = 0
                        # Trigger training in background
                        register.train_model()
                        self.load_model()
                
                elif self.recognizer and self.current_session["subject"]:
                    try:
                        id, confidence = self.recognizer.predict(gray[y:y+h, x:x+w])
                        if confidence < 65:
                            student = database.get_student_by_id(id)
                            if student:
                                name = student['name']
                                roll_no = student['roll_no']
                                
                                # Mark attendance
                                now = datetime.datetime.now()
                                database.mark_attendance(
                                    roll_no, name, 
                                    self.current_session["subject"], 
                                    now.strftime("%Y-%m-%d"), 
                                    now.strftime("%H:%M:%S"), 
                                    now.strftime("%A"), 
                                    self.current_session["teacher"]
                                )
                                cv2.putText(frame, name, (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 2)
                            else:
                                cv2.putText(frame, "Unknown", (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
                        else:
                            cv2.putText(frame, "Unknown", (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
                    except Exception as e:
                        print(f"Prediction Error: {e}")

            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

camera_manager = CameraManager()

@app.get("/api/stats")
async def get_stats():
    # Count totals from CSVs
    students = 0
    if os.path.exists(database.STUDENTS_FILE):
        with open(database.STUDENTS_FILE, 'r') as f:
            students = len(f.readlines()) - 1
            
    teachers = len(database.get_all_teachers())
    
    attendance_today = 0
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    if os.path.exists(database.ATTENDANCE_FILE):
        import csv
        with open(database.ATTENDANCE_FILE, 'r') as f:
            reader = csv.DictReader(f)
            attendance_today = sum(1 for row in reader if row["date"] == today)
            
    return {
        "total_students": students,
        "total_teachers": teachers,
        "attendance_today": attendance_today
    }

@app.get("/api/teachers")
async def get_teachers():
    return database.get_all_teachers()

@app.get("/api/logs")
async def get_logs(date: str = None):
    if not date:
        date = datetime.datetime.now().strftime("%Y-%m-%d")
    
    import csv
    logs = []
    if os.path.exists(database.ATTENDANCE_FILE):
        with open(database.ATTENDANCE_FILE, mode='r', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row["date"] == date:
                    logs.append(row)
    # Sort by time descending
    logs.sort(key=lambda x: x["time"], reverse=True)
    return logs

@app.post("/api/session/start")
async def start_session(data: Dict[str, str]):
    camera_manager.current_session = {
        "teacher": data.get("teacher", ""),
        "subject": data.get("subject", "")
    }
    if camera_manager.start():
        return {"status": "ok", "message": "Session started"}
    return JSONResponse(status_code=500, content={"message": "Could not open camera"})

@app.post("/api/session/stop")
async def stop_session():
    camera_manager.stop()
    return {"status": "ok", "message": "Session stopped"}

@app.get("/api/video_feed")
async def video_feed():
    if not camera_manager.is_running:
        camera_manager.start()
    return StreamingResponse(camera_manager.generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.post("/api/register/teacher")
async def register_teacher_api(data: Dict[str, str]):
    name = data.get("name")
    subject = data.get("subject")
    if name and subject:
        database.save_teacher(name, subject)
        return {"status": "ok"}
    return JSONResponse(status_code=400, content={"message": "Invalid data"})

@app.post("/api/register/student")
async def register_student_api(data: Dict[str, str]):
    roll_no = data.get("roll_no")
    name = data.get("name")
    if roll_no and name:
        # Note: In a real app, we'd need a separate endpoint for face capture
        # For now, we'll return a result that lets the frontend know to start capture mode
        internal_id = database.save_student(roll_no, name)
        return {"status": "ok", "internal_id": internal_id}
    return JSONResponse(status_code=400, content={"message": "Invalid data"})

@app.post("/api/register/capture")
async def start_capture(data: Dict[str, Any]):
    camera_manager.capture_id = data.get("internal_id")
    camera_manager.is_capturing = True
    if not camera_manager.is_running:
        camera_manager.start()
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
