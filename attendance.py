import cv2
import datetime
import os
import database

import database

def get_camera():
    # Try different camera indices and backends (MSMF is native to Windows 10/11)
    for index in [0, 1, 2]:
        for backend in [cv2.CAP_MSMF, cv2.CAP_DSHOW, cv2.CAP_ANY]:
            cap = cv2.VideoCapture(index, backend)
            if cap is not None and cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    return cap
            if cap is not None:
                cap.release()
    return None

def run_attendance():
    print("\n--- Start Attendance ---")
    
    # 1. Select Teacher/Subject Session
    teachers = database.get_all_teachers()
    if not teachers:
        print("[-] No teachers registered. Please register a teacher first.")
        return
        
    print("Available Sessions:")
    for i, t in enumerate(teachers):
        print(f"  {i+1}. {t['name']} - {t['subject']}")
        
    try:
        choice = int(input("Select session number: ")) - 1
        if choice < 0 or choice >= len(teachers):
            print("[-] Invalid choice.")
            return
        
        session_teacher = teachers[choice]['name']
        session_subject = teachers[choice]['subject']
    except ValueError:
        print("[-] Invalid input. Must be a number.")
        return
        
    print(f"\n[*] Starting attendance for {session_subject} (Teacher: {session_teacher})")
    
    # Check if model exists
    if not os.path.exists('trainer/trainer.yml'):
        print("[-] Face recognition model not found. Please register at least one student first.")
        return

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read('trainer/trainer.yml')
    
    faceCascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    
    print("[*] Opening camera... Press 'ESC' or 'q' to stop attendance once done.")
    
    cam = get_camera()
    if cam is None:
        print("[-] Error: Could not open any camera. Please check your webcam connection.")
        return
        
    cam.set(3, 640)
    cam.set(4, 480)

    # Define min window size to be recognized as a face
    minW = 0.1*cam.get(3)
    minH = 0.1*cam.get(4)
    
    while True:
        ret, img =cam.read()
        if not ret:
            break
            
        gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        
        faces = faceCascade.detectMultiScale( 
            gray,
            scaleFactor = 1.2,
            minNeighbors = 5,
            minSize = (int(minW), int(minH)),
        )

        for(x,y,w,h) in faces:
            cv2.rectangle(img, (x,y), (x+w,y+h), (0,255,0), 2)
            
            # Predict the face
            id, confidence = recognizer.predict(gray[y:y+h,x:x+w])
            
            # Check if confidence is less than 65 (0 is perfect match)
            # A tighter threshold prevents it from guessing the only registered user for every face!
            if (confidence < 65):
                student = database.get_student_by_id(id)
                if student:
                    name = student['name']
                    roll_no = student['roll_no']
                    conf_str = f"  {round(100 - confidence)}%"
                    
                    # Mark Attendance logic
                    now = datetime.datetime.now()
                    date_str = now.strftime("%Y-%m-%d")
                    time_str = now.strftime("%H:%M:%S")
                    day_str = now.strftime("%A")
                    
                    # Try to mark attendance (prevents duplicates for same subject/date based on database logic)
                    marked = database.mark_attendance(
                        roll_no, name, session_subject, date_str, time_str, day_str, session_teacher
                    )
                    
                    if marked:
                        print(f"[+] Attendance marked for {name} ({roll_no}) at {time_str}")
                else:
                    name = "Unknown"
                    conf_str = f"  {round(100 - confidence)}%"
            else:
                name = "Unknown"
                conf_str = f"  {round(100 - confidence)}%"
            
            cv2.putText(img, str(name), (x+5,y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 2)
            cv2.putText(img, str(conf_str), (x+5,y+h-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 1)  
        
        cv2.imshow('Attendance Scanner',img) 

        k = cv2.waitKey(10) & 0xff 
        if k == 27 or k == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()
    print("[*] Attendance scanning stopped.")
